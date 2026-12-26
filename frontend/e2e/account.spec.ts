import { randomUUID } from "node:crypto";
import { expect, type Page, test } from "@playwright/test";

const PASSWORD = "correct horse battery";

async function signUp(page: Page) {
  const email = `${randomUUID()}@example.com`;
  await page.goto("/signup");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByLabel("Name").fill("Asha");
  await page.getByLabel("Delivery address").fill("12 MG Road");
  await page.getByLabel("City").selectOption("Pune");
  await page.getByLabel("Diet").selectOption("Vegetarian");
  await page.getByLabel("Peanuts").check();
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL("/profile");
  await expect(page.getByLabel("Name")).toHaveValue("Asha");
  return email;
}

test("logged-out visitors are sent to log in", async ({ page, context }) => {
  await page.goto("/profile");
  await expect(page).toHaveURL("/login");

  await context.addCookies([
    { name: "twiggy_session", value: "expired", url: "http://localhost:3100" },
  ]);
  await page.goto("/profile");
  await expect(page).toHaveURL("/login");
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
  await expect(page.getByLabel("Peanuts")).toBeChecked();
  await page.getByLabel("City").selectOption("Mumbai");
  await page.getByLabel("Eggs").check();
  await page.getByLabel("Other allergies").fill("fish");
  await page.getByLabel("Usual budget").fill("350");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("status")).toHaveText("Saved");

  await page.reload();
  await expect(page.getByLabel("City")).toHaveValue("Mumbai");
  await expect(page.getByLabel("Peanuts")).toBeChecked();
  await expect(page.getByLabel("Eggs")).toBeChecked();
  await expect(page.getByLabel("Other allergies")).toHaveValue("fish");
  await expect(page.getByLabel("Usual budget")).toHaveValue("350");
});

test("an assistant token is shown once and can be revoked", async ({
  page,
  request,
}) => {
  await signUp(page);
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
  await expect(page.getByLabel("Name")).toHaveValue("Asha");
});
