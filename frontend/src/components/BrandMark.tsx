export function BrandMark({
  className = "h-7 w-7",
  inverted = false,
}: {
  className?: string;
  inverted?: boolean;
}) {
  const bg = inverted ? "#17273B" : "#101C2B";
  const ring = "#C7AD80";
  const fg = "#F4F3EF";
  return (
    <svg
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="NightOwl Intelligence emblem"
    >
      <rect width="32" height="32" rx="3" fill={bg} stroke={ring} strokeWidth="1" strokeOpacity="0.55" />
      <path
        d="M19.8 7.5a8.4 8.4 0 1 0 3.7 15.6 6.8 6.8 0 1 1-3.7-15.6Z"
        fill={fg}
      />
      <circle cx="19.6" cy="13.8" r="1.9" fill={ring} />
      <path
        d="M8.5 23.2h15"
        stroke={ring}
        strokeWidth="1.2"
        strokeLinecap="square"
        strokeOpacity="0.7"
      />
    </svg>
  );
}
