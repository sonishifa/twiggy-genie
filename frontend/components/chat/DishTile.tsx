import type { components } from "@/lib/api-types";
import { rupees } from "@/lib/format";
import { DishPhoto } from "../ui/DishPhoto";

type DishTileProps = {
  dish: components["schemas"]["SuggestedDish"];
  onPick: () => void;
};

export function DishTile({ dish, onPick }: DishTileProps) {
  return (
    <button
      onClick={onPick}
      className="group relative flex aspect-3/4 w-full flex-col justify-end overflow-hidden rounded-3xl text-left text-white"
    >
      <DishPhoto
        dish={dish.name}
        sizes="(min-width: 1024px) 180px, 45vw"
        className="absolute! inset-0 transition-transform duration-300 group-hover:scale-105"
      />
      <span className="relative bg-linear-to-t from-ink from-40% to-transparent p-3.5 pt-14">
        <strong className="block leading-tight">{dish.name}</strong>
        <span className="block text-sm">{dish.restaurant_name}</span>
        <span className="mt-1 block font-semibold">
          {rupees(dish.price)} · {dish.eta_minutes} min
        </span>
      </span>
    </button>
  );
}
