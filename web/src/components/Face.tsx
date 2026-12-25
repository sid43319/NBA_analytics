import { splitName } from "@/lib/api";
import { team } from "@/lib/teams";

type Props = { playerId: number; name: string; teamAbbr: string; size?: number };

// Round face crop from public/faces (src/scripts/fetch_faces.py). The initials
// sit behind the photo, so players without one still get a finished badge. The
// photo is a CSS background because a missing one then draws nothing at all.
export default function Face({ playerId, name, teamAbbr, size = 48 }: Props) {
  const t = team(teamAbbr);
  const { first, last } = splitName(name);
  return (
    <span
      className="relative grid shrink-0 place-items-center overflow-hidden rounded-full"
      style={{
        width: size,
        height: size,
        background: `linear-gradient(160deg, ${t.accent}66, ${t.base})`,
        boxShadow: `0 0 0 2px ${t.accent}`,
      }}
      aria-hidden
    >
      <span className="font-display font-bold uppercase text-white/90" style={{ fontSize: size * 0.4 }}>
        {(first[0] ?? "") + last[0]}
      </span>
      <span className="absolute inset-0 bg-cover" style={{ backgroundImage: `url(/faces/${playerId}.webp)` }} />
    </span>
  );
}
