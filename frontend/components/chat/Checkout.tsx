import type { Cart, Confirmation } from "@/lib/chat";
import { rupees } from "@/lib/format";
import { mangoButton } from "../ui/button";
import { Icon } from "../ui/Icon";

export type CheckoutProps = {
  confirmation: Confirmation;
  cart: Cart;
  address: string;
  isBusy: boolean;
  onConfirm: (id: string) => void;
};

/** Everything someone agrees to with one tap. */
export function Checkout({
  confirmation: { id, total, isSecond, checks },
  cart,
  address,
  isBusy,
  onConfirm,
}: CheckoutProps) {
  return (
    <section aria-label="Checkout" className="flex flex-col gap-3">
      <dl className="grid grid-cols-[1fr_auto] gap-x-4 gap-y-1">
        <dt>Dishes</dt>
        <dd className="text-right">{rupees(cart.total)}</dd>
        <dt>Delivery</dt>
        <dd className="text-right">Free</dd>
        <dt className="text-lg font-semibold">To pay</dt>
        <dd className="text-right text-lg font-semibold">{rupees(total)}</dd>
      </dl>
      <p className="flex items-center gap-2">
        <Icon name="home" className="size-5 text-jamun" />
        {address}, in about {cart.eta_minutes} min
      </p>
      <p className="flex items-center gap-2">
        <Icon name="cash" className="size-5 text-jamun" />
        Cash on delivery
      </p>
      {checks.length > 0 && (
        <ul aria-label="Checked for you" className="flex flex-wrap gap-2">
          {checks.map((check) => (
            <li
              key={check}
              className="flex items-center gap-1 rounded-full bg-lilac/25 py-1 pr-3 pl-2 text-sm font-semibold text-jamun"
            >
              <Icon name="check" className="size-4" />
              {check}
            </li>
          ))}
        </ul>
      )}
      {isSecond && (
        <p className="font-semibold">
          This is a large order. Please confirm once more.
        </p>
      )}
      <button
        className={mangoButton}
        disabled={isBusy}
        onClick={() => onConfirm(id)}
      >
        {isSecond ? "Yes, order for" : "Confirm order for"} {rupees(total)}
      </button>
    </section>
  );
}
