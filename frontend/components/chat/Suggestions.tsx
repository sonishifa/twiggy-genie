import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { components } from "@/lib/api-types";
import { DishTiles } from "./DishTiles";

type Moment = components["schemas"]["Suggestions"];

const PERIODS: Record<Moment["period"], string> = {
  breakfast: "breakfast",
  lunch: "lunch",
  snack: "an evening snack",
  dinner: "dinner",
  late_night: "a late-night bite",
};
const EXAMPLES = [
  "Something spicy under ₹300",
  "Dinner for two in 40 minutes",
  "My usual, please",
  "Kuch meetha mangwa do, 200 ke andar",
];

export function Suggestions({ onPick }: { onPick: (text: string) => void }) {
  const [moment, setMoment] = useState<Moment>();

  useEffect(() => {
    // Optional, so the page works the same without it.
    api<Moment>("suggestions").then(setMoment, () => undefined);
  }, []);

  return (
    <div className="flex flex-col gap-5 pt-2 pb-5">
      {moment && moment.picked.length > 0 && (
        <section aria-label="Picked for you">
          <h2 className="text-2xl">Picked for you</h2>
          <p className="mb-3 text-muted">New dishes, based on your orders</p>
          <DishTiles
            label="Dishes picked for you"
            dishes={moment.picked}
            onPick={onPick}
          />
        </section>
      )}
      {moment && <MomentDishes moment={moment} onPick={onPick} />}
      <ul className="flex flex-wrap gap-2">
        {EXAMPLES.map((example) => (
          <li key={example}>
            <button
              onClick={() => onPick(example)}
              className="min-h-11 rounded-full bg-mist px-4 text-left hover:bg-line"
            >
              {example}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function MomentDishes({
  moment: { period, weather, dishes },
  onPick,
}: {
  moment: Moment;
  onPick: (text: string) => void;
}) {
  return (
    <section aria-label="Good right now">
      <h2 className="text-2xl">Good right now</h2>
      <p className="mb-3 text-muted">
        For {PERIODS[period]}
        {weather && (
          <>
            {weather.feels !== "pleasant" && ` on a ${weather.feels} day`} ·{" "}
            {Math.round(weather.temperature)}°C,{" "}
            <a href="https://open-meteo.com" className="underline">
              Open-Meteo
            </a>
          </>
        )}
      </p>
      <DishTiles label="Suggested dishes" dishes={dishes} onPick={onPick} />
    </section>
  );
}
