// Original site mark: a basketball whose seams form a rising value line.
export default function Logo({ size = 34 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" role="img" aria-label="Basketball Lab logo">
      <defs>
        <radialGradient id="logo-ball" cx="35%" cy="30%" r="75%">
          <stop offset="0%" stopColor="#FFB054" />
          <stop offset="55%" stopColor="#F07A1A" />
          <stop offset="100%" stopColor="#B4500C" />
        </radialGradient>
      </defs>
      <circle cx="20" cy="20" r="18" fill="url(#logo-ball)" />
      <g fill="none" stroke="#1A0E05" strokeWidth="1.6" strokeLinecap="round" opacity="0.85">
        <path d="M20 2v36" />
        <path d="M2 20h36" />
        <path d="M7.5 7.5c5 4.5 5 20.5 0 25" />
        <path d="M32.5 7.5c-5 4.5-5 20.5 0 25" />
      </g>
      {/* rising value line */}
      <path
        d="M8 27l7-6 5 3 10-10"
        fill="none"
        stroke="#FFF3D6"
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path d="M26 14h4v4" fill="none" stroke="#FFF3D6" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
