import { expect, type Page, test } from "@playwright/test";
import { createAccount, signUp } from "./sign-up";

const LONG_NAME = "Aishwaryalakshmi";
const WIDTHS = [280, 320, 390, 768, 1024];

/** Nothing may be wider than the screen, or than the box that scrolls it. */
async function expectToFit(page: Page) {
  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 800 });
    const tooWide = await page.evaluate(() =>
      [document.documentElement, ...document.querySelectorAll("main section")]
        .filter((box) => box.scrollWidth > box.clientWidth + 1)
        .map((box) => box.ariaLabel ?? box.tagName),
    );
    expect(tooWide, `at ${width}px`).toEqual([]);
  }
}

test("a long name fits every screen on the first visit", async ({ page }) => {
  await createAccount(page, LONG_NAME);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expectToFit(page);
});

test("the home page fits every screen", async ({ page }) => {
  await signUp(page, "Bengaluru", LONG_NAME);
  await expect(
    page.getByRole("region", { name: "Good right now" }),
  ).toBeVisible();
  await expectToFit(page);
});

test("orders, foodie and profile fit every screen", async ({ page }) => {
  await signUp(page, "Bengaluru", LONG_NAME);
  for (const [path, heading] of [
    ["/orders", "Your orders"],
    ["/foodie", "Dish collection"],
    ["/profile", "Your profile"],
  ]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { name: heading })).toBeVisible();
    await expectToFit(page);
  }
});

test("the greeting never breaks a short word", async ({ page }) => {
  await signUp(page, "Bengaluru", LONG_NAME);
  const greeting = page.getByRole("heading", { name: /Bhookh lagi/ });
  // The last one is a phone on its side.
  for (const width of [...WIDTHS, 844]) {
    await page.setViewportSize({ width, height: 800 });
    const linesOfFirstWord = await greeting.evaluate((heading) => {
      const word = document.createRange();
      word.setStart(heading.firstChild!, 0);
      word.setEnd(heading.firstChild!, "Bhookh".length);
      return word.getClientRects().length;
    });
    expect(linesOfFirstWord, `at ${width}px`).toBe(1);
  }
});

test("the steps of an order do not run into each other", async ({ page }) => {
  await signUp(page, "Bengaluru");
  await page.getByLabel("Message Genie").fill("a dosa please");
  await page.getByRole("button", { name: "Send" }).click();
  await page
    .getByRole("button", { name: /order for ₹/ })
    .filter({ visible: true })
    .click();
  await expect(page.getByRole("link", { name: "Track it" })).toBeVisible();
  await page.goto("/orders");
  const steps = page.getByRole("article").getByRole("list").last();
  await expect(steps).toContainText("Delivered");

  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 800 });
    const labels = await steps.locator("li > span").evaluateAll((spans) =>
      spans
        .map((span) => span.getBoundingClientRect())
        // Labels kept only for screen readers are one pixel wide.
        .filter(({ width }) => width > 1)
        .map(({ left, right }) => ({ left, right })),
    );
    expect(labels.length, `at ${width}px`).toBeGreaterThan(0);
    for (const [index, label] of labels.slice(1).entries())
      expect(label.left, `at ${width}px`).toBeGreaterThan(labels[index].right);
  }
});

test("the greeting does not cover the message box", async ({ page }) => {
  await signUp(page, "Bengaluru");
  const box = page.getByLabel("Message Genie");
  await box.click({ position: { x: 60, y: 4 } });
  await expect(box).toBeFocused();
});
