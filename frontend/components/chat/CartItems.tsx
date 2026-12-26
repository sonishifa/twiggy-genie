import type { Cart, CartLine } from "@/lib/chat";
import { rupees } from "@/lib/format";
import { DishPhoto } from "../ui/DishPhoto";
import { QuantityStepper } from "../ui/QuantityStepper";

type CartItemsProps = {
  items: Cart["items"];
  isBusy: boolean;
  onChangeQuantity: (line: CartLine, quantity: number) => void;
};

/** The dishes, listed under each person's name once friends have joined. */
export function CartItems({ items, isBusy, onChangeQuantity }: CartItemsProps) {
  const people = Map.groupBy(items, (line) => line.member_id ?? null);
  const isShared = people.size > 1 || !people.has(null);

  return [...people].map(([memberId, lines]) => (
    <div key={memberId}>
      {isShared && (
        <p className="mb-2 flex justify-between font-semibold">
          <span>{lines[0].member_name ?? "You"}</span>
          <span>
            {rupees(lines.reduce((sum, line) => sum + line.subtotal, 0))}
          </span>
        </p>
      )}
      <ul className="flex flex-col gap-3">
        {lines.map((line) => (
          <li
            key={line.dish_id}
            className="flex items-center justify-between gap-3"
          >
            <DishPhoto
              dish={line.name}
              sizes="56px"
              className="size-14 rounded-2xl"
            />
            <div className="min-w-0 flex-1">
              <p className="leading-tight">{line.name}</p>
              <p className="text-muted">{rupees(line.subtotal)}</p>
            </div>
            <QuantityStepper
              name={line.name}
              quantity={line.quantity}
              isBusy={isBusy}
              onChange={(quantity) => onChangeQuantity(line, quantity)}
            />
          </li>
        ))}
      </ul>
    </div>
  ));
}
