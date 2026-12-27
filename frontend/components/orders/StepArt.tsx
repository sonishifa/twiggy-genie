import type { ReactNode } from "react";
import type { DeliveryStep } from "@/lib/delivery";
import { Genie } from "../brand/Genie";
import { Rider } from "./Rider";
import { Shop } from "./Shop";

const ART: Record<DeliveryStep | "CANCELLED", ReactNode> = {
  PLACED: <Genie outfit="receipt" className="h-full overflow-visible" />,
  ACCEPTED: <Shop className="h-full" />,
  PREPARING: (
    <Genie outfit="chefHat" className="h-full animate-float overflow-visible" />
  ),
  RIDER_AT_RESTAURANT: (
    <>
      <Shop className="h-full" />
      <Rider className="-ml-6 h-3/4 self-end" />
    </>
  ),
  PICKED_UP: (
    <Genie
      mood="joyful"
      outfit="bag"
      className="h-full animate-float overflow-visible"
    />
  ),
  ON_THE_WAY: <Rider className="h-full animate-ride" />,
  DELIVERED: (
    <Genie mood="joyful" className="h-full animate-dance overflow-visible" />
  ),
  CANCELLED: <Genie mood="sad" className="h-full" />,
};

/** A cartoon of what is happening to an order. Decorative, as the step is also written. */
export function StepArt({
  step,
  className,
}: {
  step: keyof typeof ART;
  className: string;
}) {
  return (
    <span
      key={step}
      aria-hidden
      className={`flex shrink-0 animate-pop ${className}`}
    >
      {ART[step]}
    </span>
  );
}
