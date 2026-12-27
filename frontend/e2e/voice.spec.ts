import { expect, type Page, test } from "@playwright/test";
import { signUp } from "./sign-up";

declare global {
  interface Window {
    spoken: string[];
    heardIn: string;
    hear: (...parts: string[]) => void;
    failWith: (error: string) => void;
  }
}

/** Stands in for the browser's speech service, which needs a microphone and the internet. */
async function fakeSpeech(page: Page) {
  await page.addInitScript(() => {
    class FakeRecognition {
      lang = "";
      onresult = (event: object) => event;
      onerror = (event: object) => event;
      onend = () => {};
      start() {
        window.heardIn = this.lang;
        window.hear = (...parts) =>
          this.onresult({
            results: parts.map((transcript) => [{ transcript }]),
          });
        window.failWith = (error) => {
          this.onerror({ error });
          this.onend();
        };
      }
      stop() {
        this.onend();
      }
      abort() {}
    }
    window.spoken = [];
    Object.assign(window, { SpeechRecognition: FakeRecognition });
    speechSynthesis.speak = ({ text }) => window.spoken.push(text);
  });
}

test("speech fills the box for checking and is not sent", async ({ page }) => {
  await fakeSpeech(page);
  await signUp(page, "Bengaluru");
  await page.getByLabel("Voice language").selectOption("हिन्दी");
  await page.getByRole("button", { name: "Speak" }).click();
  await expect(page.getByRole("button", { name: "Listening" })).toBeVisible();
  await page.evaluate(() => window.hear("कुछ तीखा ", "मंगवा दो"));

  await expect(page.getByLabel("Message Genie")).toHaveValue("कुछ तीखा मंगवा दो");
  expect(await page.evaluate(() => window.heardIn)).toBe("hi-IN");
  await expect(page.getByRole("log")).toBeHidden();

  await page.evaluate(() => window.failWith("not-allowed"));
  await expect(page.getByText("Allow the microphone")).toBeVisible();
  await expect(page.getByRole("button", { name: "Speak" })).toBeVisible();
});

test("replies are read aloud only while switched on", async ({ page }) => {
  await fakeSpeech(page);
  await signUp(page, "Bengaluru");
  const spoken = () => page.evaluate(() => window.spoken);
  async function ask() {
    await page.getByLabel("Message Genie").fill("a dosa please");
    await page.getByRole("button", { name: "Send" }).click();
    await expect(page.getByRole("button", { name: "Send" })).toBeEnabled();
  }

  await ask();
  expect(await spoken()).toEqual([]);
  await page.getByRole("button", { name: "Read replies aloud" }).click();
  await expect.poll(spoken).toHaveLength(1);
  expect((await spoken())[0]).toContain("One dosa for you.");

  await page.getByRole("button", { name: "Mute replies" }).click();
  await ask();
  expect(await spoken()).toHaveLength(1);
});

test("the microphone is hidden where the browser cannot listen", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.assign(window, {
      SpeechRecognition: undefined,
      webkitSpeechRecognition: undefined,
    });
  });
  await signUp(page);
  await expect(page.getByLabel("Voice language")).toBeVisible();
  await expect(page.getByRole("button", { name: "Speak" })).toBeHidden();
});

test("dishes for the moment are shown and start an order", async ({ page }) => {
  await signUp(page);
  const moment = page.getByRole("region", { name: "Good right now" });
  await expect(moment).toContainText("on a rainy day · 22°C");
  const dish = moment.getByRole("button").first();
  const name = await dish.locator("strong").innerText();
  await dish.click();
  await expect(page.getByRole("log")).toContainText(`${name} from`);
});

test("Genie has a new line for the weather on every visit", async ({
  page,
}) => {
  const load = page.waitForResponse("**/api/suggestions");
  await signUp(page);
  const { taglines } = await (await load).json();
  const tagline = page.locator("h1 + p");
  const shown: string[] = [];
  for (let visit = 0; visit < 3; visit++) {
    await expect(tagline).not.toBeEmpty();
    shown.push(await tagline.innerText());
    await page.reload();
  }
  expect(taglines).toEqual(expect.arrayContaining(shown));
  expect(shown[1]).not.toBe(shown[0]);
  expect(shown[2]).not.toBe(shown[1]);
});

test("the page still works when the moment cannot be loaded", async ({
  page,
}) => {
  await page.route("**/api/suggestions", (route) => route.abort());
  await signUp(page);
  await expect(page.locator("h1 + p")).toHaveText("Batao, aaj kya khaoge?");
  await expect(
    page.getByRole("button", { name: "My usual, please" }),
  ).toBeVisible();
});
