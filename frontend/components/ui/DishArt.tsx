import Image from "next/image";
import { dishArt } from "@/lib/dish-art";

type DishArtProps = {
  dish: string;
  className: string;
  isFirstView?: boolean;
};

/** Decorative, because the dish's name is always written next to it. */
export function DishArt({
  dish,
  className,
  isFirstView = false,
}: DishArtProps) {
  return (
    <span className={`relative block shrink-0 overflow-hidden ${className}`}>
      <Image src={dishArt(dish)} alt="" fill preload={isFirstView} />
    </span>
  );
}
