import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { rupees } from "@/lib/format";
import type { GroupTable, Menu } from "@/lib/group";
import { useAction } from "@/lib/use-action";
import { DishPhoto } from "../ui/DishPhoto";
import { ErrorMessage } from "../ui/ErrorMessage";
import { QuantityStepper } from "../ui/QuantityStepper";

type FriendMenuProps = {
  code: string;
  table: GroupTable;
  onChange: (table: GroupTable) => void;
};

/** The restaurant's dishes that suit this friend. The server checks every choice again. */
export function FriendMenu({ code, table, onChange }: FriendMenuProps) {
  const [menu, setMenu] = useState<Menu>();
  const { error, isPending, run } = useAction();

  useEffect(() => {
    run(async () => setMenu(await api<Menu>(`groups/${code}/menu`)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [code]);

  const change = (dishId: string, quantity: number) =>
    run(async () => {
      const path = `groups/${code}/items/${dishId}`;
      onChange(
        await api<GroupTable>(path, { method: "PUT", body: { quantity } }),
      );
    });

  const mine = new Map(
    table.items
      .filter((line) => line.is_mine)
      .map((line) => [line.dish_id, line.quantity]),
  );
  const allowed = menu?.dishes.filter((dish) => dish.allowed) ?? [];
  const hidden = (menu?.dishes.length ?? 0) - allowed.length;

  return (
    <section aria-label="Menu" className="flex flex-col gap-4">
      <h2 className="text-2xl">Pick your dishes</h2>
      <ErrorMessage>{error}</ErrorMessage>
      {menu?.warnings.map((warning) => (
        <p key={warning} className="rounded-lg bg-mist p-3 text-sm">
          {warning}
        </p>
      ))}
      {!menu && !error && <p className="text-muted">Loading…</p>}
      <ul className="flex flex-col divide-y divide-line">
        {allowed.map((dish) => (
          <li
            key={dish.id}
            className="flex items-center justify-between gap-4 py-3"
          >
            <DishPhoto
              dish={dish.name}
              sizes="80px"
              className="size-20 rounded-2xl"
            />
            <div className="min-w-0 flex-1">
              <p className="leading-tight font-semibold">{dish.name}</p>
              <p className="text-muted">{rupees(dish.price)}</p>
            </div>
            <QuantityStepper
              name={dish.name}
              quantity={mine.get(dish.id) ?? 0}
              isBusy={isPending}
              onChange={(quantity) => change(dish.id, quantity)}
            />
          </li>
        ))}
      </ul>
      {hidden > 0 && (
        <p className="text-muted">
          {hidden} {hidden === 1 ? "dish is" : "dishes are"} hidden because of
          your diet or allergies.
        </p>
      )}
    </section>
  );
}
