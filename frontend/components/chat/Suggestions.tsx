import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { components } from "@/lib/api-types";
import { rupees } from "@/lib/format";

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
    <div className="flex flex-1 flex-col justify-center gap-5 overflow-y-auto py-2">
      <h1 className="text-4xl">What are you hungry for?</h1>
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
    <section aria-label="Good right now" className="flex flex-col gap-3">
      <p className="text-muted">
        Good for {PERIODS[period]}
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
      <ul className="grid gap-2 sm:grid-cols-3">
        {dishes.map((dish) => (
          <li key={dish.dish_id}>
            <button
              onClick={() =>
                onPick(`${dish.name} from ${dish.restaurant_name}`)
              }
              className="h-full w-full rounded-2xl border border-line p-4 text-left hover:bg-mist"
            >
              <span className="block font-semibold">{dish.name}</span>
              <span className="block text-sm text-muted">
                {dish.restaurant_name}
              </span>
              <span className="mt-2 block">
                {rupees(dish.price)} · {dish.eta_minutes} min
              </span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
