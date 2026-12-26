"use client";

import Link from "next/link";
import { useState } from "react";
import { api } from "@/lib/api";
import type { Order } from "@/lib/chat";
import { formatTime, rupees } from "@/lib/format";
import { useAction } from "@/lib/use-action";
import { primaryButton, secondaryButton } from "../ui/button";
import { card } from "../ui/card";
import { DishPhoto } from "../ui/DishPhoto";
import { ErrorMessage } from "../ui/ErrorMessage";
import { OrderAgain } from "./OrderAgain";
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

  const isFinished = ["DELIVERED", "CANCELLED"].includes(order.status);

  return (
    <article className={`${card} flex flex-col gap-4`}>
      <header className="flex flex-wrap items-baseline justify-between gap-x-4">
        <h2 className="text-xl">{order.restaurant_name}</h2>
        <p className="text-muted">{formatTime(order.placed_at)}</p>
      </header>
      <ul className="flex flex-col gap-2">
        {order.items.map((item) => (
          <li
            key={`${item.dish_id} ${item.member_name}`}
            className="flex items-center gap-3"
          >
            <DishPhoto
              dish={item.name}
              sizes="64px"
              className="size-16 rounded-2xl"
            />
            <p>
              {item.quantity} × {item.name}
              {item.member_name && ` for ${item.member_name}`}
            </p>
          </li>
        ))}
      </ul>
      <OrderStatus status={order.status} />
      <footer className="flex flex-wrap items-center justify-between gap-3">
        <p>
          <strong>{rupees(order.total)}</strong> to {order.address}
        </p>
        <div className="flex gap-3">
          {!isFinished && (
            <Link href={`/orders/${order.id}`} className={primaryButton}>
              Track on map
            </Link>
          )}
          {order.can_cancel && (
            <button
              className={secondaryButton}
              onClick={cancel}
              disabled={isPending}
            >
              Cancel order
            </button>
          )}
        </div>
      </footer>
      {isFinished && <OrderAgain order={order} />}
      <ErrorMessage>{error}</ErrorMessage>
    </article>
  );
}
