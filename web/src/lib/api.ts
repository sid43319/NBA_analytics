// Typed client for the FastAPI layer in ../api/main.py.
// Field names mirror FIELD_MAP there; null always means "not in the data".

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

export type SeasonRow = {
  player_id: number;
  name: string;
  team: string;
  season: string;
  age: number | null;
  gp: number | null;
  min: number | null;
  pts: number | null;
  reb: number | null;
  ast: number | null;
  stl: number | null;
  blk: number | null;
  tov: number | null;
  fg_pct: number | null;
  fg3_pct: number | null;
  ft_pct: number | null;
  ts_pct: number | null;
  usg_pct: number | null;
  net_rating: number | null;
  off_rating: number | null;
  def_rating: number | null;
  pie: number | null;
  plus_minus: number | null;
  team_wins: number | null;
  trade_score: number;
  production_score: number | null;
  defense_bonus: number;
  playoff_bonus: number;
  playoff_gp: number;
  prestige_factor: number;
  epm_off: number | null;
  epm_def: number | null;
  epm: number | null;
  contract_factor: number;
  salary: number | null;
  salary_share: number | null;
  fair_salary_share: number | null;
  contract_years: number | null;
  snapshot_z: number | null;
  age_factor: number | null;
  durability_factor: number | null;
  availability: number | null;
  progression_factor: number | null;
  pedigree_factor: number | null;
  draft_pick: number | null;
  progression_bonus: number | null;
  tier: string;
  stars: number;
  pick_value: string | null;
  model_profile: string | null;
  season_count?: number;
  // Only on latest-season rows: where he plays now. null = not on an NBA roster.
  current_team?: string | null;
  moved?: boolean;
  move_type?: "trade" | "signing" | "waivers" | null;
  move_date?: string | null;
};

export type PlayerDetail = {
  player_id: number;
  name: string;
  seasons: SeasonRow[];
};

export type Comparable = {
  trade_id: number;
  season: string;
  main_player: string;
  player_age: number | null;
  from_team: string;
  to_team: string;
  pts: number | null;
  reb: number | null;
  ast: number | null;
  net_rating: number | null;
  ts_pct: number | null;
  first_round_picks: number | null;
  second_round_picks: number | null;
  notable_players_paid: string | null;
  contract_situation: string | null;
  acquiring_situation: string | null;
  context: string | null;
  similarity_score: number;
};

export type ComparablesResponse = {
  player: SeasonRow;
  comparables: Comparable[];
  prompt: string;
};

export type CareerAward = { label: string; count: number; seasons: string[]; headline: boolean };

export type Awards = {
  available: boolean;
  by_season: Record<string, string[]>;
  career: CareerAward[];
  minor: { label: string; count: number }[];
};

export type Summary = { career: string; season: string; trade_value: string; model: string };
export type CareerSummaryText = { overview: string; peak: string; model: string };

export type Meta = {
  seasons: string[];
  latest_season: string;
  tiers: string[];
  player_count: number;
  rosters_as_of: string | null;
};

async function get<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, { cache: "no-store", ...init });
  if (!res.ok) {
    const err = new Error(`API ${res.status} for ${path}`) as Error & { status?: number };
    err.status = res.status;
    throw err;
  }
  return res.json() as Promise<T>;
}

export const api = {
  meta: () => get<Meta>("/api/meta"),
  seasonLeaders: () => get<(SeasonRow & { player_count: number })[]>("/api/season-leaders"),
  leaderboard: (season?: string, tier?: string, limit = 50) => {
    const p = new URLSearchParams({ limit: String(limit) });
    if (season) p.set("season", season);
    if (tier) p.set("tier", tier);
    return get<{ season: string; players: SeasonRow[] }>(`/api/leaderboard?${p}`);
  },
  moves: () => get<{ season: string; as_of: string | null; players: SeasonRow[] }>("/api/moves"),
  search: (q: string, limit = 8, signal?: AbortSignal) =>
    get<SeasonRow[]>(`/api/players?q=${encodeURIComponent(q)}&limit=${limit}`, { signal }),
  player: (id: number) => get<PlayerDetail>(`/api/players/${id}`),
  awards: (id: number) => get<Awards>(`/api/players/${id}/awards`),
  comparables: (id: number, season: string, n = 5) =>
    get<ComparablesResponse>(`/api/players/${id}/comparables?season=${encodeURIComponent(season)}&n=${n}`),
};

// ── Formatting ───────────────────────────────────────────────────────────────

export const fmt = {
  num: (v: number | null | undefined, d = 1) => (v == null ? "—" : v.toFixed(d)),
  pct: (v: number | null | undefined, d = 1) => (v == null ? "—" : (v * 100).toFixed(d)),
  signed: (v: number | null | undefined, d = 1) => {
    if (v == null) return "—";
    const r = Number(v.toFixed(d));
    if (r === 0) return (0).toFixed(d);
    return `${r > 0 ? "+" : ""}${r.toFixed(d)}`;
  },
  int: (v: number | null | undefined) => (v == null ? "—" : Math.round(v).toString()),
  // "2026-07-06" -> "Jul 6, 2026" (UTC, so the day never shifts)
  date: (v: string) =>
    new Date(`${v}T00:00:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }),
};

/** The team to show for a player today: his current one, or last season's if he has none. */
export const teamNow = (p: SeasonRow) => p.current_team ?? p.team;

export const MOVE_VERB = { trade: "Traded", signing: "Signed", waivers: "Claimed" } as const;

/** "2025-26" -> "2026-27" */
export function nextSeason(season: string): string {
  const y = Number(season.slice(0, 4)) + 1;
  return `${y}-${String((y + 1) % 100).padStart(2, "0")}`;
}

export function splitName(name: string): { first: string; last: string } {
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return { first: "", last: parts[0] };
  // keep suffixes like "Jr." / "III" with the last name
  const suffix = /^(jr\.?|sr\.?|ii|iii|iv|v)$/i;
  let lastStart = parts.length - 1;
  if (suffix.test(parts[lastStart]) && lastStart > 1) lastStart -= 1;
  return { first: parts.slice(0, lastStart).join(" "), last: parts.slice(lastStart).join(" ") };
}
