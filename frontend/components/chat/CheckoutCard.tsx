import { DishPhoto } from "../ui/DishPhoto";
import { Checkout, type CheckoutProps } from "./Checkout";

/** The checkout inside the conversation, for phones, where the cart is further down. */
export function CheckoutCard(props: CheckoutProps) {
  const { restaurant, items } = props.cart;
  return (
    <div className="overflow-hidden rounded-3xl bg-card shadow-lg shadow-jamun/10 md:hidden">
      <ul className="flex">
        {items.slice(0, 3).map((item, index) => (
          <li key={index} className="flex-1">
            <DishPhoto
              dish={item.name}
              sizes="90vw"
              className="h-36 w-full rounded-none"
            />
          </li>
        ))}
      </ul>
      <div className="flex flex-col gap-3 p-5">
        <div>
          {items.map((item, index) => (
            <p key={index} className="text-lg leading-snug font-semibold">
              {item.quantity} × {item.name}
            </p>
          ))}
          <p className="text-muted">{restaurant?.name}</p>
        </div>
        <Checkout {...props} />
      </div>
    </div>
  );
}
