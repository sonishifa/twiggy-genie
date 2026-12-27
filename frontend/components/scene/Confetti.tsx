const COLORS = ["bg-mango", "bg-lilac", "bg-blush", "bg-jamun"];
const PIECES = Array.from({ length: 60 }, (_, index) => ({
  className: COLORS[index % COLORS.length],
  style: {
    left: `${(index * 37) % 100}%`,
    animationDelay: `${((index * 13) % 20) * 0.04}s`,
    animationDuration: `${1.8 + ((index * 7) % 10) * 0.12}s`,
  },
}));

/** Falls over the whole page once. */
export function Confetti() {
  return (
    <div
      aria-hidden
      className="pointer-events-none fixed inset-0 z-30 overflow-hidden"
    >
      {PIECES.map(({ className, style }, index) => (
        <span
          key={index}
          style={style}
          className={`absolute -top-6 h-4 w-2 animate-confetti rounded-sm ${className}`}
        />
      ))}
    </div>
  );
}
