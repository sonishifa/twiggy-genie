import type { DishChoice } from "@/lib/chat";
import { rupees } from "@/lib/format";
import { DishPhoto } from "../ui/DishPhoto";

type DishTileProps = {
  dish: DishChoice;
  isBusy?: boolean;
  onPick: () => void;
};

export function DishTile({ dish, isBusy, onPick }: DishTileProps) {
  return (
    <button
      disabled={isBusy}
      onClick={onPick}
      className="group relative flex aspect-3/4 w-full flex-col justify-end overflow-hidden rounded-3xl text-left text-white"
    >
      <DishPhoto
        dish={dish.name}
        sizes="(min-width: 1024px) 180px, 45vw"
        className="absolute! inset-0 transition-transform duration-300 group-hover:scale-105"
      />
      <span className="absolute top-3 right-3 rounded-full bg-mango px-3 py-1 text-sm font-semibold text-ink">
        Add
      </span>
      <span className="relative bg-linear-to-t from-ink from-40% to-transparent p-3.5 pt-14">
        <strong className="block leading-tight">{dish.name}</strong>
        <span className="block text-sm">{dish.restaurant_name}</span>
        <span className="mt-1 block font-semibold">
          {rupees(dish.price)} · {dish.eta_minutes} min
        </span>
        {dish.because_of && (
          <span className="mt-1 block text-sm leading-tight text-mango">
            Because you liked {dish.because_of}
          </span>
        )}
      </span>
    </button>
  );
}
