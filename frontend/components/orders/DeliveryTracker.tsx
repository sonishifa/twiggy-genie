"use client";

import dynamic from "next/dynamic";
import { minutesLeft, progressAt } from "@/lib/delivery";
import { rupees } from "@/lib/format";
import { useDelivery } from "@/lib/use-delivery";
import { secondaryButton } from "../ui/button";
import { card } from "../ui/card";
import { ErrorMessage } from "../ui/ErrorMessage";
import { Icon } from "../ui/Icon";
import { Confetti } from "../scene/Confetti";
import { DeliverySteps } from "./DeliverySteps";
import { StepArt } from "./StepArt";

const DeliveryMap = dynamic(() => import("./DeliveryMap"), { ssr: false });

export function DeliveryTracker({ orderId }: { orderId: string }) {
  const { delivery, now, error, isPending, cancel } = useDelivery(orderId);

  if (!delivery)
    return error ? (
      <ErrorMessage>{error}</ErrorMessage>
    ) : (
      <p className="text-muted">Loading…</p>
    );

  const { order } = delivery;
  const isCancelled = order.status === "CANCELLED";
  const { step, ridden } = progressAt(delivery, now);
  const minutes = minutesLeft(delivery, now);

  return (
    <div className="grid gap-6 md:grid-cols-[1fr_22rem] md:items-start">
      {!isCancelled && (
        <div className="-mx-5 -mt-6 h-[44dvh] overflow-hidden bg-mist md:mx-0 md:mt-0 md:h-[calc(100dvh-7.75rem)] md:rounded-3xl">
          <DeliveryMap delivery={delivery} ridden={ridden} />
        </div>
      )}
      <div
        className={`${card} relative flex flex-col gap-5 ${isCancelled ? "" : "-mt-14 md:mt-0"}`}
      >
        {!isCancelled && step === "DELIVERED" && <Confetti />}
        <div className="flex items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl">
              {isCancelled
                ? "This order was cancelled"
                : step === "DELIVERED"
                  ? "Delivered. Enjoy!"
                  : `${minutes} ${minutes === 1 ? "minute" : "minutes"} away`}
            </h1>
            <p className="text-muted">From {order.restaurant_name}</p>
          </div>
          <StepArt step={isCancelled ? "CANCELLED" : step} className="h-20" />
        </div>
        {!isCancelled && <DeliverySteps current={step} />}
        <ul className="border-t border-line pt-4">
          {order.items.map((item) => (
            <li key={`${item.dish_id} ${item.member_name}`}>
              {item.quantity} × {item.name}
              {item.member_name && ` for ${item.member_name}`}
            </li>
          ))}
          <li className="mt-2 flex items-center gap-2">
            <Icon name="home" className="size-5 text-jamun" />
            {order.address}
          </li>
          <li className="flex items-center gap-2">
            <Icon name="cash" className="size-5 text-jamun" />
            {rupees(order.total)}, cash on delivery
          </li>
        </ul>
        {order.can_cancel && (
          <button
            className={secondaryButton}
            onClick={cancel}
            disabled={isPending}
          >
            Cancel order
          </button>
        )}
        <ErrorMessage>{error}</ErrorMessage>
        {!isCancelled && (
          <p className="text-sm text-muted">
            This is a demo: the rider is simulated, and time runs faster than in
            real life.
          </p>
        )}
      </div>
    </div>
  );
}
