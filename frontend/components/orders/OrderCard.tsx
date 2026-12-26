"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { Order } from "@/lib/chat";
import { formatTime, rupees } from "@/lib/format";
import { useAction } from "@/lib/use-action";
import { secondaryButton } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";
import { OrderStatus } from "./OrderStatus";

export function OrderCard({ order: initialOrder }: { order: Order }) {
  const [order, setOrder] = useState(initialOrder);
  const { error, isPending, run } = useAction();

  const cancel = () =>
    run(async () =>
      setOrder(
        await api<Order>(`orders/${order.id}/cancel`, { method: "POST" }),
      ),
    );

  return (
    <article className="flex flex-col gap-4 rounded-2xl border border-line p-5">
      <header className="flex flex-wrap items-baseline justify-between gap-x-4">
        <h2 className="text-xl">{order.restaurant_name}</h2>
        <p className="text-muted">{formatTime(order.placed_at)}</p>
      </header>
      <ul>
        {order.items.map((item) => (
          <li key={`${item.dish_id} ${item.member_name}`}>
            {item.quantity} × {item.name}
            {item.member_name && ` for ${item.member_name}`}
          </li>
        ))}
      </ul>
      <OrderStatus status={order.status} />
      <footer className="flex flex-wrap items-center justify-between gap-3">
        <p>
          <strong>{rupees(order.total)}</strong> to {order.address}
        </p>
        {order.can_cancel && (
          <button
            className={secondaryButton}
            onClick={cancel}
            disabled={isPending}
          >
            Cancel order
          </button>
        )}
      </footer>
      <ErrorMessage>{error}</ErrorMessage>
    </article>
  );
}
