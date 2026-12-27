import type { ReactNode } from "react";
import { type Moment, timeOfDay } from "@/lib/moment";

const COLORS = {
  morning: "to-dawn",
  day: "to-day",
  evening: "to-dusk",
  night: "to-night",
};
const STARS = [
  [8, 12],
  [30, 6],
  [44, 30],
  [50, 74],
  [62, 10],
  [70, 58],
  [82, 8],
  [94, 26],
  [96, 66],
];
const DROPS = Array.from({ length: 54 }, (_, index) => index);

/** The real sky over the city, behind the greeting. */
export function Sky({ moment }: { moment: Moment }) {
  const time = timeOfDay(moment);
  const sky = moment.weather?.sky ?? "clear";
  const isWet = sky === "rainy" || sky === "stormy";
  return (
    <div
      aria-hidden
      className={`absolute inset-0 -z-10 animate-appear overflow-hidden rounded-b-[2.5rem] bg-linear-to-b from-jamun ${COLORS[time]}`}
    >
      {time === "night" && !isWet && <Stars />}
      {!isWet && (time === "night" ? <Moon /> : <Sun />)}
      {sky !== "clear" && <Clouds isHeavy={isWet} />}
      {sky === "foggy" && <Fog />}
      {isWet && <Rain />}
      {sky === "stormy" && <Lightning />}
    </div>
  );
}

function Sun() {
  return (
    <svg
      viewBox="0 0 100 100"
      className="absolute top-0 left-[50%] size-16 animate-turn md:top-3 md:left-[46%] md:size-24"
    >
      <circle cx="50" cy="50" r="24" className="fill-mango" />
      <path
        d="M50 6v11M50 83v11M6 50h11M83 50h11M19 19l8 8M73 73l8 8M81 19l-8 8M27 73l-8 8"
        className="stroke-mango"
        strokeWidth="6"
        strokeLinecap="round"
      />
    </svg>
  );
}

function Moon() {
  return (
    <svg
      viewBox="0 0 100 100"
      className="absolute top-0 left-[50%] size-14 md:top-4 md:left-[47%] md:size-20"
    >
      <path
        d="M62 14a38 38 0 1 0 24 56A34 34 0 0 1 62 14z"
        className="fill-moon"
      />
    </svg>
  );
}

function Stars() {
  return STARS.map(([left, top], index) => (
    <span
      key={left}
      style={{
        left: `${left}%`,
        top: `${top}%`,
        animationDelay: `${index * -0.7}s`,
      }}
      className="absolute size-1 animate-twinkle rounded-full bg-moon"
    />
  ));
}

function Clouds({ isHeavy }: { isHeavy: boolean }) {
  const color = isHeavy ? "fill-white/25" : "fill-white/20";
  return (
    <>
      <Cloud className={`top-0 left-[42%] w-28 md:w-44 ${color}`} />
      <Cloud
        className={`top-14 -left-6 w-24 [animation-delay:-6s] md:w-36 ${color}`}
      />
      <Cloud
        className={`-top-3 right-0 w-24 [animation-delay:-11s] md:w-40 ${color}`}
      />
    </>
  );
}

function Cloud({ className }: { className: string }) {
  return (
    <svg viewBox="0 0 120 60" className={`absolute animate-drift ${className}`}>
      <path d="M26 54C4 54 4 30 24 30 26 8 58 4 66 22 84 10 102 24 96 36c20 0 18 18 2 18z" />
    </svg>
  );
}

function Fog() {
  const bands: ReactNode[] = ["top-8", "top-24", "top-40"].map(
    (place, index) => (
      <span
        key={place}
        style={{ animationDelay: `${index * -5}s` }}
        className={`absolute -inset-x-10 h-10 animate-drift rounded-full bg-white/20 blur-lg ${place}`}
      />
    ),
  );
  return bands;
}

function Rain() {
  return DROPS.map((index) => (
    <span
      key={index}
      style={{
        left: `${(index * 100) / DROPS.length}%`,
        animationDelay: `${((index * 17) % 27) * -0.05}s`,
      }}
      className="absolute -top-6 h-6 w-0.5 rotate-[4deg] animate-rain rounded-full bg-white/50"
    />
  ));
}

function Lightning() {
  return <span className="absolute inset-0 animate-flash bg-white opacity-0" />;
}
