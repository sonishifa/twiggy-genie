import { type Moment, outfitFor } from "@/lib/moment";
import { Genie } from "../brand/Genie";
import { FloatingDishes } from "../scene/FloatingDishes";
import { Sky } from "../scene/Sky";

type HeroProps = {
  name: string;
  /** Both are missing until they have loaded. */
  moment?: Moment;
  tagline?: string;
};

export function Hero({ name, moment, tagline }: HeroProps) {
  return (
    <div className="relative isolate flex items-end justify-between gap-8 rounded-b-[2.5rem] bg-jamun px-5 pt-8 pb-14 text-white md:gap-16 md:px-8">
      {moment && <Sky moment={moment} />}
      <div className="pb-2">
        <h1 className="text-[2.75rem] leading-none font-extrabold md:text-6xl">
          Bhookh lagi, {name}?
        </h1>
        <p className="mt-2 min-h-14 text-lg leading-7">
          {tagline && <span className="animate-appear">{tagline}</span>}
        </p>
      </div>
      <div className="relative shrink-0">
        {moment && (
          <FloatingDishes dishes={moment.dishes.map(({ name }) => name)} />
        )}
        <Genie
          outfit={moment && outfitFor(moment)}
          className="h-32 animate-float overflow-visible md:h-44"
        />
      </div>
    </div>
  );
}
