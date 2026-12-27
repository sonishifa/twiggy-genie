import { expect, test } from "vitest";
import { type Moment, outfitFor, pickLine, timeOfDay } from "./moment";

const COOL_DAY = {
  temperature: 24,
  feels: "cool",
  sky: "clear",
  is_day: true,
  source: "Open-Meteo",
} as const;

function moment(changes: Partial<Moment>): Moment {
  const empty = { dishes: [], picked: [], taglines: [] };
  return { period: "lunch", weather: null, ...empty, ...changes };
}

test("the real sunset decides when it is night", () => {
  const evening = moment({ period: "snack", weather: COOL_DAY });
  expect(timeOfDay(evening)).toBe("evening");
  const dark = { ...COOL_DAY, is_day: false };
  expect(timeOfDay(moment({ period: "snack", weather: dark }))).toBe("night");
  expect(timeOfDay(moment({ period: "breakfast", weather: COOL_DAY }))).toBe(
    "morning",
  );
});

test("without weather the clock decides, and Genie dresses for no weather", () => {
  expect(timeOfDay(moment({ period: "dinner" }))).toBe("night");
  expect(timeOfDay(moment({ period: "lunch" }))).toBe("day");
  expect(outfitFor(moment({ period: "lunch" }))).toBeUndefined();
});

test("Genie dresses for the weather first, then for the night", () => {
  const dressed = (weather: Partial<NonNullable<Moment["weather"]>>) =>
    outfitFor(moment({ weather: { ...COOL_DAY, ...weather } }));
  expect(dressed({ feels: "rainy", is_day: false })).toBe("umbrella");
  expect(dressed({ feels: "cool" })).toBe("muffler");
  expect(dressed({ feels: "cold", is_day: false })).toBe("muffler");
  expect(dressed({ feels: "hot" })).toBe("sunglasses");
  expect(dressed({ feels: "hot", is_day: false })).toBe("nightcap");
  expect(dressed({ feels: "pleasant" })).toBeUndefined();
});

test("the same line is never picked twice in a row", () => {
  for (const chance of [0, 0.5, 0.99]) {
    expect(pickLine(["one", "two", "three"], "two", chance)).not.toBe("two");
  }
  expect(pickLine(["one"], "one", 0)).toBe("one");
  expect(pickLine([], null, 0)).toBeUndefined();
});
