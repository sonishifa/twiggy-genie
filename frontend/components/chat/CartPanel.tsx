import type { ReactNode } from "react";
import type { Cart } from "@/lib/chat";
import { rupees } from "@/lib/format";
import { secondaryButton } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";

type CartPanelProps = {
  cart?: Cart;
  error?: string;
  isBusy: boolean;
  onChangeQuantity: (dishId: string, quantity: number) => void;
  /** Missing while there is already an order to confirm. */
  onReview?: () => void;
  children: ReactNode;
};

export function CartPanel(props: CartPanelProps) {
  const { cart, error } = props;
  return (
    <section
      aria-label="Your cart"
      className="flex flex-col gap-4 rounded-2xl border border-line p-5 md:self-start md:overflow-y-auto"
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
  onReview,
  children,
}: CartPanelProps & { cart: Cart }) {
  return (
    <>
      <p className="font-semibold">{cart.restaurant?.name}</p>
      <ul className="flex flex-col gap-3">
        {cart.items.map(({ dish_id: dishId, name, quantity, subtotal }) => (
          <li key={dishId} className="flex items-center justify-between gap-3">
            <div>
              <p>{name}</p>
              <p className="text-muted">{rupees(subtotal)}</p>
            </div>
            <div className="flex items-center rounded-full border border-line">
              <button
                className="size-11"
                aria-label={`One less ${name}`}
                disabled={isBusy}
                onClick={() => onChangeQuantity(dishId, quantity - 1)}
              >
                −
              </button>
              <span className="min-w-6 text-center font-semibold">
                {quantity}
              </span>
              <button
                className="size-11"
                aria-label={`One more ${name}`}
                disabled={isBusy}
                onClick={() => onChangeQuantity(dishId, quantity + 1)}
              >
                +
              </button>
            </div>
          </li>
        ))}
      </ul>
      <dl className="grid grid-cols-2 gap-y-1 border-t border-line pt-3">
        <dt>Total</dt>
        <dd className="text-right font-semibold">{rupees(cart.total)}</dd>
        <dt>Arrives in about</dt>
        <dd className="text-right font-semibold">{cart.eta_minutes} min</dd>
      </dl>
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
    </>
  );
}
