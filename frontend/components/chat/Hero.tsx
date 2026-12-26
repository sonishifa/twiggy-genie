import { Genie } from "../brand/Genie";

export function Hero({ name }: { name: string }) {
  return (
    <div className="flex items-end justify-between gap-2 rounded-b-[2.5rem] bg-jamun px-5 pt-2 pb-14 text-white md:px-8">
      <div className="pb-2">
        <h1 className="text-[2.75rem] leading-none font-extrabold md:text-6xl">
          Bhookh lagi, {name}?
        </h1>
        <p className="mt-2 text-lg">Tell me the craving.</p>
      </div>
      <Genie className="h-32 shrink-0 md:h-44" />
    </div>
  );
}
