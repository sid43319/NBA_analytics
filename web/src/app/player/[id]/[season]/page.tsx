import Link from "next/link";
import { notFound } from "next/navigation";
import { api, fmt, type Awards, type ComparablesResponse, type PlayerDetail } from "@/lib/api";
import { getPlayerPhoto } from "@/lib/wiki";
import { team, tierStyle } from "@/lib/teams";
import PlayerHero from "@/components/PlayerHero";
import StatStrip from "@/components/StatStrip";
import TrendChart from "@/components/TrendChart";
import Comparables from "@/components/Comparables";
import AISummary from "@/components/AISummary";
import TrophyCase from "@/components/TrophyCase";
import { shortAward } from "@/lib/awards";
import ApiDown from "@/components/ApiDown";
import ValueFactors from "@/components/ValueFactors";

export async function generateMetadata({ params }: PageProps<"/player/[id]/[season]">) {
  const { id, season } = await params;
  try {
    const p = await api.player(Number(id));
    return { title: `${p.name} ${decodeURIComponent(season)} · NBA Value Calculator` };
  } catch {
    return { title: "Player · NBA Value Calculator" };
  }
}

function SectionTitle({ kicker, title }: { kicker: string; title: string }) {
  return (
    <div className="mb-8">
      <p className="text-xs font-medium uppercase tracking-[0.25em] text-dim">{kicker}</p>
      <h2 className="mt-2 font-display text-4xl font-extrabold uppercase tracking-tight">{title}</h2>
    </div>
  );
}

export default async function PlayerSeasonPage({ params }: PageProps<"/player/[id]/[season]">) {
  const { id, season } = await params;
  const playerId = Number(id);
  if (!Number.isInteger(playerId)) notFound();

  let player: PlayerDetail;
  try {
    player = await api.player(playerId);
  } catch (e) {
    if ((e as { status?: number }).status === 404) notFound();
    return <ApiDown />;
  }

  const seasons = player.seasons;
  const row = seasons.find((s) => s.season === decodeURIComponent(season));
  if (!row) notFound();
  const t = team(row.team);
  const ts = tierStyle(row.tier);

  const [comps, photo, awards] = await Promise.all([
    api.comparables(playerId, row.season, 6).catch((): ComparablesResponse | null => null),
    getPlayerPhoto(player.name),
    api.awards(playerId).catch((): Awards | null => null),
  ]);
  const byseason = awards?.available ? awards.by_season : {};

  const net = row.net_rating;
  const netRounded = net == null ? null : Number(net.toFixed(1));

  return (
    <div className="pb-24">
      <PlayerHero
        row={row}
        seasons={seasons}
        photo={photo}
        seasonAwards={byseason[row.season] ?? []}
        awardSeasons={Object.keys(byseason).filter((s) =>
          byseason[s].some((a) => a === "NBA Champion" || a === "MVP" || a === "Finals MVP")
        )}
      />

      <div className="mx-auto max-w-7xl px-6">
        <section className="py-14">
          <StatStrip
            key={row.season}
            stats={[
              { label: "PPG", value: row.pts },
              { label: "RPG", value: row.reb },
              { label: "APG", value: row.ast },
              { label: "TS%", value: row.ts_pct == null ? null : row.ts_pct * 100 },
              {
                label: "Net rtg",
                value: net,
                signed: true,
                tone: netRounded == null || netRounded === 0 ? null : netRounded > 0 ? "good" : "bad",
              },
              { label: "USG%", value: row.usg_pct == null ? null : row.usg_pct * 100 },
            ]}
          />
        </section>

        <section className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
          <div className="relative overflow-hidden rounded-3xl border border-line bg-surface/70 p-8">
            <span className="absolute inset-x-0 top-0 h-1" style={{ background: ts.color }} aria-hidden />
            <p className="text-xs font-medium uppercase tracking-[0.25em] text-dim">What he&apos;d cost</p>
            <p className="mt-4 font-display text-3xl font-bold leading-tight">{row.pick_value ?? "—"}</p>
            <dl className="mt-8 space-y-5">
              {[
                { k: "Trade score", v: row.trade_score },
                { k: "Production (sets the stars)", v: row.production_score },
              ].map(({ k, v }) => (
                <div key={k}>
                  <div className="flex items-baseline justify-between text-sm">
                    <dt className="text-muted">{k}</dt>
                    <dd className="font-display text-2xl font-bold tabular">{fmt.num(v)}</dd>
                  </div>
                  <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/[0.06]">
                    <div className="h-full rounded-full" style={{ width: `${v ?? 0}%`, background: ts.color }} />
                  </div>
                </div>
              ))}
            </dl>
            {(row.epm_def != null || row.defense_bonus > 0 || row.playoff_gp > 0) && (
              <p className="mt-3 text-xs text-muted">
                Impact counted:
                {row.epm_off != null && row.epm_def != null && (
                  <>
                    {" "}EPM offense{" "}
                    <span className={`font-semibold tabular ${row.epm_off > 0.5 ? "text-good" : row.epm_off < -0.5 ? "text-bad" : ""}`}>
                      {fmt.signed(row.epm_off)}
                    </span>
                    , defense{" "}
                    <span className={`font-semibold tabular ${row.epm_def > 0.5 ? "text-good" : row.epm_def < -0.5 ? "text-bad" : ""}`}>
                      {fmt.signed(row.epm_def)}
                    </span>{" "}
                    per 100
                  </>
                )}
                {row.defense_bonus > 0 && (
                  <>
                    {row.epm_def != null ? " · " : " "}
                    <span className="font-semibold text-good">+{fmt.num(row.defense_bonus)}</span> for honors
                  </>
                )}
                {row.playoff_gp > 0 && (
                  <>
                    {" · "}
                    <span className={`font-semibold tabular ${row.playoff_bonus > 0 ? "text-good" : row.playoff_bonus < 0 ? "text-bad" : ""}`}>
                      {fmt.signed(row.playoff_bonus)}
                    </span>{" "}
                    for playoffs ({row.playoff_gp} games)
                  </>
                )}
              </p>
            )}
            <ValueFactors row={row} />
          </div>

          <div className="flex flex-col rounded-3xl border border-line bg-surface/70 p-8">
            <div className="mb-auto flex items-baseline justify-between pb-4">
              <p className="text-xs font-medium uppercase tracking-[0.25em] text-dim">Trade score by season</p>
              <p className="text-xs text-muted">{seasons.length} seasons</p>
            </div>
            <TrendChart seasons={seasons} current={row.season} accent={t.accent} metric="trade_score" />
            <div className="mt-auto" />
          </div>
        </section>

        <AISummary key={row.season} playerId={playerId} season={row.season} />

        {comps && comps.comparables.length > 0 && (
          <section className="pt-20">
            <SectionTitle kicker="Similarity search" title="Comparable trades" />
            <Comparables items={comps.comparables} />
          </section>
        )}

        {awards?.available && (
          <section className="pt-20">
            <SectionTitle kicker="Official NBA.com awards" title="Trophy case" />
            <TrophyCase awards={awards} onSeason={row.season} />
          </section>
        )}

        <section className="pt-20">
          <SectionTitle kicker="Career" title="Season by season" />
          <div className="overflow-x-auto rounded-3xl border border-line">
            <table className="w-full min-w-[1200px] whitespace-nowrap text-sm tabular">
              <thead>
                <tr className="border-b border-line text-left text-[11px] uppercase tracking-wider text-dim">
                  {["Season", "Team", "Age", "GP", "MIN", "PTS", "REB", "AST", "STL", "BLK", "FG%", "3P%", "TS%", "NET", "Rating", "Score", "Awards"].map((h) => (
                    <th key={h} className={`px-4 py-3 font-medium ${h === "Season" || h === "Team" || h === "Rating" || h === "Awards" ? "" : "text-right"}`}>
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {[...seasons].reverse().map((s) => {
                  const on = s.season === row.season;
                  return (
                    <tr
                      key={s.season}
                      className={`border-b border-line last:border-0 transition ${on ? "bg-white/[0.05]" : "hover:bg-white/[0.02]"}`}
                    >
                      <td className="px-4 py-3">
                        <Link href={`/player/${playerId}/${s.season}`} scroll={false} className={`font-medium underline-offset-4 hover:underline ${on ? "text-gold" : ""}`}>
                          {s.season}
                        </Link>
                      </td>
                      <td className="px-4 py-3 text-muted">{s.team}</td>
                      <td className="px-4 py-3 text-right">{fmt.int(s.age)}</td>
                      <td className="px-4 py-3 text-right">{fmt.int(s.gp)}</td>
                      <td className="px-4 py-3 text-right">{fmt.num(s.min)}</td>
                      <td className="px-4 py-3 text-right font-semibold">{fmt.num(s.pts)}</td>
                      <td className="px-4 py-3 text-right">{fmt.num(s.reb)}</td>
                      <td className="px-4 py-3 text-right">{fmt.num(s.ast)}</td>
                      <td className="px-4 py-3 text-right">{fmt.num(s.stl)}</td>
                      <td className="px-4 py-3 text-right">{fmt.num(s.blk)}</td>
                      <td className="px-4 py-3 text-right">{fmt.pct(s.fg_pct)}</td>
                      <td className="px-4 py-3 text-right">{fmt.pct(s.fg3_pct)}</td>
                      <td className="px-4 py-3 text-right">{fmt.pct(s.ts_pct)}</td>
                      <td className="px-4 py-3 text-right">{fmt.signed(s.net_rating)}</td>
                      <td className="px-4 py-3 text-gold">{"★".repeat(Math.floor(s.stars))}{s.stars % 1 ? "½" : ""}<span className="text-white/10">{"★".repeat(5 - Math.ceil(s.stars))}</span></td>
                      <td className="px-4 py-3 text-right font-semibold" style={{ color: tierStyle(s.tier).color }}>
                        {fmt.num(s.trade_score)}
                      </td>
                      <td className="min-w-[220px] whitespace-normal px-4 py-3 text-xs text-muted">
                        {(byseason[s.season] ?? []).map(shortAward).join(" · ") || <span className="text-dim">—</span>}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}
