import { existsSync, readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { photoSlug } from "./dish-photo";
import credits from "./photo-credits.json";

test("every size of a dish shares its photo", () => {
  expect(photoSlug("Masala Dosa (Large)")).toBe("masala-dosa");
  expect(photoSlug("Prawn Curry (Coastal) (Combo)")).toBe("prawn-curry");
});

test("every dish on the menus has a photo with a credit", () => {
  const dishes: { name: string }[] = JSON.parse(
    readFileSync("../data/dishes.json", "utf8"),
  );
  const slugs = new Set(dishes.map(({ name }) => photoSlug(name)));
  const missing = [...slugs].filter(
    (slug) => !(slug in credits) || !existsSync(`public/dishes/${slug}.webp`),
  );
  expect(missing).toEqual([]);
});
