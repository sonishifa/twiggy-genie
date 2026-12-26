import { expect, test } from "vitest";
import type { Delivery } from "./delivery";
import { minutesLeft, pointAlong, progressAt } from "./delivery";

const at = (seconds: number) => new Date(seconds * 1000).toISOString();
const delivery = {
  order: { eta_minutes: 18, status: "PLACED" },
  steps: [
    { name: "PLACED", starts_at: at(0) },
    { name: "ACCEPTED", starts_at: at(30) },
    { name: "PREPARING", starts_at: at(60) },
    { name: "RIDER_AT_RESTAURANT", starts_at: at(90) },
    { name: "PICKED_UP", starts_at: at(120) },
    { name: "ON_THE_WAY", starts_at: at(130) },
    { name: "DELIVERED", starts_at: at(180) },
  ],
} as Delivery;

test.each([
  [0, "PLACED", undefined],
  [89, "PREPARING", undefined],
  [90, "RIDER_AT_RESTAURANT", 0],
  [125, "PICKED_UP", 0],
  [155, "ON_THE_WAY", 0.5],
  [180, "DELIVERED", 1],
  [9999, "DELIVERED", 1],
])("after %i seconds the step is %s", (seconds, step, ridden) => {
  const progress = progressAt(delivery, seconds * 1000);
  expect(progress.step).toBe(step);
  expect(progress.ridden).toBe(ridden);
});

test("a phone clock slightly behind still shows the first step", () => {
  expect(progressAt(delivery, -500).step).toBe("PLACED");
});

test("the promised minutes count down to nothing on arrival", () => {
  expect(minutesLeft(delivery, 0)).toBe(18);
  expect(minutesLeft(delivery, 90_000)).toBe(9);
  expect(minutesLeft(delivery, 179_000)).toBe(1);
  expect(minutesLeft(delivery, 200_000)).toBe(0);
});

test("the rider moves at an even pace along uneven roads", () => {
  const route: [number, number][] = [
    [0, 0],
    [0, 3],
    [1, 3],
  ];
  expect(pointAlong(route, 0)).toEqual([0, 0]);
  expect(pointAlong(route, 0.5)).toEqual([0, 2]);
  expect(pointAlong(route, 1)).toEqual([1, 3]);
});

test("a restaurant next door gives a route without length", () => {
  expect(
    pointAlong(
      [
        [5, 5],
        [5, 5],
      ],
      0.5,
    ),
  ).toEqual([5, 5]);
});
