import { useEffect, useState } from "react";
import { api } from "./api";
import type { Delivery } from "./delivery";
import { useAction } from "./use-action";
import { useOrderUpdates } from "./use-order-updates";

const TICK = 100;

/** An order's delivery and the server's current time, which keeps running in between. */
export function useDelivery(orderId: string) {
  const [delivery, setDelivery] = useState<Delivery>();
  const [now, setNow] = useState(0);
  const [clockOffset, setClockOffset] = useState(0);
  const { error, isPending, run } = useAction();

  async function show() {
    const loaded = await api<Delivery>(`orders/${orderId}/tracking`);
    const serverNow = Date.parse(loaded.now);
    setDelivery(loaded);
    setClockOffset(serverNow - Date.now());
    setNow(serverNow);
  }
  const load = () => run(show);
  const cancel = () =>
    run(async () => {
      await api(`orders/${orderId}/cancel`, { method: "POST" });
      await show();
    });

  useOrderUpdates({ onUpdate: load, onConnect: load });

  const isMoving =
    delivery !== undefined &&
    !["DELIVERED", "CANCELLED"].includes(delivery.order.status);
  useEffect(() => {
    if (!isMoving) return;
    const timer = setInterval(() => setNow(Date.now() + clockOffset), TICK);
    return () => clearInterval(timer);
  }, [isMoving, clockOffset]);

  return { delivery, now, error, isPending, cancel };
}
