import type { ReactNode } from "react";
import type { Cart, CartLine } from "@/lib/chat";
import { rupees } from "@/lib/format";
import { GroupSharing } from "../group/GroupSharing";
import { secondaryButton } from "../ui/button";
import { card } from "../ui/card";
import { ErrorMessage } from "../ui/ErrorMessage";
import { CartItems } from "./CartItems";

type CartPanelProps = {
  cart?: Cart;
  error?: string;
  isBusy: boolean;
  onChangeQuantity: (line: CartLine, quantity: number) => void;
  /** Friends in a group order may have changed the cart. */
  onSync: () => void;
  /** Missing while there is already an order to confirm. */
  onReview?: () => void;
  children: ReactNode;
};

export function CartPanel(props: CartPanelProps) {
  const { cart, error } = props;
  return (
    <section
      id="cart"
      aria-label="Your cart"
      className={`${card} flex flex-col gap-4 md:self-start md:overflow-y-auto`}
    >
      <h2 className="text-2xl">Your cart</h2>
      {cart?.restaurant ? (
        <CartContents {...props} cart={cart} />
      ) : (
        <p className="text-muted">
          {cart ? "Dishes Genie picks will appear here." : "Loading…"}
        </p>
      )}
      <ErrorMessage>{error}</ErrorMessage>
    </section>
  );
}

function CartContents({
  cart,
  isBusy,
  onChangeQuantity,
  onSync,
  onReview,
  children,
}: CartPanelProps & { cart: Cart }) {
  return (
    <>
      <p className="font-semibold">{cart.restaurant?.name}</p>
      <CartItems
        items={cart.items}
        isBusy={isBusy}
        onChangeQuantity={onChangeQuantity}
      />
      {onReview && (
        <dl className="grid grid-cols-2 gap-y-1 border-t border-line pt-3">
          <dt>Total</dt>
          <dd className="text-right font-semibold">{rupees(cart.total)}</dd>
          <dt>Arrives in about</dt>
          <dd className="text-right font-semibold">{cart.eta_minutes} min</dd>
        </dl>
      )}
      {cart.warnings.map((warning) => (
        <p key={warning} className="rounded-lg bg-mist p-3 text-sm">
          {warning}
        </p>
      ))}
      {onReview && (
        <button
          className={secondaryButton}
          disabled={isBusy}
          onClick={onReview}
        >
          Review order
        </button>
      )}
      {children}
      <GroupSharing onCartMayChange={onSync} />
    </>
  );
}
