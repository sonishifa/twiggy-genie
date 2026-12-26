import { expect, test } from "@playwright/test";
import { answerFirstQuestions, createAccount, signUp } from "./sign-up";

test("a request made before the two questions is answered after them", async ({
  page,
}) => {
  await createAccount(page);
  await page.getByLabel("Message Genie").fill("a dosa please");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("I just need two things first")).toBeVisible();
  await expect(page.getByLabel("Peanuts")).toBeHidden();

  await answerFirstQuestions(page, "Bengaluru");
  await page.getByRole("button", { name: "Find my food" }).click();
  await expect(page.getByRole("region", { name: "Your cart" })).toContainText(
    "Mysore Masala Dosa",
  );
  await expect(page.getByRole("log").getByText("a dosa please")).toHaveCount(1);
  await expect(page.getByRole("button", { name: "Send" })).toBeEnabled();

  await page.reload();
  await expect(page.getByRole("button", { name: "Deliver to" })).toBeVisible();
  await expect(page.getByText("two things first")).toBeHidden();
  await expect(page.getByRole("log").getByText("a dosa please")).toHaveCount(1);
});

test("the delivery city can be changed at any time", async ({ page }) => {
  await signUp(page, "Bengaluru");
  await page.getByLabel("Message Genie").fill("a dosa please");
  await page.getByRole("button", { name: "Send" }).click();
  const cart = page.getByRole("region", { name: "Your cart" });
  await expect(cart).toContainText("Mysore Masala Dosa");
  await expect(page.getByRole("button", { name: "Send" })).toBeEnabled();

  const deliverTo = page.getByRole("button", { name: "Deliver to" });
  await deliverTo.click();
  await expect(page.getByText("empties your cart")).toBeVisible();
  await page.getByLabel("City").selectOption("Mumbai");
  await page.getByLabel("Delivery address").fill("Hotel, 9 Hill Road");
  await page.getByRole("button", { name: "Deliver here" }).click();

  await expect(deliverTo).toContainText("Hotel, 9 Hill Road, Mumbai");
  await expect(cart).toContainText("Dishes Genie picks will appear here");
  await expect(page.getByRole("button", { name: /order for ₹/ })).toBeHidden();
});
