import type { ReactNode } from "react";
import type { Outfit } from "@/lib/moment";

type Mood = "happy" | "thinking" | "joyful" | "sad";
type GenieProps = {
  className?: string;
  mood?: Mood;
  outfit?: Outfit | "receipt" | "chefHat" | "bag";
};

export function Genie({ className, mood = "happy", outfit }: GenieProps) {
  return (
    <svg viewBox="0 0 120 130" aria-hidden className={className}>
      <path
        className="fill-lilac"
        d="M58 128c-20-2-28-12-18-20 8-6 22-4 20-14-1-5-10-6-20-10-14-6-18-16-12-24h64c7 11 2 24-12 31-8 4-4 12-6 20-2 10-8 18-16 17z"
      />
      <g fill="#c98352">
        <path d="M28 64c-14 0-20-9-17-19l9 3c0 5 5 7 12 6zM92 64c14 0 20-9 17-19l-9 3c0 5-5 7-12 6z" />
        <path d="M36 38c0-14 10-22 24-22s24 8 24 22c0 17-10 27-24 27S36 55 36 38z" />
      </g>
      <path
        className="fill-mango"
        d="M34 32c-9-2-12-13-4-18 1-11 14-14 21-8 6-8 19-7 23 1 10-3 18 5 14 14 2 6-3 10-8 11-14-5-32-5-46 0z"
      />
      {MOODS[mood]}
      {outfit && OUTFITS[outfit]}
    </svg>
  );
}

const MOODS: Record<Mood, ReactNode> = {
  happy: (
    <>
      <Eyes className="origin-[60px_43px] animate-blink" />
      <Mouth shape="M51 52c5 6 13 6 18 0" />
    </>
  ),
  thinking: (
    <>
      <Eyes className="animate-look" />
      <Mouth shape="M55 54h10" />
    </>
  ),
  joyful: (
    <>
      <Mouth shape="M46 44c2-5 8-5 10 0M64 44c2-5 8-5 10 0" />
      <path className="fill-ink" d="M50 50h20c0 14-20 14-20 0z" />
    </>
  ),
  sad: (
    <>
      <Eyes />
      <Mouth shape="M45 37l8-4M75 37l-8-4M53 57c4-5 10-5 14 0" />
      <path className="fill-tear" d="M76 47c5 7 3 10 0 10s-5-3 0-10z" />
    </>
  ),
};

function Eyes({ className }: { className?: string }) {
  return (
    <g className={`fill-ink ${className ?? ""}`}>
      <circle cx="51" cy="43" r="3.4" />
      <circle cx="69" cy="43" r="3.4" />
    </g>
  );
}

function Mouth({ shape }: { shape: string }) {
  return (
    <path
      className="stroke-ink"
      d={shape}
      strokeWidth="3.4"
      fill="none"
      strokeLinecap="round"
    />
  );
}

const OUTFITS: Record<NonNullable<GenieProps["outfit"]>, ReactNode> = {
  receipt: (
    <g transform="rotate(10 104 44)">
      <path
        className="fill-white stroke-ink"
        strokeWidth="3"
        strokeLinejoin="round"
        d="M92 20h26v38l-4-4-5 4-4-4-5 4-4-4-4 4z"
      />
      <path className="stroke-lilac" strokeWidth="3" d="M97 29h16M97 37h16" />
    </g>
  ),
  chefHat: (
    <path
      className="fill-white stroke-ink"
      strokeWidth="3"
      strokeLinejoin="round"
      d="M38 30V14C22 10 30-10 44-5 50-18 72-18 77-5 92-10 99 10 83 14v16c-14-6-31-6-45 0z"
    />
  ),
  bag: (
    <>
      <path
        className="stroke-ink"
        strokeWidth="3"
        fill="none"
        d="M97 56c0-14 16-14 16 0"
      />
      <path
        className="fill-mango stroke-ink"
        strokeWidth="3"
        strokeLinejoin="round"
        d="M88 56h34l3 34H85z"
      />
      <path
        className="stroke-ink"
        strokeWidth="3"
        fill="none"
        strokeLinecap="round"
        d="M99 74c3 4 9 4 12 0"
      />
    </>
  ),
  umbrella: (
    <>
      <path
        d="M104 56V-2"
        className="stroke-white"
        strokeWidth="4"
        strokeLinecap="round"
      />
      <path
        className="fill-blush"
        d="M20 6C24-34 122-38 130 0c-10-7-20-6-28 1-8-7-20-7-28 1-8-6-18-6-27 2-8-6-18-5-27 2z"
      />
    </>
  ),
  muffler: (
    <g className="fill-blush">
      <path d="M38 58c12 10 32 10 44 0l4 10c-14 13-38 13-52 0z" />
      <path d="M66 70l14-5 7 30-14 3z" />
      <path
        d="M74 84l11-3M76 92l11-3"
        className="stroke-jamun"
        strokeWidth="2.5"
      />
    </g>
  ),
  sunglasses: (
    <g className="fill-ink stroke-ink" strokeWidth="3" strokeLinejoin="round">
      <path d="M41 37h17c1 12-15 14-17 0zM62 37h17c-2 14-18 12-17 0z" />
      <path d="M36 37h48" />
      <path d="M45 40l5 5M66 40l5 5" className="stroke-lilac" />
    </g>
  ),
  nightcap: (
    <>
      <path
        className="fill-lilac"
        d="M32 26C36 0 62-14 88-4c14 6 20 18 18 30-6-10-12-14-20-14l2 14c-16-6-40-6-56 0z"
      />
      <path
        d="M34 27c16-7 38-7 52 0"
        className="stroke-white"
        strokeWidth="8"
        fill="none"
        strokeLinecap="round"
      />
      <circle cx="106" cy="30" r="7" className="fill-white" />
    </>
  ),
};
