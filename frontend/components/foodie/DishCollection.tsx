import type { components } from "@/lib/api-types";
import { DishArt } from "../ui/DishArt";

type CollectedDish = components["schemas"]["CollectedDish"];

export function DishCollection({ dishes }: { dishes: CollectedDish[] }) {
  const tried = dishes.filter((dish) => dish.times_ordered > 0).length;
  return (
    <>
      <p className="mb-2 font-semibold">
        {tried} of {dishes.length} tried
      </p>
      <div
        aria-hidden
        className="mb-5 h-3 overflow-hidden rounded-full bg-mist"
      >
        <div
          className="h-full rounded-full bg-mango"
          style={{ width: `${(tried / dishes.length) * 100}%` }}
        />
      </div>
      <ul
        aria-label="Dish collection"
        className="grid grid-cols-3 gap-3 sm:grid-cols-4"
      >
        {dishes.map((dish) => (
          <Dish key={dish.name} {...dish} />
        ))}
      </ul>
    </>
  );
}

function Dish({ name, times_ordered: times }: CollectedDish) {
  const isTried = times > 0;
  return (
    <li className="relative text-center text-sm leading-tight">
      <DishArt
        dish={name}
        className={`mb-1.5 aspect-square w-full rounded-2xl ${isTried ? "" : "opacity-45 grayscale"}`}
      />
      {times > 1 && (
        <span className="absolute top-1.5 right-1.5 rounded-full bg-jamun px-2 text-white">
          ×{times}
        </span>
      )}
      <span className={isTried ? "font-semibold" : "text-muted"}>{name}</span>
      {!isTried && <span className="sr-only">, not tried yet</span>}
    </li>
  );
}
