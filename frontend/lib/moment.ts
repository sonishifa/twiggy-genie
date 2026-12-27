import type { components } from "./api-types";

/** The weather and time where someone is, and what goes with them. */
export type Moment = components["schemas"]["Suggestions"];
export type TimeOfDay = "morning" | "day" | "evening" | "night";
export type Outfit = "umbrella" | "muffler" | "sunglasses" | "nightcap";

export function timeOfDay({ period, weather }: Moment): TimeOfDay {
  const isDay = weather?.is_day ?? !["dinner", "late_night"].includes(period);
  if (!isDay) return "night";
  if (period === "breakfast") return "morning";
  return period === "lunch" ? "day" : "evening";
}

export function outfitFor(moment: Moment): Outfit | undefined {
  const feels = moment.weather?.feels;
  if (feels === "rainy") return "umbrella";
  if (feels === "cold" || feels === "cool") return "muffler";
  if (timeOfDay(moment) === "night") return "nightcap";
  return feels === "hot" ? "sunglasses" : undefined;
}

/** Picks a line other than the last one shown. Chance is from 0 up to 1. */
export function pickLine(
  lines: string[],
  last: string | null,
  chance: number,
): string | undefined {
  const fresh = lines.filter((line) => line !== last);
  const choices = fresh.length > 0 ? fresh : lines;
  return choices[Math.floor(chance * choices.length)];
}
