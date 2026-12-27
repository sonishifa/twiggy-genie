/** A smiling restaurant. */
export function Shop({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 110 110" aria-hidden className={className}>
      <path className="fill-mist" d="M14 44h82v58H14z" />
      <path className="fill-jamun" d="M42 74h26v28H42z" />
      <path
        className="fill-mango"
        d="M16 14h78l10 28c0 12-19 12-20 1-1 11-18 11-19 0-1 11-19 11-20 0-1 11-18 11-19 0-1 11-20 11-20-1z"
      />
      <path
        className="fill-lilac"
        d="M35 14h14l-4 29c-1 11-18 11-19 0zM62 14h14l8 29c-1 11-18 11-19 0z"
      />
      <g className="fill-ink">
        <circle cx="30" cy="66" r="3.4" />
        <circle cx="80" cy="66" r="3.4" />
      </g>
      <path
        className="stroke-ink"
        d="M48 64c4 5 10 5 14 0"
        strokeWidth="3.4"
        fill="none"
        strokeLinecap="round"
      />
    </svg>
  );
}
