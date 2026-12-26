import Image from "next/image";
import { photoSlug } from "@/lib/dish-photo";

type DishPhotoProps = {
  dish: string;
  /** The width it is shown at, as in the HTML sizes attribute. */
  sizes: string;
  className: string;
  isFirstView?: boolean;
};

/** Decorative, because the dish's name is always written next to it. */
export function DishPhoto({
  dish,
  sizes,
  className,
  isFirstView = false,
}: DishPhotoProps) {
  return (
    <span
      className={`relative block shrink-0 overflow-hidden bg-mist ${className}`}
    >
      <Image
        src={`/dishes/${photoSlug(dish)}.webp`}
        alt=""
        fill
        sizes={sizes}
        preload={isFirstView}
        className="object-cover"
      />
    </span>
  );
}
