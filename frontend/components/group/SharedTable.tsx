import { card } from "../ui/card";
import { rupees } from "@/lib/format";
import type { GroupTable } from "@/lib/group";

export function SharedTable({ table }: { table: GroupTable }) {
  const host = table.host_name;
  return (
    <section
      aria-label="Everyone's dishes"
      className={`${card} flex flex-col gap-4 md:self-start`}
    >
      <h2 className="text-2xl">Everyone&apos;s dishes</h2>
      <ul className="flex flex-col gap-2">
        {table.items.map((line, index) => (
          <li key={index} className="flex justify-between gap-3">
            <span>
              {line.quantity} × {line.name}
              <span className="block text-sm text-muted">
                {line.is_mine ? "You" : (line.member_name ?? host)}
              </span>
            </span>
            <span>{rupees(line.subtotal)}</span>
          </li>
        ))}
      </ul>
      <p className="flex justify-between border-t border-line pt-3 font-semibold">
        <span>Total</span>
        <span>{rupees(table.total)}</span>
      </p>
      <p className="text-sm text-muted">
        {host} will check and place the order.
      </p>
    </section>
  );
}
