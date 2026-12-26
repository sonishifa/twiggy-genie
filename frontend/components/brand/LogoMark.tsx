/** The letter g as a smiling genie, with a twig on top. */
export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="16 0 88 118" aria-hidden className={className}>
      <g
        fill="none"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path
          strokeWidth="13"
          d="M81 54a25 25 0 1 1-50 0a25 25 0 1 1 50 0zM81 32V84C81 101 69 109 55 109 45 109 37 104 33 96"
        />
        <path strokeWidth="4" d="M47 60c4 6 14 6 18 0" />
      </g>
      <g fill="currentColor">
        <circle cx="48" cy="50" r="3.8" />
        <circle cx="64" cy="50" r="3.8" />
      </g>
      <g className="fill-mango">
        <path
          transform="translate(80 25) rotate(-6) scale(.95)"
          d="M0 0C-3-11 4-21 17-23 19-10 12-1 0 0z"
        />
        <path
          transform="translate(79 25) rotate(-88) scale(.72)"
          d="M0 0C-3-11 4-21 17-23 19-10 12-1 0 0z"
        />
      </g>
    </svg>
  );
}
