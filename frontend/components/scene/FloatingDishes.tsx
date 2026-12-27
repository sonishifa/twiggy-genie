import { DishArt } from "../ui/DishArt";

const PLACES = [
  "-left-9 top-0 md:-left-16 md:top-2",
  "-left-5 bottom-0 [animation-delay:-1.6s] md:-left-10",
  "-right-1 -bottom-2 [animation-delay:-3.1s] md:-right-3",
];

/** Dishes that suit the moment, drifting around Genie. They are listed below as well. */
export function FloatingDishes({ dishes }: { dishes: string[] }) {
  return dishes.slice(0, PLACES.length).map((dish, index) => (
    <span
      key={dish}
      aria-hidden
      className={`absolute animate-float ${PLACES[index]}`}
    >
      <DishArt
        dish={dish}
        className="size-11 animate-pop rounded-full border-2 border-white md:size-16"
      />
    </span>
  ));
}
