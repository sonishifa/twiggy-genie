import { expect, test } from "@playwright/test";
import { PASSWORD, signUp } from "./sign-up";

test("logged-out visitors are sent to log in", async ({ page, context }) => {
  for (const path of ["/chat", "/orders", "/foodie", "/profile"]) {
    const answer = await page.request.get(path, { maxRedirects: 0 });
    expect(answer.status(), path).toBe(307);
    expect(answer.headers().location, path).toBe("/login");
  }

  await context.addCookies([
    { name: "twiggy_session", value: "expired", url: "http://localhost:3100" },
  ]);
  await page.goto("/profile");
  await expect(page).toHaveURL("/login");
});

test("other websites cannot show the app inside their own page", async ({
  request,
}) => {
  const headers = (await request.get("/login")).headers();
  expect(headers).toMatchObject({
    "content-security-policy": "frame-ancestors 'none'",
    "x-content-type-options": "nosniff",
    "referrer-policy": "strict-origin-when-cross-origin",
  });
  expect(headers).not.toHaveProperty("x-powered-by");
});

test("scripts on the page cannot read the session", async ({
  page,
  context,
}) => {
  await signUp(page);
  const cookies = await context.cookies();
  const session = cookies.find((cookie) => cookie.name === "twiggy_session")!;
  expect(session).toMatchObject({
    httpOnly: true,
    secure: true,
    sameSite: "Lax",
  });

  const readable = await page.evaluate(() =>
    JSON.stringify([
      document.cookie,
      { ...localStorage },
      { ...sessionStorage },
    ]),
  );
  expect(readable).not.toContain(session.value);
  expect(await page.content()).not.toContain(session.value);
});

test("a password never reaches the address bar", async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto("/login");
  await page.getByLabel("Email").fill("a@example.com");
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  expect(page.url()).not.toContain("password");
  await context.close();
});

test("profile changes are kept", async ({ page }) => {
  await signUp(page);
  await page.goto("/profile");
  await expect(page.getByLabel("Veg", { exact: true })).toBeChecked();
  await page.getByLabel("Jain").check();
  await page.getByLabel("City").selectOption("Mumbai");
  await page.getByLabel("Delivery address").fill("9 Hill Road");
  await page.getByLabel("Peanuts").check();
  await page.getByLabel("Eggs").check();
  await page.getByLabel("Other allergies").fill("fish");
  await expect(page.getByLabel("Budget per order")).toHaveValue("");
  await page.getByLabel("Budget per order").fill("350");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.reload();
  await expect(page.getByLabel("Jain")).toBeChecked();
  await expect(page.getByLabel("City")).toHaveValue("Mumbai");
  await expect(page.getByLabel("Delivery address")).toHaveValue("9 Hill Road");
  await expect(page.getByLabel("Peanuts")).toBeChecked();
  await expect(page.getByLabel("Eggs")).toBeChecked();
  await expect(page.getByLabel("Other allergies")).toHaveValue("fish");
  await expect(page.getByLabel("Budget per order")).toHaveValue("350");
});

test("an assistant token is shown once and can be revoked", async ({
  page,
  request,
}) => {
  await signUp(page);
  await page.goto("/profile");
  await page.getByRole("button", { name: "Create token" }).click();
  await expect(page.getByText("It won't be shown again")).toBeVisible();
  const token = await page.locator("code").first().innerText();
  const callMcp = () =>
    request.post("http://localhost:8126/mcp", {
      headers: {
        authorization: `Bearer ${token}`,
        accept: "application/json, text/event-stream",
      },
      data: { jsonrpc: "2.0", id: 1, method: "tools/list" },
    });
  expect((await callMcp()).status()).toBe(200);

  await page.reload();
  await expect(
    page.getByRole("button", { name: "Replace token" }),
  ).toBeVisible();
  expect(await page.content()).not.toContain(token);

  await page.getByRole("button", { name: "Revoke access" }).click();
  await expect(
    page.getByRole("button", { name: "Create token" }),
  ).toBeVisible();
  expect((await callMcp()).status()).toBe(401);
});

test("logging out and back in", async ({ page }) => {
  const email = await signUp(page);
  await page.goto("/profile");
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page).toHaveURL("/");
  await page.goto("/profile");
  await expect(page).toHaveURL("/login");

  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("the wrong password");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.locator("form").getByRole("alert")).toContainText(
    /email or password/i,
  );
  await expect(page.getByLabel("Email")).toHaveValue(email);

  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page).toHaveURL("/chat");
});
