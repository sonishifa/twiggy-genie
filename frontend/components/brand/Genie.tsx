export function Genie({ className }: { className?: string }) {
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
      <g className="fill-ink">
        <circle cx="51" cy="43" r="3.4" />
        <circle cx="69" cy="43" r="3.4" />
      </g>
      <path
        className="stroke-ink"
        d="M51 52c5 6 13 6 18 0"
        strokeWidth="3.4"
        fill="none"
        strokeLinecap="round"
      />
    </svg>
  );
}
