import { notFound, redirect } from "next/navigation";
import { api, type Awards, type PlayerDetail, type SeasonRow } from "@/lib/api";
import { getPlayerPhoto } from "@/lib/wiki";
import { team } from "@/lib/teams";
import OverviewHero from "@/components/OverviewHero";
import StatStrip from "@/components/StatStrip";
import TrendChart from "@/components/TrendChart";
import CareerSummary from "@/components/CareerSummary";
import TrophyCase from "@/components/TrophyCase";
import SeasonDirectory from "@/components/SeasonDirectory";
import ApiDown from "@/components/ApiDown";

export async function generateMetadata({ params }: PageProps<"/player/[id]">) {
  const { id } = await params;
  try {
    const p = await api.player(Number(id));
    return { title: `${p.name} · NBA Value Calculator` };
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

// Games-weighted career average of a per-game stat.
function careerAvg(seasons: SeasonRow[], pick: (s: SeasonRow) => number | null): number | null {
  let total = 0;
  let games = 0;
  for (const s of seasons) {
    const v = pick(s);
    if (v == null || s.gp == null) continue;
    total += v * s.gp;
    games += s.gp;
  }
  return games ? total / games : null;
}

// Career profile: the story, career numbers and a directory of seasons. No trade value here.
export default async function PlayerOverviewPage({ params, searchParams }: PageProps<"/player/[id]">) {
  const { id } = await params;
  const sp = await searchParams;
  const playerId = Number(id);
  if (!Number.isInteger(playerId)) notFound();

  // old links: /player/123?season=2002-03
  if (typeof sp.season === "string") redirect(`/player/${playerId}/${sp.season}`);

  let player: PlayerDetail;
  try {
    player = await api.player(playerId);
  } catch (e) {
    if ((e as { status?: number }).status === 404) notFound();
    return <ApiDown />;
  }

  const seasons = player.seasons;
  const real = seasons.filter((s) => (s.gp ?? 0) >= 20);
  const pool = real.length ? real : seasons;
  const peak = pool.reduce((best, s) => ((s.production_score ?? 0) > (best.production_score ?? 0) ? s : best));
  const peakValue = seasons.reduce((best, s) => (s.trade_score > best.trade_score ? s : best));

  const [photo, awards] = await Promise.all([
    getPlayerPhoto(player.name),
    api.awards(playerId).catch((): Awards | null => null),
  ]);
  const byseason = awards?.available ? awards.by_season : {};
  const headline = awards?.available ? awards.career.filter((a) => a.headline) : [];

  const games = seasons.reduce((n, s) => n + (s.gp ?? 0), 0);
  const allStarSeasons = seasons.filter((s) => ["Superstar", "Star", "All-Star"].includes(s.tier)).length;

  return (
    <div className="pb-24">
      <OverviewHero name={player.name} seasons={seasons} peak={peak} peakValue={peakValue} photo={photo} headlineAwards={headline} />

      <div className="mx-auto max-w-7xl px-6">
        <section className="py-14">
          <StatStrip
            stats={[
              { label: "Games", value: games, decimals: 0 },
              { label: "PPG", value: careerAvg(seasons, (s) => s.pts) },
              { label: "RPG", value: careerAvg(seasons, (s) => s.reb) },
              { label: "APG", value: careerAvg(seasons, (s) => s.ast) },
              { label: "Avg production", value: careerAvg(seasons, (s) => s.production_score) },
              { label: "Star seasons", value: allStarSeasons, decimals: 0 },
            ]}
          />
        </section>

        <section className="grid items-start gap-6 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]">
          <CareerSummary playerId={playerId} />

          <div className="flex flex-col rounded-3xl border border-line bg-surface/70 p-8">
            <div className="mb-auto flex items-baseline justify-between pb-4">
              <p className="text-xs font-medium uppercase tracking-[0.25em] text-dim">Production by season</p>
              <p className="text-xs text-muted">click a season to open it</p>
            </div>
            <TrendChart seasons={seasons} current={peak.season} accent={team(peak.team).accent} metric="production_score" />
            <div className="mt-auto" />
          </div>
        </section>

        <section className="pt-20">
          <SectionTitle kicker={`${seasons.length} seasons`} title="Pick a season" />
          <SeasonDirectory seasons={seasons} awardsBySeason={byseason} peakSeason={peak.season} />
        </section>

        {awards?.available && awards.career.length > 0 && (
          <section className="pt-20">
            <SectionTitle kicker="Official NBA.com awards" title="Trophy case" />
            <TrophyCase awards={awards} />
          </section>
        )}
      </div>
    </div>
  );
}
