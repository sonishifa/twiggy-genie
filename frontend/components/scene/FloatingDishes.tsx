import { DishArt } from "../ui/DishArt";

const PLACES = [
  "-left-[35%] top-[2%]",
  "-left-[20%] bottom-0 [animation-delay:-1.6s]",
  "-right-[5%] -bottom-[6%] [animation-delay:-3.1s]",
];

/** Dishes that suit the moment, drifting around Genie and scaling with it. They are listed below as well. */
export function FloatingDishes({ dishes }: { dishes: string[] }) {
  return dishes.slice(0, PLACES.length).map((dish, index) => (
    <span
      key={dish}
      aria-hidden
      className={`absolute w-[38%] animate-float ${PLACES[index]}`}
    >
      <DishArt
        dish={dish}
        className="aspect-square w-full animate-pop rounded-full border-2 border-white"
      />
    </span>
  ));
}
