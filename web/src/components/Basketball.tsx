// Original basketball illustration (no external asset needed).
export default function Basketball({ size = 80 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 100 100" aria-hidden>
      <defs>
        <radialGradient id="bb-body" cx="35%" cy="30%" r="80%">
          <stop offset="0%" stopColor="#FFB869" />
          <stop offset="50%" stopColor="#E8701A" />
          <stop offset="100%" stopColor="#8F3D08" />
        </radialGradient>
        <pattern id="bb-grain" width="3" height="3" patternUnits="userSpaceOnUse">
          <circle cx="1.5" cy="1.5" r="0.6" fill="#000" opacity="0.18" />
        </pattern>
      </defs>
      <ellipse cx="50" cy="97" rx="30" ry="3" fill="#000" opacity="0.35" />
      <circle cx="50" cy="48" r="45" fill="url(#bb-body)" />
      <circle cx="50" cy="48" r="45" fill="url(#bb-grain)" />
      <g fill="none" stroke="#1C0D03" strokeWidth="2.6" strokeLinecap="round">
        <path d="M50 3v90" />
        <path d="M5 48h90" />
        <path d="M18 16c13 10 13 54 0 64" />
        <path d="M82 16c-13 10-13 54 0 64" />
      </g>
      <ellipse cx="34" cy="24" rx="12" ry="6" fill="#fff" opacity="0.18" transform="rotate(-30 34 24)" />
    </svg>
  );
}
