import type { SeasonRow } from "@/lib/api";

// "MIA, from MIL" for players who moved, "Unsigned, last MIA" for players on no roster.
export default function TeamLine({ player: p }: { player: SeasonRow }) {
  if (p.current_team === null) return <>Unsigned, last {p.team}</>;
  if (!p.moved) return <>{p.team}</>;
  return (
    <>
      <span className="font-semibold text-ink">{p.current_team}</span>, from {p.team}
    </>
  );
}
