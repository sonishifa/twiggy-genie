import { randomUUID } from "node:crypto";
import { expect, type Page } from "@playwright/test";

export const PASSWORD = "correct horse battery";

export async function signUp(page: Page, city = "Pune") {
  const email = `${randomUUID()}@example.com`;
  await page.goto("/signup");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByLabel("Name").fill("Asha");
  await page.getByLabel("Delivery address").fill("12 MG Road");
  await page.getByLabel("City").selectOption(city);
  await page.getByLabel("Diet").selectOption("Vegetarian");
  await page.getByLabel("Peanuts").check();
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL("/chat");
  return email;
}
