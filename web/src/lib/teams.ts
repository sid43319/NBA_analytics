// Team names and colors. Only colors and text are used (no logos).
// `base` is a deep shade that white text reads well on; `accent` is the
// team's signature highlight color.

export type Team = { city: string; name: string; base: string; accent: string };

export const TEAMS: Record<string, Team> = {
  ATL: { city: "Atlanta", name: "Hawks", base: "#7A0F1C", accent: "#E03A3E" },
  BKN: { city: "Brooklyn", name: "Nets", base: "#151515", accent: "#C9CDD3" },
  BOS: { city: "Boston", name: "Celtics", base: "#0B4A2B", accent: "#2FB36A" },
  CHA: { city: "Charlotte", name: "Hornets", base: "#1D1160", accent: "#00A3B4" },
  CHH: { city: "Charlotte", name: "Hornets", base: "#1D2E5C", accent: "#00A3B4" },
  CHI: { city: "Chicago", name: "Bulls", base: "#7A0A1E", accent: "#CE1141" },
  CLE: { city: "Cleveland", name: "Cavaliers", base: "#5A0F2A", accent: "#FDBB30" },
  DAL: { city: "Dallas", name: "Mavericks", base: "#00386B", accent: "#4CA0E0" },
  DEN: { city: "Denver", name: "Nuggets", base: "#0E2240", accent: "#FEC524" },
  DET: { city: "Detroit", name: "Pistons", base: "#123B7A", accent: "#E4204B" },
  GSW: { city: "Golden State", name: "Warriors", base: "#11408A", accent: "#FFC72C" },
  HOU: { city: "Houston", name: "Rockets", base: "#7A0A1E", accent: "#F0394F" },
  IND: { city: "Indiana", name: "Pacers", base: "#002D62", accent: "#FDBB30" },
  LAC: { city: "LA", name: "Clippers", base: "#0F3B82", accent: "#E4304B" },
  LAL: { city: "Los Angeles", name: "Lakers", base: "#3B1C6B", accent: "#FDB927" },
  MEM: { city: "Memphis", name: "Grizzlies", base: "#1E2C4A", accent: "#7D9BC1" },
  MIA: { city: "Miami", name: "Heat", base: "#5E0B17", accent: "#F9A01B" },
  MIL: { city: "Milwaukee", name: "Bucks", base: "#0B3D1C", accent: "#EEE1C6" },
  MIN: { city: "Minnesota", name: "Timberwolves", base: "#0C2340", accent: "#78BE20" },
  NJN: { city: "New Jersey", name: "Nets", base: "#002A60", accent: "#D0103A" },
  NOH: { city: "New Orleans", name: "Hornets", base: "#0C3D4F", accent: "#3FB8C7" },
  NOK: { city: "New Orleans/OKC", name: "Hornets", base: "#0C3D4F", accent: "#3FB8C7" },
  NOP: { city: "New Orleans", name: "Pelicans", base: "#0C2340", accent: "#C8A86B" },
  NYK: { city: "New York", name: "Knicks", base: "#0A3A7A", accent: "#F58426" },
  OKC: { city: "Oklahoma City", name: "Thunder", base: "#00467F", accent: "#F05133" },
  ORL: { city: "Orlando", name: "Magic", base: "#0050A0", accent: "#9EA2A8" },
  PHI: { city: "Philadelphia", name: "76ers", base: "#0B3C8C", accent: "#ED174C" },
  PHX: { city: "Phoenix", name: "Suns", base: "#2E1A5E", accent: "#E56020" },
  POR: { city: "Portland", name: "Trail Blazers", base: "#5E0A10", accent: "#E03A3E" },
  SAC: { city: "Sacramento", name: "Kings", base: "#3D2470", accent: "#A6AEB5" },
  SAS: { city: "San Antonio", name: "Spurs", base: "#1A1D21", accent: "#C4CED4" },
  SEA: { city: "Seattle", name: "SuperSonics", base: "#00513A", accent: "#FFC200" },
  TOR: { city: "Toronto", name: "Raptors", base: "#6E0A1A", accent: "#CE1141" },
  UTA: { city: "Utah", name: "Jazz", base: "#1B2A57", accent: "#F9A01B" },
  VAN: { city: "Vancouver", name: "Grizzlies", base: "#00474F", accent: "#E4A73B" },
  WAS: { city: "Washington", name: "Wizards", base: "#002B5C", accent: "#E31837" },
};

const FALLBACK: Team = { city: "", name: "", base: "#1A2233", accent: "#7C8BA6" };

export function team(abbr: string | null | undefined): Team {
  return (abbr && TEAMS[abbr]) || FALLBACK;
}

// ── Tier styling (keyed on the model's own tier labels) ──────────────────────

export const TIER_STYLE: Record<string, { color: string; glow: boolean }> = {
  Superstar: { color: "#F5B83D", glow: true },
  "Star": { color: "#FF9F43", glow: true },
  "All-Star": { color: "#B39DFF", glow: true },
  "Borderline All-Star": { color: "#E58BD6", glow: false },
  "Quality Starter": { color: "#5FA8FF", glow: false },
  "Solid Role Player": { color: "#3CCFB4", glow: false },
  "Role Player": { color: "#9AA6B8", glow: false },
  "Minimum Contract": { color: "#6B7689", glow: false },
};

export function tierStyle(tier: string | null | undefined) {
  return (tier && TIER_STYLE[tier]) || { color: "#9AA6B8", glow: false };
}
