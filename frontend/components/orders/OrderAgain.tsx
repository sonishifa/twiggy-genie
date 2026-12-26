import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { Order } from "@/lib/chat";
import { useAction } from "@/lib/use-action";
import { primaryButton } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";

/** Fills the cart with the same dishes, asking first if that would empty it. */
export function OrderAgain({ order }: { order: Order }) {
  const router = useRouter();
  const [mustReplace, setMustReplace] = useState(false);
  const { error, isPending, run } = useAction();

  const orderAgain = () =>
    run(async () => {
      try {
        await api(`orders/${order.id}/reorder`, {
          method: "POST",
          body: { replace_cart: mustReplace },
        });
        router.push("/chat");
      } catch (problem) {
        const isCartFull =
          problem instanceof ApiError && problem.code === "CART_NOT_EMPTY";
        setMustReplace(isCartFull);
        if (!isCartFull) throw problem;
      }
    });

  return (
    <div className="flex flex-col items-start gap-2">
      {mustReplace && (
        <p role="status">
          Your cart already has food in it. Replace it with this order?
        </p>
      )}
      <button
        className={primaryButton}
        disabled={isPending}
        onClick={orderAgain}
      >
        {mustReplace ? "Replace my cart" : "Order again"}
      </button>
      <ErrorMessage>{error}</ErrorMessage>
    </div>
  );
}
