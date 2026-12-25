import Link from "next/link";
import { api, fmt, nextSeason } from "@/lib/api";
import { tierStyle } from "@/lib/teams";
import { RankList, Spotlight } from "@/components/Leaderboard";
import ApiDown from "@/components/ApiDown";
import { getPlayerPhoto } from "@/lib/wiki";

export default async function Board({ searchParams }: PageProps<"/board">) {
  const sp = await searchParams;
  const tier = typeof sp.tier === "string" ? sp.tier : undefined;

  let meta, board;
  try {
    meta = await api.meta();
    const season = typeof sp.season === "string" && meta.seasons.includes(sp.season) ? sp.season : meta.latest_season;
    board = await api.leaderboard(season, tier, 50);
  } catch {
    return <ApiDown />;
  }

  const season = board.season;
  const showsRosters = season === meta.latest_season && meta.rosters_as_of;
  const players = board.players;
  const top = tier ? [] : players.slice(0, 3);
  const rest = tier ? players : players.slice(3);
  const recent = [...meta.seasons].reverse();
  const topPhotos = await Promise.all(top.map((p) => getPlayerPhoto(p.name)));

  const href = (s: string, t?: string) => {
    const p = new URLSearchParams({ season: s });
    if (t) p.set("tier", t);
    return `/board?${p}`;
  };

  return (
    <div className="mx-auto max-w-7xl px-6 pb-24">
      <section className="pt-16 pb-12">
        <p className="text-xs font-medium uppercase tracking-[0.25em] text-gold">{season} regular season</p>
        <h1 className="mt-4 font-display text-6xl font-extrabold uppercase leading-[0.88] tracking-tight md:text-8xl">
          Trade value
          <br />
          <span className="text-white/35">board</span>
        </h1>
        <p className="mt-6 max-w-xl text-base text-muted">
          Ranked by trade value. Stars show how well each player played; the score adds age, health, trend, draft pedigree, prestige and contract.
        </p>
        {showsRosters && (
          <p className="mt-4 max-w-xl text-sm text-muted">
            Teams are {nextSeason(season)} rosters as of {fmt.date(meta.rosters_as_of!)}. Stats and values are from {season}.{" "}
            <Link href="/moves" className="text-gold underline-offset-4 hover:underline">
              See who moved
            </Link>
          </p>
        )}
      </section>

      <nav aria-label="Season" className="-mx-6 mb-6 overflow-x-auto px-6 [scrollbar-width:none]">
        <div className="flex gap-2">
          {recent.map((s) => (
            <Link
              key={s}
              href={href(s, tier)}
              className={`shrink-0 rounded-full px-4 py-2 text-sm tabular transition ${
                s === season ? "bg-gold font-semibold text-bg" : "border border-line text-muted hover:border-line-strong hover:text-ink"
              }`}
            >
              {s}
            </Link>
          ))}
        </div>
      </nav>

      <nav aria-label="Tier" className="mb-12 flex flex-wrap gap-2">
        <Link
          href={href(season)}
          className={`rounded-full px-4 py-1.5 text-xs transition ${!tier ? "bg-white/10 text-ink" : "text-muted hover:text-ink"}`}
        >
          All tiers
        </Link>
        {meta.tiers.map((t) => {
          const c = tierStyle(t).color;
          const on = t === tier;
          return (
            <Link
              key={t}
              href={href(season, t)}
              className="flex items-center gap-2 rounded-full px-4 py-1.5 text-xs transition hover:bg-white/5"
              style={on ? { background: `${c}22`, color: c } : { color: "var(--muted)" }}
            >
              <span className="h-1.5 w-1.5 rounded-full" style={{ background: c }} aria-hidden />
              {t}
            </Link>
          );
        })}
      </nav>

      {players.length === 0 ? (
        <p className="rounded-3xl border border-line p-10 text-center text-muted">
          No {tier} players with 20+ games in {season}.
        </p>
      ) : (
        <>
          {top.length > 0 && (
            <section className="mb-12">
              <Spotlight players={top} photos={topPhotos} />
            </section>
          )}
          <RankList players={rest} startRank={top.length + 1} />
        </>
      )}
    </div>
  );
}
