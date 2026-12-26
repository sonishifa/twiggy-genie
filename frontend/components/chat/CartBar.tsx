import type { Cart } from "@/lib/chat";
import { rupees } from "@/lib/format";
import { Icon } from "../ui/Icon";

/** Leads to the cart on phones, where it sits below the conversation. */
export function CartBar({ cart }: { cart: Cart }) {
  const count = cart.items.reduce((sum, item) => sum + item.quantity, 0);
  return (
    <a
      href="#cart"
      className="mx-5 flex min-h-12 items-center gap-2 rounded-full bg-mango px-5 font-semibold md:hidden"
    >
      <Icon name="bag" />
      {count} {count === 1 ? "dish" : "dishes"} · {rupees(cart.total)}
      <span className="ml-auto">View cart</span>
    </a>
  );
}
