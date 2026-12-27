import { expect, test } from "@playwright/test";
import { signUp } from "./sign-up";

test("a delivered dish joins the collection and earns a card to share", async ({
  page,
}) => {
  // Without a share menu, the card is downloaded.
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "canShare", { value: undefined });
  });
  await signUp(page, "Bengaluru");
  await page.getByRole("link", { name: "Foodie" }).click();
  await expect(page.getByText(/^0 of \d+ tried$/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Share card" })).toBeHidden();

  await page.getByRole("link", { name: "Chat", exact: true }).click();
  await page.getByLabel("Message Genie").fill("a dosa please");
  await page.getByRole("button", { name: "Send" }).click();
  await page
    .getByRole("button", { name: /order for ₹/ })
    .filter({ visible: true })
    .click();
  await page.getByRole("link", { name: "See your collection" }).click({
    timeout: 14_000,
  });

  await expect(page.getByText(/^1 of \d+ tried$/)).toBeVisible();
  const collection = page.getByRole("list", { name: "Dish collection" });
  await expect(collection.getByRole("listitem").first()).toContainText(
    "Mysore Masala Dosa",
  );
  await expect(
    page.getByRole("img", { name: "Asha is a Dosa Dost" }),
  ).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Share card" }).click();
  expect((await download).suggestedFilename()).toBe("my-foodie-card.png");
});
