import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { api, fmt, splitName } from "@/lib/api";
import { team, tierStyle } from "@/lib/teams";
import { HEROES } from "@/lib/heroes";
import CoverHero from "@/components/CoverHero";
import Stars from "@/components/Stars";
import Face from "@/components/Face";
import ApiDown from "@/components/ApiDown";

export default async function Home() {
  let leaders;
  try {
    leaders = await api.seasonLeaders();
  } catch {
    return <ApiDown />;
  }
  const latest = leaders[0]?.season ?? "";

  // each cover player links to his best season by production (trade score peaks young by design)
  const covers = await Promise.all(HEROES.map((h) => api.player(h.playerId).catch(() => null)));
  const bestSeasons: Record<number, string> = {};
  for (const p of covers) {
    if (!p?.seasons.length) continue;
    bestSeasons[p.player_id] = p.seasons.reduce((a, b) => ((b.production_score ?? 0) > (a.production_score ?? 0) ? b : a)).season;
  }

  return (
    <div className="pb-24">
      <CoverHero latestSeason={latest} bestSeasons={bestSeasons} />

      <section className="mx-auto max-w-7xl px-6 pt-20">
        <div className="mb-10 flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-[0.25em] text-dim">{leaders.length} seasons</p>
            <h2 className="mt-2 font-display text-5xl font-extrabold uppercase tracking-tight">Season by season</h2>
            <p className="mt-3 max-w-xl text-muted">
              The most valuable trade asset of every season. Pick a year to see its full ranked board.
            </p>
          </div>
        </div>

        <ol className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {leaders.map((p) => {
            const t = team(p.team);
            const ts = tierStyle(p.tier);
            const { first, last } = splitName(p.name);
            return (
              <li key={p.season}>
                <Link
                  href={`/board?season=${p.season}`}
                  className="group relative block overflow-hidden rounded-2xl border border-line bg-surface/70 p-5 transition hover:-translate-y-0.5 hover:border-line-strong"
                >
                  <span className="absolute inset-y-0 left-0 w-1" style={{ background: t.accent }} aria-hidden />
                  <div className="flex items-baseline justify-between">
                    <span className="font-display text-3xl font-extrabold tabular">{p.season}</span>
                    <ArrowUpRight
                      className="h-4 w-4 text-dim transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-ink"
                      aria-hidden
                    />
                  </div>
                  <div className="mt-4 flex items-center gap-3.5">
                    <Face playerId={p.player_id} name={p.name} teamAbbr={p.team} size={60} />
                    <div className="min-w-0">
                      <p className="truncate text-xs text-muted">{t.city} {t.name}</p>
                      <p className="truncate text-sm text-muted">{first}</p>
                      <p className="truncate font-display text-2xl font-bold uppercase leading-none">{last}</p>
                    </div>
                  </div>
                  <div className="mt-4 flex items-center justify-between">
                    <Stars count={p.stars} size="sm" foil={p.tier === "Superstar"} />
                    <span className="text-xs tabular" style={{ color: ts.color }}>
                      {fmt.num(p.trade_score)}
                    </span>
                  </div>
                  <p className="mt-3 text-[11px] text-dim">{p.player_count} players ranked</p>
                </Link>
              </li>
            );
          })}
        </ol>
      </section>

      <section className="mx-auto max-w-7xl px-6 pt-24">
        <h2 className="font-display text-5xl font-extrabold uppercase tracking-tight">How a value is built</h2>
        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {[
            ["01", "Production sets the stars", "Scoring, creation, efficiency and impact, measured against everyone in the same season, with on-court impact (EPM), DPOY and All-Defensive honors, and how he played in the playoffs. That alone decides the tier and star rating."],
            ["02", "Price adds the context", "Trade value blends three seasons, then adjusts for age, games played, a rising or falling scoring trend, draft pedigree, All-NBA prestige and contract value."],
            ["03", "Checked against real deals", "The price ladder is calibrated on actual trades, and each player is matched to the most similar players who were really dealt."],
          ].map(([n, title, body]) => (
            <div key={n} className="rounded-3xl border border-line bg-surface/70 p-7">
              <span className="font-display text-5xl font-extrabold text-[#F07A1A]/80">{n}</span>
              <h3 className="mt-4 font-display text-2xl font-bold uppercase">{title}</h3>
              <p className="mt-2 text-muted">{body}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
