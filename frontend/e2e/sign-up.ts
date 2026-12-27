import { randomUUID } from "node:crypto";
import { expect, type Page } from "@playwright/test";

export const PASSWORD = "correct horse battery";

/** A new account that has already answered Genie's two questions. */
export async function signUp(page: Page, city = "Pune", name = "Asha") {
  const email = await createAccount(page, name);
  await answerFirstQuestions(page, city);
  await page.getByRole("button", { name: "Start ordering" }).click();
  await expect(page.getByRole("button", { name: "Deliver to" })).toBeVisible();
  return email;
}

export async function answerFirstQuestions(page: Page, city: string) {
  await page.getByLabel("City").selectOption(city);
  await page.getByLabel("Delivery address").fill("12 MG Road");
  await page.getByLabel("Veg", { exact: true }).check();
}

export async function createAccount(page: Page, name = "Asha") {
  const email = `${randomUUID()}@example.com`;
  await page.goto("/signup");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByLabel("Name").fill(name);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL("/chat");
  return email;
}
