import Link from "next/link";
import { api, fmt, MOVE_VERB, nextSeason, type SeasonRow } from "@/lib/api";
import { team, tierStyle } from "@/lib/teams";
import ApiDown from "@/components/ApiDown";
import Face from "@/components/Face";

export const metadata = { title: "Who moved · NBA Value Calculator" };

function MoveRow({ p }: { p: SeasonRow }) {
  const from = team(p.team);
  const to = team(p.current_team);
  return (
    <li>
      <Link
        href={`/player/${p.player_id}`}
        className="group grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-2 border-b border-line px-4 py-3 transition hover:bg-white/[0.03] sm:px-6 md:grid-cols-[minmax(0,1.1fr)_minmax(0,1.4fr)_9rem_4rem]"
      >
        <span className="flex min-w-0 items-center gap-3.5">
          <Face playerId={p.player_id} name={p.name} teamAbbr={p.current_team ?? p.team} />
          <span className="min-w-0">
            <span className="block truncate font-display text-xl font-bold leading-tight transition group-hover:text-gold">{p.name}</span>
            <span className="block text-xs" style={{ color: tierStyle(p.tier).color }}>
              {p.tier}
            </span>
          </span>
        </span>
        <span className="order-3 col-span-2 flex min-w-0 items-center gap-2.5 text-sm md:order-none md:col-span-1">
          <span className="truncate text-muted">
            {from.name}
          </span>
          <span className="text-dim" aria-label="to">→</span>
          <span className="flex min-w-0 items-center gap-2 font-semibold">
            <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: to.accent }} aria-hidden />
            <span className="truncate">{to.name}</span>
          </span>
          <span className="ml-auto shrink-0 text-xs text-muted md:hidden">{how(p)}</span>
        </span>
        <span className="hidden text-xs text-muted md:block">{how(p)}</span>
        <span className="text-right font-display text-lg font-bold tabular">{fmt.num(p.trade_score)}</span>
      </Link>
    </li>
  );
}

function how(p: SeasonRow): string {
  if (!p.move_type || !p.move_date) return "";
  return `${MOVE_VERB[p.move_type]} ${fmt.date(p.move_date)}`;
}

export default async function Moves() {
  let data;
  try {
    data = await api.moves();
  } catch {
    return <ApiDown />;
  }
  return (
    <div className="mx-auto max-w-7xl px-6 pb-24">
      <section className="pt-16 pb-12">
        <h1 className="font-display text-6xl font-extrabold uppercase leading-[0.88] tracking-tight md:text-8xl">Who moved</h1>
        <p className="mt-6 max-w-xl text-base text-muted">
          {data.players.length} players from {data.season} are on a new team in {nextSeason(data.season)}, most valuable first. Values are
          from {data.season}{data.as_of && <>; rosters as of {fmt.date(data.as_of)}</>}.
        </p>
      </section>
      <div className="overflow-hidden rounded-3xl border border-line bg-surface/60">
        <div className="hidden grid-cols-[minmax(0,1.1fr)_minmax(0,1.4fr)_9rem_4rem] gap-4 border-b border-line px-6 py-3 text-xs text-dim md:grid">
          <span>Player</span>
          <span>Move</span>
          <span>How</span>
          <span className="text-right">Value</span>
        </div>
        <ul className="[&>li:last-child>a]:border-0">
          {data.players.map((p) => (
            <MoveRow key={p.player_id} p={p} />
          ))}
        </ul>
      </div>
    </div>
  );
}
