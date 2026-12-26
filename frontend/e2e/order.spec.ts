import { expect, type Page, test } from "@playwright/test";
import { signUp } from "./sign-up";

const DOSA = "Mysore Masala Dosa";
// Stages last up to 4 seconds here, and the simulator checks once a second.
const STAGE_TIMEOUT = 10_000;

test.beforeEach(({ page }) => signUp(page, "Bengaluru"));

async function say(page: Page, text: string) {
  await page.getByLabel("Message Genie").fill(text);
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByRole("button", { name: "Send" })).toBeEnabled();
}

const log = (page: Page) => page.getByRole("log");
const cart = (page: Page) => page.getByRole("region", { name: "Your cart" });
const confirmButton = (page: Page) =>
  page.getByRole("button", { name: /order for ₹/ });

async function expectOrders(page: Page, count: number) {
  await page.goto("/orders");
  await expect(
    page.getByRole("heading", { name: "Your orders" }),
  ).toBeVisible();
  await expect(page.getByText("Loading…")).toBeHidden();
  await expect(page.getByRole("article")).toHaveCount(count);
}

test("ask, see each step, confirm and order", async ({ page }) => {
  await expect(cart(page)).toContainText("Dishes Genie picks will appear here");
  await expect(confirmButton(page)).toBeHidden();

  await say(page, "a dosa please");
  await expect(log(page).getByText("dosa", { exact: true })).toHaveCSS(
    "font-weight",
    "700",
  );
  await expect(cart(page)).toContainText(DOSA);
  await expect(cart(page)).toContainText("₹343");

  await log(page).getByText("Adding to cart").click();
  await expect(log(page).locator("pre").first()).toContainText(
    '"dish_id": "D0001"',
  );

  await confirmButton(page).dblclick();
  await expect(log(page)).toContainText("Order placed · ₹343");
  await expect(confirmButton(page)).toBeHidden();
  await expect(cart(page)).not.toContainText(DOSA);
  await expectOrders(page, 1);
});

test("typing yes also places the order", async ({ page }) => {
  await say(page, "a dosa please");
  await say(page, "yes");
  await expect(log(page)).toContainText("Order placed · ₹343");
  await expectOrders(page, 1);
});

test("a large order needs a second confirmation", async ({ page }) => {
  await say(page, "six dosas");
  await confirmButton(page).click();
  await expect(
    page.getByText("confirm once more").filter({ visible: true }),
  ).toBeVisible();
  await expect(log(page)).not.toContainText("Order placed");
  await confirmButton(page).click();
  await expect(log(page)).toContainText("Order placed · ₹2,058");
});

test("changing the cart by hand needs a new review", async ({ page }) => {
  await say(page, "a dosa please");
  await cart(page)
    .getByRole("button", { name: `One more ${DOSA}` })
    .click();
  await expect(cart(page)).toContainText("₹686");
  await expect(confirmButton(page)).toBeHidden();

  await cart(page).getByRole("button", { name: "Review order" }).click();
  await expect(confirmButton(page)).toContainText("₹686");
  for (let left = 2; left > 0; left--) {
    await cart(page)
      .getByRole("button", { name: `One less ${DOSA}` })
      .click();
  }
  await expect(cart(page)).not.toContainText(DOSA);
  await expect(confirmButton(page)).toBeHidden();
});

test("a cart changed elsewhere cannot be confirmed", async ({
  page,
  context,
}) => {
  await say(page, "a dosa please");
  const otherTab = await context.newPage();
  await otherTab.goto("/chat");
  await cart(otherTab)
    .getByRole("button", { name: `One more ${DOSA}` })
    .click();
  await expect(cart(otherTab)).toContainText("₹686");

  await confirmButton(page).click();
  await expect(cart(page).getByRole("alert")).toContainText("cart");
  await expect(cart(page)).toContainText("₹686");
  await expect(confirmButton(page)).toBeHidden();
  await expectOrders(page, 0);
});

test("a failure keeps the cart and offers another try", async ({ page }) => {
  await say(page, "a dosa please");
  await say(page, "fail");
  await expect(log(page)).toContainText("Your cart is safe");
  await expect(cart(page)).toContainText(DOSA);
  await expect(page.getByRole("button", { name: "Try again" })).toBeVisible();
});

test("the chat survives a reload and shows HTML as plain text", async ({
  page,
}) => {
  await say(page, "show me code");
  await expect(log(page)).toContainText("<img src=x onerror=alert(1)>");
  await expect(log(page).locator("img")).toHaveCount(0);
  await page.reload();
  await expect(log(page)).toContainText("show me code");
});

test("an order can be cancelled before it is prepared", async ({ page }) => {
  await say(page, "a dosa please");
  await confirmButton(page).click();
  await log(page).getByRole("link", { name: "Track it" }).click();
  await page.getByRole("button", { name: "Cancel order" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "This order was cancelled",
  );
  await expect(page.getByRole("button", { name: "Cancel order" })).toBeHidden();
});

test("delivery progress appears by itself in the chat and on the orders page", async ({
  page,
  context,
}) => {
  const ordersPage = await context.newPage();
  await expectOrders(ordersPage, 0);

  await say(page, "a dosa please");
  await confirmButton(page).click();
  await expect(ordersPage.getByRole("article")).toHaveCount(1);
  for (const update of [
    "was accepted",
    "is being prepared",
    "is on the way",
    "has been delivered",
  ]) {
    await expect(log(page).getByText(update)).toHaveCount(1, {
      timeout: STAGE_TIMEOUT,
    });
  }
  await expect(log(page).getByText("Order placed")).toHaveCount(1);
  await expect(ordersPage.locator("[aria-current=step]")).toHaveText(
    "Delivered",
  );
});

test("updates missed while on another page are there on return", async ({
  page,
}) => {
  await say(page, "a dosa please");
  await confirmButton(page).click();
  await expect(log(page)).toContainText("Order placed");
  await page.getByRole("link", { name: "Orders", exact: true }).click();
  await expect(page.locator("[aria-current=step]")).toHaveText("Delivered", {
    timeout: 14_000,
  });
  await page.getByRole("link", { name: "Chat", exact: true }).click();
  await expect(log(page)).toContainText("has been delivered");
});

test("the rider can be followed on a map until the food arrives", async ({
  page,
}) => {
  await say(page, "a dosa please");
  await expect(confirmButton(page).filter({ visible: true })).toBeVisible();
  await expect(
    page.getByText("Cash on delivery").filter({ visible: true }),
  ).toBeVisible();
  await confirmButton(page).click();
  await log(page).getByRole("link", { name: "Track it" }).click();

  const map = page.getByRole("region", { name: "Map of your delivery" });
  const step = page.locator("[aria-current=step]");
  await expect(step).toHaveText("Placed");
  await expect(page.getByRole("heading", { level: 1 })).toContainText(
    "minutes away",
  );
  await expect(map.getByTitle("Your address")).toBeVisible();
  await expect(map.getByTitle("Your rider")).toHaveCount(0);
  await expect(map.getByTitle("Your rider")).toBeVisible({ timeout: 10_000 });
  await expect(step).toHaveText("Delivered", { timeout: STAGE_TIMEOUT });
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "Delivered. Enjoy!",
  );
});

test("choosing one of the dishes Genie offers", async ({ page }) => {
  await say(page, "show me some dosas");
  const choices = log(page).getByRole("list", {
    name: "Dishes to choose from",
  });
  await expect(choices.getByRole("listitem")).toHaveCount(1);
  await choices.getByRole("button", { name: DOSA }).click();
  await expect(confirmButton(page)).toBeVisible();
  await expect(
    page.getByRole("list", { name: "Checked for you" }),
  ).toContainText("Veg");
});

test("ordering the same again", async ({ page }) => {
  await say(page, "a dosa please");
  await confirmButton(page).click();
  await log(page).getByRole("link", { name: "Track it" }).click();
  await page.getByRole("button", { name: "Cancel order" }).click();
  await expect(page.getByText("This order was cancelled")).toBeVisible();

  await page.goto("/orders");
  await page.getByRole("button", { name: "Order again" }).click();
  await expect(page).toHaveURL("/chat");
  await expect(cart(page)).toContainText(DOSA);

  await page.goto("/orders");
  await page.getByRole("button", { name: "Order again" }).click();
  await page.getByRole("button", { name: "Replace my cart" }).click();
  await expect(page).toHaveURL("/chat");
  await cart(page).getByRole("button", { name: "Review order" }).click();
  await expect(confirmButton(page)).toBeVisible();
});

test("a new chat picks dishes from past orders", async ({ page }) => {
  const picks = page.getByRole("region", { name: "Picked for you" });
  const newChat = page.getByRole("button", { name: "New chat" });
  await expect(
    page.getByRole("region", { name: "Good right now" }),
  ).toBeVisible();
  await expect(picks).toBeHidden();
  await expect(newChat).toBeHidden();

  await say(page, "a dosa please");
  await confirmButton(page).click();
  // Later updates would open the chat again.
  await expect(log(page)).toContainText("has been delivered", {
    timeout: 14_000,
  });
  await newChat.click();
  await expect(log(page)).toBeHidden();
  await expect(picks).toContainText(`Because you liked ${DOSA}`);
  await page.reload();
  await expect(picks).toBeVisible();

  await picks.getByRole("listitem").first().getByRole("button").click();
  await expect(log(page)).toBeVisible();
});
