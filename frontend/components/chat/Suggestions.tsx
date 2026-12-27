import type { Moment } from "@/lib/moment";
import { DishTiles } from "./DishTiles";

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

type SuggestionsProps = {
  /** Missing until it has loaded. */
  moment?: Moment;
  onPick: (text: string) => void;
};

export function Suggestions({ moment, onPick }: SuggestionsProps) {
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

const WEATHER_LINKS = {
  "Open-Meteo": "https://open-meteo.com",
  "MET Norway": "https://api.met.no",
};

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
            {weather.feels !== "pleasant" &&
              ` on a ${weather.feels} ${weather.is_day ? "day" : "night"}`}{" "}
            · {Math.round(weather.temperature)}°C,{" "}
            <a href={WEATHER_LINKS[weather.source]} className="underline">
              {weather.source}
            </a>
          </>
        )}
      </p>
      <DishTiles label="Suggested dishes" dishes={dishes} onPick={onPick} />
    </section>
  );
}
