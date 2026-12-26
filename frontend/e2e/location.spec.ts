import { expect, test } from "@playwright/test";
import { createAccount, signUp } from "./sign-up";

const MG_ROAD = { latitude: 12.9756, longitude: 77.6066 };
const GOA = { latitude: 15.4909, longitude: 73.8278 };

test("the current location fills in the city and address", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation(MG_ROAD);
  await createAccount(page);
  await page.getByRole("button", { name: "Use my current location" }).click();
  await expect(page.getByLabel("City")).toHaveValue("Bengaluru");
  await expect(page.getByLabel("Delivery address")).toHaveValue(
    "Church Street",
  );
  await expect(
    page.getByRole("region", { name: "Delivery location on a map" }),
  ).toBeVisible();
});

test("somewhere Twiggy does not deliver is explained", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation(GOA);
  await createAccount(page);
  await page.getByRole("button", { name: "Use my current location" }).click();
  await expect(page.getByText("Twiggy only delivers in")).toBeVisible();
  await expect(page.getByLabel("City")).toHaveValue("");
});

test("tapping the map moves the pin and updates the address", async ({
  page,
}) => {
  await signUp(page);
  await page.getByRole("button", { name: "Deliver to" }).click();
  await expect(page.getByLabel("Delivery address")).toHaveValue("12 MG Road");
  await page
    .getByRole("region", { name: "Delivery location on a map" })
    .click({ position: { x: 90, y: 150 } });
  await expect(page.getByLabel("Delivery address")).toHaveValue(
    "Church Street",
  );
});

test("a saved address can be used again and removed", async ({ page }) => {
  await signUp(page);
  const deliverTo = page.getByRole("button", { name: "Deliver to" });
  await deliverTo.click();
  await page.getByLabel("City").selectOption("Mumbai");
  await page.getByLabel("Delivery address").fill("Room 4, 9 Hill Road");
  await page.getByLabel("Hotel").check();
  await page.getByRole("button", { name: "Deliver here" }).click();
  await expect(deliverTo).toContainText("Room 4, 9 Hill Road, Mumbai");

  await deliverTo.click();
  await page.getByLabel("City").selectOption("Pune");
  await page.getByLabel("Delivery address").fill("1 FC Road");
  await page.getByRole("button", { name: "Deliver here" }).click();
  await expect(deliverTo).toContainText("1 FC Road, Pune");

  await deliverTo.click();
  const saved = page.getByRole("region", { name: "Saved addresses" });
  await saved.getByRole("button", { name: "Hotel Room 4" }).click();
  await expect(deliverTo).toContainText("Room 4, 9 Hill Road, Mumbai");

  await deliverTo.click();
  await saved.getByRole("button", { name: "Remove Hotel" }).click();
  await expect(saved).toBeHidden();
});

test("a long address does not make the page wider than the screen", async ({
  page,
}) => {
  await signUp(page);
  await page.getByRole("button", { name: "Deliver to" }).click();
  await page
    .getByLabel("Delivery address")
    .fill("Flat 402, Prestige Shantiniketan, Whitefield Main Road, 560048");
  await page.getByRole("button", { name: "Deliver here" }).click();
  await expect(page.getByRole("button", { name: "Deliver to" })).toContainText(
    "Prestige",
  );
  const { content, screen } = await page.evaluate(() => ({
    content: document.documentElement.scrollWidth,
    screen: document.documentElement.clientWidth,
  }));
  expect(content).toBe(screen);
});
