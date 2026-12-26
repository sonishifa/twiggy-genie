import type { DishChoice } from "@/lib/chat";
import { rupees } from "@/lib/format";
import { DishArt } from "../ui/DishArt";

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
      className="group relative flex size-full flex-col overflow-hidden rounded-3xl bg-mist text-left transition-transform duration-300 hover:-translate-y-1"
    >
      <DishArt
        dish={dish.name}
        className="aspect-square w-full transition-transform duration-300 group-hover:scale-110 group-hover:-rotate-3"
      />
      <span className="absolute top-3 right-3 rounded-full bg-jamun px-3 py-1 text-sm font-semibold text-white">
        Add
      </span>
      <span className="relative flex-1 bg-mist p-3.5">
        <strong className="block leading-tight">{dish.name}</strong>
        <span className="block text-sm text-muted">{dish.restaurant_name}</span>
        <span className="mt-1 block font-semibold">
          {rupees(dish.price)} · {dish.eta_minutes} min
        </span>
        {dish.because_of && (
          <span className="mt-1 block text-sm leading-tight font-medium text-jamun">
            Because you liked {dish.because_of}
          </span>
        )}
      </span>
    </button>
  );
}
