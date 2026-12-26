export function Rider({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 112 110" aria-hidden className={className}>
      <g className="fill-ink">
        <circle cx="32" cy="92" r="14" />
        <circle cx="92" cy="92" r="14" />
      </g>
      <path
        className="fill-mango"
        d="M10 36h30c2 0 4 2 4 4v24H6V40c0-2 2-4 4-4z"
      />
      <g className="fill-jamun">
        <path d="M18 84c0-14 10-20 24-20h18l6 14h10l6-30h10l-2 6-6 2 10 28H76l-4 8H46c-2-8-10-12-18-8z" />
        <path d="M50 26c0-9 6-14 14-14s13 6 13 14H64v10c-9 0-14-4-14-10z" />
      </g>
      <path
        fill="#f4f1ff"
        d="M48 66c-2-14 0-24 10-26s14 6 14 12l12 4-2 7-20-3 2 8 8 14h-8L54 72z"
      />
      <path fill="#c98352" d="M64 26h12c0 8-4 11-12 11z" />
      <g fill="#fff">
        <circle cx="32" cy="92" r="5" />
        <circle cx="92" cy="92" r="5" />
      </g>
    </svg>
  );
}
