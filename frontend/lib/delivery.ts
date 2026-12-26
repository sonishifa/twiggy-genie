import type { components } from "./api-types";

export type Delivery = components["schemas"]["Delivery"];
export type DeliveryStep = `${components["schemas"]["Step"]}`;
/** Latitude and longitude. */
export type Point = [number, number];

export const STEP_LABELS: Record<DeliveryStep, string> = {
  PLACED: "Placed",
  ACCEPTED: "Accepted",
  PREPARING: "Preparing",
  RIDER_AT_RESTAURANT: "Rider at restaurant",
  PICKED_UP: "Picked up",
  ON_THE_WAY: "On the way",
  DELIVERED: "Delivered",
};

type Progress = {
  step: DeliveryStep;
  /** How much of the route is done, once there is a rider. */
  ridden?: number;
};

export function progressAt({ steps }: Delivery, now: number): Progress {
  const start = (name: DeliveryStep) =>
    Date.parse(steps.find((step) => step.name === name)!.starts_at);
  const current =
    steps.findLast((step) => Date.parse(step.starts_at) <= now) ?? steps[0];
  if (now < start("RIDER_AT_RESTAURANT")) return { step: current.name };

  const leaves = start("ON_THE_WAY");
  const ridden = (now - leaves) / (start("DELIVERED") - leaves);
  return { step: current.name, ridden: Math.min(Math.max(ridden, 0), 1) };
}

/** The promised time, counted down at the faster pace of a demo delivery. */
export function minutesLeft({ order, steps }: Delivery, now: number) {
  const placed = Date.parse(steps[0].starts_at);
  const delivered = Date.parse(steps.at(-1)!.starts_at);
  const left = Math.max((delivered - now) / (delivered - placed), 0);
  return Math.ceil(Math.min(left, 1) * order.eta_minutes);
}

export function pointAlong(route: Point[], fraction: number): Point {
  const lengths = route
    .slice(1)
    .map(([lat, lng], index) =>
      Math.hypot(lat - route[index][0], lng - route[index][1]),
    );
  let left = fraction * lengths.reduce((sum, length) => sum + length, 0);
  for (const [index, length] of lengths.entries()) {
    if (length > 0 && left <= length) {
      const [from, to] = [route[index], route[index + 1]];
      const part = left / length;
      return [
        from[0] + (to[0] - from[0]) * part,
        from[1] + (to[1] - from[1]) * part,
      ];
    }
    left -= length;
  }
  return route.at(-1)!;
}
