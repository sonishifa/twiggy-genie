import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { RefreshOnUpdate } from "@/components/orders/RefreshOnUpdate";
import { OrderCard } from "@/components/orders/OrderCard";
import type { Order } from "@/lib/chat";
import { readAsUser } from "@/lib/session";

export const metadata: Metadata = { title: "Your orders" };

export default function OrdersPage() {
  return (
    <div className="mx-auto flex max-w-2xl flex-col gap-6">
      <h1 className="text-3xl">Your orders</h1>
      <RefreshOnUpdate />
      <Suspense fallback={<p className="text-muted">Loading…</p>}>
        <OrderList />
      </Suspense>
    </div>
  );
}

async function OrderList() {
  const orders = await readAsUser<Order[]>("/api/orders");
  if (orders.length === 0) {
    return (
      <p className="text-muted">
        Nothing ordered yet.{" "}
        <Link href="/chat" className="font-semibold text-jamun underline">
          Ask Genie for something
        </Link>
      </p>
    );
  }
  // The status in the key replaces a card whose order has moved on.
  return orders.map((order) => (
    <OrderCard key={`${order.id} ${order.status}`} order={order} />
  ));
}
