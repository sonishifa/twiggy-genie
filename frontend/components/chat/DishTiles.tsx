import type { DishChoice } from "@/lib/chat";
import { rupees } from "@/lib/format";
import { DishTile } from "./DishTile";

type DishTilesProps = {
  label: string;
  dishes: DishChoice[];
  isBusy?: boolean;
  /** Asks Genie for a dish. */
  onPick: (text: string) => void;
};

export function DishTiles({ label, dishes, isBusy, onPick }: DishTilesProps) {
  return (
    <ul aria-label={label} className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {dishes.map((dish, index) => (
        <li
          key={dish.dish_id}
          style={{ animationDelay: `${index * 80}ms` }}
          className="animate-pop"
        >
          <DishTile
            dish={dish}
            isBusy={isBusy}
            onPick={() =>
              onPick(
                `${dish.name} from ${dish.restaurant_name} for ${rupees(dish.price)}`,
              )
            }
          />
        </li>
      ))}
    </ul>
  );
}
