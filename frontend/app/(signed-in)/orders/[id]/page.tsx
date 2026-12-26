import type { Metadata } from "next";
import { Suspense } from "react";
import { DeliveryTracker } from "@/components/orders/DeliveryTracker";

export const metadata: Metadata = { title: "Track your order" };

export default function TrackPage({ params }: PageProps<"/orders/[id]">) {
  return (
    <Suspense fallback={null}>
      <TrackedOrder params={params} />
    </Suspense>
  );
}

async function TrackedOrder({
  params,
}: Pick<PageProps<"/orders/[id]">, "params">) {
  const { id } = await params;
  return <DeliveryTracker key={id} orderId={id} />;
}
