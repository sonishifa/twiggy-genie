import { existsSync, readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { dishArt } from "./dish-art";

test("every size of a dish shares its drawing", () => {
  expect(dishArt("Masala Dosa (Large)")).toBe("/dishes/masala-dosa.svg");
  expect(dishArt("Prawn Curry (Coastal) (Combo)")).toBe(
    "/dishes/prawn-curry.svg",
  );
});

test("every dish on the menus has a drawing", () => {
  const dishes: { name: string }[] = JSON.parse(
    readFileSync("../data/dishes.json", "utf8"),
  );
  const drawings = new Set(dishes.map(({ name }) => dishArt(name)));
  const missing = [...drawings].filter((file) => !existsSync(`public${file}`));
  expect(missing).toEqual([]);
});
