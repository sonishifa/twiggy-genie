import { expect, test } from "@playwright/test";
import { signUp } from "./sign-up";

test("a friend without an account adds a dish and only the host can order", async ({
  page: host,
  browser,
  baseURL,
}) => {
  await signUp(host, "Bengaluru");
  await host.getByLabel("Message Genie").fill("a dosa please");
  await host.getByRole("button", { name: "Send" }).click();
  const cart = host.getByRole("region", { name: "Your cart" });
  await cart.getByRole("button", { name: "Order with friends" }).click();
  const link = await cart.locator("code").innerText();
  expect(link).toMatch(new RegExp(`^${baseURL}/g/[\\w-]{12,}$`));

  const friend = await (await browser.newContext({ baseURL })).newPage();
  await friend.goto(link);
  await expect(friend.getByRole("heading", { level: 1 })).toHaveText(
    "Asha is ordering from Chaat Hub 1",
  );
  await friend.getByLabel("Your name").fill("Riya");
  await friend.getByLabel("Diet").selectOption("Non-vegetarian");
  await friend.getByLabel("Tree nuts").check();
  await friend.getByRole("button", { name: "Join the order" }).click();

  const menu = friend.getByRole("region", { name: "Menu" });
  await expect(menu).toContainText("hidden because of your diet or allergies");
  await expect(menu).not.toContainText("Rava Upma");
  await menu
    .getByRole("button", { name: "One more Chettinad Chicken", exact: true })
    .click();
  const table = friend.getByRole("region", { name: "Everyone's dishes" });
  await expect(table).toContainText("₹629");
  await expect(friend.locator("body")).not.toContainText("MG Road");

  await expect(cart).toContainText("Riya", { timeout: 10_000 });
  await expect(cart).toContainText("₹629");
  await expect(host.getByRole("button", { name: /order for ₹/ })).toBeHidden();
  await cart.getByRole("button", { name: "Review order" }).click();
  await host.getByRole("button", { name: "Confirm order for ₹629" }).click();
  await expect(host.getByRole("log")).toContainText("Order placed · ₹629");

  await expect(friend.getByText("This group order is closed")).toBeVisible({
    timeout: 10_000,
  });
  await host.goto("/orders");
  await expect(host.getByRole("article")).toContainText(
    "Chettinad Chicken for Riya",
  );
});

test("a wrong link is explained", async ({ page }) => {
  await page.goto("/g/not-a-real-code");
  await expect(page.getByRole("main").getByRole("alert")).toHaveText(
    "This group link does not exist",
  );
});
