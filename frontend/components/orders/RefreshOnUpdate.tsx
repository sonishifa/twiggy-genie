"use client";

import { useRouter } from "next/navigation";
import { useOrderUpdates } from "@/lib/use-order-updates";

/** Reloads the page's data from the server whenever an order moves on. */
export function RefreshOnUpdate() {
  const router = useRouter();
  useOrderUpdates({ onUpdate: router.refresh, onConnect: router.refresh });
  return null;
}
