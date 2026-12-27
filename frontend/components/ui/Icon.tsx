const PATHS = {
  chat: "M4 5h16v11H9l-5 4z",
  bag: "M5 8h14l1 12H4zM9 8a3 3 0 0 1 6 0",
  person: "M16 8a4 4 0 1 1-8 0a4 4 0 1 1 8 0M4 21c1-5 4-7 8-7s7 2 8 7",
  star: "M12 3l2.7 5.8 6.3.8-4.6 4.4 1.2 6.3L12 17.2 6.4 20.3l1.2-6.3L3 9.6l6.3-.8z",
  pin: "M12 21c-5-6-7-9-7-12a7 7 0 0 1 14 0c0 3-2 6-7 12zM14 9a2 2 0 1 1-4 0a2 2 0 1 1 4 0",
  down: "M6 9l6 6 6-6",
  send: "M5 12h14M13 6l6 6-6 6",
  mic: "M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v3",
  sound: "M4 9h4l5-4v14l-5-4H4zM17 9a4 4 0 0 1 0 6",
  close: "M6 6l12 12M18 6L6 18",
  target:
    "M19 12a7 7 0 1 1-14 0a7 7 0 1 1 14 0M12 2v3M12 19v3M2 12h3M19 12h3M13 12a1 1 0 1 1-2 0a1 1 0 1 1 2 0",
  check: "M5 12l5 5 9-10",
  home: "M4 11l8-7 8 7v9H4z",
  cash: "M3 7h18v10H3zM14 12a2 2 0 1 1-4 0a2 2 0 1 1 4 0",
};

export type IconName = keyof typeof PATHS;

export function Icon({
  name,
  className = "size-6",
}: {
  name: IconName;
  className?: string;
}) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={`shrink-0 ${className}`}
    >
      <path d={PATHS[name]} />
    </svg>
  );
}
