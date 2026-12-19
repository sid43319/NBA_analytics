from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "player_stats_clean.csv"


# ── Loading ───────────────────────────────────────────────────────────────────

def load_data(path: Path = DATA_PATH) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"No data at {path.resolve()} — run scripts/clean_data.py first."
        )
    return pd.read_csv(path)


# ── Transformations ───────────────────────────────────────────────────────────

def add_efficiency_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Add computed columns. Always returns a new dataframe."""
    df = df.copy()

    if {"PTS", "MIN"}.issubset(df.columns):
        df["PTS_PER_MIN"] = df["PTS"] / df["MIN"]

    if {"PLUS_MINUS", "GP"}.issubset(df.columns):
        plus_minus = pd.to_numeric(df["PLUS_MINUS"], errors="coerce")
        games = pd.to_numeric(df["GP"], errors="coerce").replace(0, pd.NA)

        # Historical CSVs often store season-total plus/minus, while nba_api's
        # PerGame output stores it per game. Normalize both shapes here.
        if plus_minus.abs().quantile(0.95) > 30:
            df["PLUS_MINUS_PER_GAME"] = plus_minus / games
        else:
            df["PLUS_MINUS_PER_GAME"] = plus_minus

    # only compute TS_PCT if not already fetched from advanced stats endpoint
    # the advanced endpoint version is more accurate — don't overwrite it
    if "TS_PCT" not in df.columns:
        if {"PTS", "FGA", "FTA"}.issubset(df.columns):
            df["TS_PCT"] = df["PTS"] / (2 * (df["FGA"] + 0.44 * df["FTA"]))

    return df


# ── Analysis ──────────────────────────────────────────────────────────────────

def top_players(
    df: pd.DataFrame,
    stat: str = "PTS",
    min_games: int = 20,
    n: int = 10
) -> pd.DataFrame:
    if stat not in df.columns:
        raise ValueError(f"'{stat}' not found. Available: {df.columns.tolist()}")

    display_cols = [c for c in ["PLAYER_NAME", "TEAM_ABBREVIATION", "SEASON", stat, "GP"]
                    if c in df.columns]

    return (
        df[df["GP"] >= min_games]
        .sort_values(stat, ascending=False)
        .head(n)
        [display_cols]
        .reset_index(drop=True)
    )


def team_summary(df: pd.DataFrame) -> pd.DataFrame:
    stat_cols = ["PTS", "AST", "REB", "TS_PCT", "NET_RATING", "PIE"]
    agg_dict = {col: "mean" for col in stat_cols if col in df.columns}

    if not agg_dict:
        raise ValueError("No stat columns found")

    return (
        df.groupby("TEAM_ABBREVIATION")
        .agg(agg_dict)
        .round(2)
        .sort_values("PTS", ascending=False)
    )


def player_stats(df: pd.DataFrame, player_name: str) -> pd.DataFrame:
    result = df[df["PLAYER_NAME"] == player_name]
    if result.empty:
        raise ValueError(f"'{player_name}' not found in dataset")
    return result


# ── AI Prompts ────────────────────────────────────────────────────────────────

def format_player_prompt(player_df: pd.DataFrame, player_name: str) -> str:
    rows = player_df.to_dict(orient="records")
    if not rows:
        raise ValueError(f"No data for {player_name}")

    lines = []
    for row in rows:
        stats = {k: v for k, v in row.items()
                 if k not in ["PLAYER_NAME", "TEAM_ABBREVIATION"]
                 and v is not None}
        stat_str = ", ".join(f"{k}: {v}" for k, v in stats.items())
        team = row.get("TEAM_ABBREVIATION", "Unknown")
        lines.append(f"  Team: {team} | {stat_str}")

    stats_block = "\n".join(lines)

    return f"""You are a basketball analyst. Here are the stats for {player_name}:

{stats_block}

Write a 3-4 sentence analyst summary of this player based on these numbers.
Focus on what the stats reveal about their game and value.
Be specific — reference the actual numbers.
Keep it concise and analytical, not hype."""


# ── Trade Value Model (v2.2) ──────────────────────────────────────────────────
#
# Two separate numbers per player-season:
#
#   production_score (0-100) → tier + stars
#       How well did they PLAY this season, compared with everyone else that
#       season? Box score + efficiency + impact, plus a defense bonus from
#       DPOY / All-Defensive voting (box scores barely see defense).
#       No age, no contract.
#
#   trade_score (0-100) → pick_value
#       What would a team PAY for them? Starts from production (the biggest
#       piece), then multiplies in:
#         - a 3-season production snapshot (one off year doesn't erase a star)
#         - age (young = more years of prime; proven young stars most of all)
#         - availability over the last 3 seasons (injury risk)
#         - progression (a +10 PPG jump is a real signal)
#         - draft pedigree (top picks carry value before they produce; it
#           fades as seasons of evidence come in, good or bad)
#         - contract: is he paid less or more than his production is worth,
#           and for how many more years (a cheap star is worth more in a trade)

# Production weights. Scoring/creation weighted up and team-context stats
# (NET_RATING, plus-minus) weighted down: those also measure teammates, which
# is why a +9.8 role player on a great team used to outrank a 29 PPG star.
STAT_WEIGHTS = {
    # counting
    "PTS":        0.24,
    "REB":        0.06,
    "AST":        0.10,
    "STL":        0.04,
    "BLK":        0.04,

    # efficiency / role
    "TS_PCT":     0.10,
    "USG_PCT":    0.10,  # creation burden: high usage = the offense runs through them
    "PIE":        0.14,
    "AST_PCT":    0.04,

    # team impact
    "NET_RATING": 0.06,
    "PLUS_MINUS_PER_GAME": 0.04,
    "DEF_RATING": 0.04,  # already inverted — higher = better defender

    # on-court impact the box score can't see, from EPM (2001-02 on; earlier
    # seasons have none and count as average here). Both halves at the same
    # weight: using only defense penalized offense-first stars like Brunson
    # without crediting the offense EPM also measures.
    "EPM_OFF":    0.08,
    "EPM_DEF":    0.08,
}

# Intentional fallback for the checked-in traditional-stats CSV. Without this,
# the advanced model silently re-normalizes a partial set of weights and acts
# like missing NET_RATING/PIE/USG_PCT data never mattered.
BASE_STAT_WEIGHTS = {
    "PTS":                   0.18,
    "REB":                   0.12,
    "AST":                   0.14,
    "STL":                   0.08,
    "BLK":                   0.07,
    "TS_PCT":                0.18,
    "PLUS_MINUS_PER_GAME":   0.23,
}

# Who sets the bar each season: real rotation players only, so garbage-time
# players don't drag the average down.
QUALIFIED_MIN_GP = 20
QUALIFIED_MIN_MIN = 12.0
# Fewer games than this and the production score is shrunk toward average
# (10 great games is not proof of a great season).
FULL_SAMPLE_GP = 25

# production_score = 55 + 12 × (standard deviations above the qualified
# average). Fixed cutoffs, no cap on how many players fit a tier: a season
# with 11 elite players gets 11 Superstars, a thin one gets 3.
# Average per season since 1996: ~7 Superstars, ~6 Stars, ~10 All-Stars, ~19 Borderline.
TIER_THRESHOLDS = [
    (85, "Superstar"),
    (80, "Star"),
    (76, "All-Star"),
    (70, "Borderline All-Star"),
    (61, "Quality Starter"),
    (52, "Solid Role Player"),
    (43, "Role Player"),
    (0,  "Minimum Contract"),
]

TIER_STARS = {
    "Superstar": 5.0,
    "Star": 4.5,
    "All-Star": 4.0,
    "Borderline All-Star": 3.5,
    "Quality Starter": 3.0,
    "Solid Role Player": 2.5,
    "Role Player": 2.0,
    "Minimum Contract": 1.0,
}

# Regular-season length when it wasn't 82 (lockouts, COVID).
SEASON_GAMES = {1998: 50, 2011: 66, 2019: 72, 2020: 72}

# How much each of the last three seasons counts (this season first).
SNAPSHOT_WEIGHTS = (0.60, 0.25, 0.15)
AVAILABILITY_WEIGHTS = (0.60, 0.25, 0.15)

# Age curve for trade value. 27 is neutral.
AGE_CURVE = {
    19: 1.40, 20: 1.35, 21: 1.28, 22: 1.20, 23: 1.13, 24: 1.08, 25: 1.05,
    26: 1.02, 27: 1.00, 28: 0.97, 29: 0.93, 30: 0.88, 31: 0.83, 32: 0.77,
    33: 0.70, 34: 0.63, 35: 0.56,
}

# Draft pedigree: (last pick in band, multiplier). Second round / undrafted = 1.0.
DRAFT_PEDIGREE = [(4, 2.5), (14, 1.6), (22, 1.3), (30, 1.1)]
# Pedigree is a guess made before there's evidence, so it fades two ways:
#   - with time: full in year 1, gone after PEDIGREE_FADE_YEARS (a smooth
#     line, no cliff: Edwards lost 23% of his value overnight in year 6)
#   - with proof: the further his production is from average, good or bad,
#     the less the draft slot still matters (at |z| = PEDIGREE_PROVEN_Z, none)
PEDIGREE_FADE_YEARS = 6
PEDIGREE_PROVEN_Z = 3.0

# Young-star premium: +10% value per year under 27, scaled by how proven a
# star he is (none at snapshot z YOUNG_STAR_FROM, full at YOUNG_STAR_FULL ≈
# All-Star level). Proven production replaces pedigree as the reason he's valuable.
YOUNG_STAR_RATE = 0.10
YOUNG_STAR_FROM = 1.0
YOUNG_STAR_FULL = 2.0

# Defense bonus in production points. Box scores (steals, blocks, team
# defensive rating) miss most of defense, so DPOY / All-Defensive voting stands
# in for it. A season whose awards aren't out yet carries half of last season's.
DEFENSE_PATH = PROJECT_ROOT / "data" / "processed" / "honors.csv"
DEFENSE_BONUS = {"DPOY": 6.0, "ALL_DEF_1": 4.0, "ALL_DEF_2": 2.0}
DEFENSE_CARRY = 0.5
# From 2001-02 on, EPM measures the same defense the voters saw, so the award
# bonus is cut to this share where a season has EPM (no double counting).
DEFENSE_BONUS_WITH_EPM = 0.5

# Contracts. Salaries are compared as a share of an average team payroll that
# season (sum of all salaries / 30), so 1998 and 2026 deals are comparable.
SALARY_PATH = PROJECT_ROOT / "data" / "processed" / "salaries.csv"
EPM_PATH = PROJECT_ROOT / "data" / "processed" / "epm.csv"
PLAYOFF_PATH = PROJECT_ROOT / "data" / "processed" / "playoff_stats.csv"

# Playoffs (1999-00 on). Two parts, both in production points:
# - performance: did his box score rise or fall vs his own regular season,
#   measured on the regular season's scale and centered so the typical
#   playoff drop-off counts as 0; 1 SD = PLAYOFF_PERF_POINTS, full weight at
#   PLAYOFF_FULL_GP games, rotation players (20+ min) only
# - run: PLAYOFF_RUN_POINTS per round past the first (about 6 games a round),
#   for core players (30+ min) only, up to 3 rounds
PLAYOFF_BOX_WEIGHTS = {"PTS": .45, "AST": .18, "REB": .12, "STL": .05, "BLK": .05, "TS_PCT": .15}
PLAYOFF_PERF_POINTS = 2.0
PLAYOFF_PERF_CLIP = 2.5
PLAYOFF_FULL_GP = 12
PLAYOFF_ROTATION_MIN = 20
PLAYOFF_RUN_POINTS = 1.0
PLAYOFF_CORE_MIN = 30

# Prestige (trade value): the market pays for a name. Points per season from
# All-NBA (1st 3, 2nd 2, 3rd 1) plus 4 x MVP vote share, over this season and
# the two before (weights 1 / .6 / .3); factor = 1 + PRESTIGE_PER_POINT x pts.
PRESTIGE_POINTS = {"ALL_NBA_1": 3.0, "ALL_NBA_2": 2.0, "ALL_NBA_3": 1.0}
PRESTIGE_MVP_POINTS = 4.0
PRESTIGE_RECENCY = (1.0, 0.6, 0.3)
PRESTIGE_PER_POINT = 0.02
PRESTIGE_MAX = 1.12
CONTRACTS_PATH = PROJECT_ROOT / "data" / "processed" / "contracts.csv"
# Fair salary share by 3-season production z: the median veteran (4+ years in
# the league) at each level, 1996-97 to 2025-26. Above z = 2 the real medians
# flatten only because max contracts cap what stars can earn, so the line keeps
# its slope there (Jokić on a max deal is underpaid, not fairly paid).
FAIR_SALARY = [(-1.5, 0.015), (-1.0, 0.029), (-0.5, 0.055), (0.0, 0.092),
               (0.5, 0.137), (1.0, 0.182), (1.5, 0.218), (2.0, 0.250)]
FAIR_SALARY_SLOPE_ABOVE = 0.07   # per z, beyond the last point
# How much each remaining contract year counts (later years are less certain).
CONTRACT_YEAR_WEIGHTS = (1.0, 0.8, 0.6, 0.45, 0.35)
OPTION_YEAR_WEIGHT = 0.5          # a player or team option year counts half
PAYROLL_GROWTH = 0.07             # assumed yearly payroll growth for future seasons
CONTRACT_STRENGTH = 0.5           # log value per (payroll share × weighted year)
CONTRACT_LIMITS = (0.75, 1.25)    # contract can move value by ±25% at most

# Trade value → 0-100. log(value) passes through a logistic curve so a few
# outliers can't squash everyone else (the old min-max problem), and scores
# mean the same thing every season.
TRADE_CURVE_MID = 0.9
TRADE_CURVE_SCALE = 0.85
PRODUCTION_CURVE = 0.75   # how steeply value climbs with production

# What a trade_score would cost, highest first. Age is already inside
# trade_score, so one ladder works for everyone. Calibrated against the real
# deals in data/trades/trade_database.csv (score in the season of the trade):
#   88.6 Harden 2021 → 4 firsts + young players     80.0 Davis 2019 → 3 firsts + 3 young players
#   69.5 Mitchell 2022 → 3 firsts + 3 players        70.4 Durant 2023 → 4 firsts + Bridges
#   61.8 D. Murray 2022 → 3 firsts                   54.8 Conley 2019 → 2 firsts
#   43.5 J. Allen 2021 → 1 first                     34.4 Poeltl 2023 → 1 protected first
PICK_LADDER = [
    (85, "4-5 firsts + young starters (franchise player)"),
    (73, "3-4 firsts + quality young players"),
    (64, "2-3 firsts + rotation players"),
    (55, "1-2 firsts + rotation players"),
    (46, "1 first + rotation players"),
    (36, "1 first (likely protected)"),
    (26, "a protected first or a few seconds"),
    (15, "second-round picks / salary filler"),
    (0,  "minimum contract / waiver candidate"),
]

DRAFT_PATH = PROJECT_ROOT / "data" / "processed" / "draft_history.csv"


def load_draft_history(path: Path = DRAFT_PATH) -> pd.DataFrame | None:
    """
    PLAYER_ID → draft year and overall pick, from nba_api's DraftHistory
    (src/scripts/fetch_draft.py). Returns None when the file isn't there, and
    pedigree is then treated as 1.0 for everyone.
    """
    if not path.exists():
        return None
    d = pd.read_csv(path, usecols=["PERSON_ID", "SEASON", "OVERALL_PICK"])
    d = d.sort_values("SEASON").drop_duplicates("PERSON_ID", keep="last")
    return d.rename(columns={"PERSON_ID": "PLAYER_ID", "SEASON": "DRAFT_YEAR"})


def load_defense_awards(path: Path = DEFENSE_PATH) -> pd.DataFrame | None:
    """
    PLAYER_ID, SEASON, AWARD (DPOY / ALL_DEF_1 / ALL_DEF_2), from
    src/scripts/import_archive.py (honors.csv; other honors there are ignored). None when the file isn't there
    (then there's no defense bonus).
    """
    if not path.exists():
        return None
    return pd.read_csv(path, dtype={"SEASON": str})


def _defense_bonus(df: pd.DataFrame) -> pd.Series:
    """Production points for each player-season's best defensive honor."""
    awards = load_defense_awards()
    zero = pd.Series(0.0, index=df.index)
    if awards is None or awards.empty or not {"PLAYER_ID", "SEASON"}.issubset(df.columns):
        return zero
    awards = awards.assign(points=awards["AWARD"].map(DEFENSE_BONUS).fillna(0.0))
    best = awards.groupby(["PLAYER_ID", "SEASON"])["points"].max()

    key = pd.MultiIndex.from_arrays([df["PLAYER_ID"], df["SEASON"].astype(str)])
    bonus = pd.Series(best.reindex(key).to_numpy(), index=df.index).fillna(0.0)

    # seasons after the last one with awards: carry part of last season's honor
    latest = _season_year(awards["SEASON"]).max()
    year = _season_year(df["SEASON"])
    pending = year > latest
    if pending.any():
        prev_key = pd.MultiIndex.from_arrays(
            [df["PLAYER_ID"], (year - 1).astype(str) + "-" + (year % 100).astype(str).str.zfill(2)]
        )
        carried = pd.Series(best.reindex(prev_key).to_numpy(), index=df.index).fillna(0.0)
        bonus = bonus.where(~pending, DEFENSE_CARRY * carried)
    return bonus


def load_epm(path: Path = EPM_PATH) -> pd.DataFrame | None:
    """PLAYER_ID, SEASON, EPM_OFF, EPM_DEF, EPM from src/scripts/import_archive.py."""
    if not path.exists():
        return None
    return pd.read_csv(path, dtype={"SEASON": str})


def add_epm(df: pd.DataFrame) -> pd.DataFrame:
    """Attach EPM_DEF (and EPM_OFF / EPM) to each player-season that has it."""
    epm = load_epm()
    if epm is None or not {"PLAYER_ID", "SEASON"}.issubset(df.columns) or "EPM_DEF" in df.columns:
        return df
    return df.merge(
        epm[["PLAYER_ID", "SEASON", "EPM_OFF", "EPM_DEF", "EPM"]], on=["PLAYER_ID", "SEASON"], how="left"
    ).set_axis(df.index)


def _playoff_bonus(df: pd.DataFrame) -> pd.DataFrame:
    """playoff_gp, playoff_perf, playoff_run (production points) per player-season."""
    out = pd.DataFrame({"playoff_gp": 0.0, "playoff_perf": 0.0, "playoff_run": 0.0}, index=df.index)
    if not PLAYOFF_PATH.exists() or not {"PLAYER_ID", "SEASON"}.issubset(df.columns):
        return out
    po = pd.read_csv(PLAYOFF_PATH, dtype={"SEASON": str})
    stats = [s for s in PLAYOFF_BOX_WEIGHTS if s in df.columns and s in po.columns]
    q = _qualified(df)
    mean = df[q].groupby("SEASON")[stats].mean()
    std = df[q].groupby("SEASON")[stats].std()

    def composite(frame: pd.DataFrame) -> pd.Series:
        total = pd.Series(0.0, index=frame.index)
        for st in stats:
            z = (pd.to_numeric(frame[st], errors="coerce") - frame["SEASON"].map(mean[st])) / frame["SEASON"].map(std[st])
            total += z.clip(-3, 5).fillna(0.0) * PLAYOFF_BOX_WEIGHTS[st]
        return total

    reg = df[["PLAYER_ID", "SEASON"]].assign(reg_c=composite(df)).drop_duplicates(["PLAYER_ID", "SEASON"])
    po = po[po["SEASON"].isin(mean.index)].copy()
    po["po_c"] = composite(po)
    x = po.merge(reg, on=["PLAYER_ID", "SEASON"], how="inner")
    x["delta"] = x["po_c"] - x["reg_c"]
    rotation = (x["GP"] >= 4) & (x["MIN"] >= PLAYOFF_ROTATION_MIN)
    x["delta"] -= x["SEASON"].map(x[rotation].groupby("SEASON")["delta"].median()).fillna(0.0)
    sd = x.loc[rotation, "delta"].std() or 1.0
    x["playoff_perf"] = (
        (x["delta"] / sd).clip(-PLAYOFF_PERF_CLIP, PLAYOFF_PERF_CLIP)
        * (x["GP"] / PLAYOFF_FULL_GP).clip(upper=1.0)
        * PLAYOFF_PERF_POINTS
    ).where(x["MIN"] >= PLAYOFF_ROTATION_MIN, 0.0)
    x["playoff_run"] = (((x["GP"] - 6) / 6).clip(0, 3) * PLAYOFF_RUN_POINTS).where(x["MIN"] >= PLAYOFF_CORE_MIN, 0.0)
    x = x.rename(columns={"GP": "playoff_gp"}).set_index(["PLAYER_ID", "SEASON"])
    keys = pd.MultiIndex.from_frame(df[["PLAYER_ID", "SEASON"]])
    for col in out.columns:
        out[col] = x[col].reindex(keys).fillna(0.0).to_numpy()
    return out


def _prestige_factor(df: pd.DataFrame) -> pd.Series:
    """Trade-value multiplier for recent All-NBA teams and MVP votes."""
    one = pd.Series(1.0, index=df.index)
    honors = load_defense_awards()
    if honors is None or not {"PLAYER_ID", "SEASON"}.issubset(df.columns):
        return one
    pts = honors["AWARD"].map(PRESTIGE_POINTS).fillna(0.0)
    mvp = honors["SHARE"].where(honors["AWARD"].isin(["MVP", "MVP_VOTES"]), 0.0).fillna(0.0) * PRESTIGE_MVP_POINTS
    per = (honors.assign(p=pts + mvp).groupby(["PLAYER_ID", "SEASON"])["p"].sum())
    start = df["SEASON"].str[:4].astype(int)
    total = pd.Series(0.0, index=df.index)
    for back, weight in enumerate(PRESTIGE_RECENCY):
        season = (start - back).astype(str) + "-" + ((start - back + 1) % 100).astype(str).str.zfill(2)
        keys = pd.MultiIndex.from_arrays([df["PLAYER_ID"], season])
        total += per.reindex(keys).fillna(0.0).to_numpy() * weight
    return (1 + PRESTIGE_PER_POINT * total).clip(upper=PRESTIGE_MAX).round(3)


def load_salaries(path: Path = SALARY_PATH) -> pd.DataFrame | None:
    """PLAYER_ID, SEASON, SALARY from src/scripts/import_archive.py (None if missing)."""
    if not path.exists():
        return None
    return pd.read_csv(path, dtype={"SEASON": str})


def load_contracts(path: Path = CONTRACTS_PATH) -> pd.DataFrame | None:
    """Current deals: SALARY_<season> and OPTION_<season> columns per player."""
    if not path.exists():
        return None
    return pd.read_csv(path, dtype={"SEASON": str})


def _fair_salary_share(z: pd.Series) -> pd.Series:
    """What a player producing at snapshot z is worth, as a share of a team payroll."""
    xs, ys = zip(*FAIR_SALARY)
    fair = pd.Series(np.interp(z, xs, ys), index=z.index)
    above = z > xs[-1]
    return fair.where(~above, ys[-1] + FAIR_SALARY_SLOPE_ABOVE * (z - xs[-1]))


def _contract_schedule(df: pd.DataFrame, by_key: pd.Series, payroll: pd.Series) -> tuple[list, list]:
    """
    For each remaining contract year k (0 = this season): the salary as a share
    of that season's average payroll, and how much the year counts.

    Current deals (contracts.csv): the real future salaries; option years count
    half (but never the current season, which is already being paid). Future
    payrolls are grown PAYROLL_GROWTH a year from the current one.
    Past seasons: the deal is read off the salary history. It continues while
    next season's salary is within -15% / +20% of this one (raises inside a deal
    are capped near 8%; a new deal usually jumps).
    """
    weights = CONTRACT_YEAR_WEIGHTS
    year = _season_year(df["SEASON"])
    label = lambda y: f"{y}-{(y + 1) % 100:02d}"
    latest_payroll = payroll.iloc[-1]
    latest_year = _season_year(pd.Series(payroll.index)).max()

    shares, counts = [], []
    prev, alive = None, pd.Series(True, index=df.index)
    for k, w in enumerate(weights):
        seasons = (year + k).map(label)
        key = pd.MultiIndex.from_arrays([df["PLAYER_ID"], seasons])
        sal = pd.Series(by_key.reindex(key).to_numpy(), index=df.index, dtype=float)
        if k == 0:
            alive = sal.notna()
        else:
            alive &= sal.notna() & (sal / prev).between(0.85, 1.20)
        pay = seasons.map(payroll)
        pay = pay.fillna(latest_payroll * (1 + PAYROLL_GROWTH) ** ((year + k) - latest_year))
        shares.append((sal / pay).where(alive))
        counts.append(pd.Series(np.where(alive, w, 0.0), index=df.index))
        prev = sal

    contracts = load_contracts()
    if contracts is not None and not contracts.empty:
        current = contracts["SEASON"].iloc[0]
        cur_year = _season_year(pd.Series([current])).iloc[0]
        con = contracts.drop_duplicates("PLAYER_ID").set_index("PLAYER_ID")
        cols = sorted(c for c in con.columns if c.startswith("SALARY_"))
        rows = (df["SEASON"] == current) & df["PLAYER_ID"].isin(con.index)
        ids = df.loc[rows, "PLAYER_ID"]
        for k, w in enumerate(weights):
            if k >= len(cols):
                shares[k] = shares[k].where(~rows)
                counts[k] = counts[k].where(~rows, 0.0)
                continue
            sal = ids.map(con[cols[k]])
            opt = con.get("OPTION_" + cols[k][len("SALARY_"):])
            optional = ids.map(opt).notna() if (opt is not None and k > 0) else pd.Series(False, index=ids.index)
            season_k = label(cur_year + k)
            pay = payroll.get(season_k, latest_payroll * (1 + PAYROLL_GROWTH) ** (cur_year + k - latest_year))
            shares[k] = shares[k].where(~rows, sal / pay)
            counts[k] = counts[k].copy()
            counts[k].loc[rows] = np.where(sal.notna(), w * np.where(optional, OPTION_YEAR_WEIGHT, 1.0), 0.0)
    return shares, counts


def _contract_factor(df: pd.DataFrame) -> pd.DataFrame:
    """salary, salary_share, fair_salary_share, contract_years and contract_factor."""
    out = pd.DataFrame(index=df.index)
    salaries = load_salaries()
    if salaries is None or not {"PLAYER_ID", "SEASON"}.issubset(df.columns):
        out["salary"] = np.nan
        out["salary_share"] = np.nan
        out["fair_salary_share"] = np.nan
        out["contract_years"] = np.nan
        out["contract_factor"] = 1.0
        return out

    by_key = salaries.set_index(["PLAYER_ID", "SEASON"])["SALARY"]
    payroll = salaries.groupby("SEASON")["SALARY"].sum().sort_index() / 30
    key = pd.MultiIndex.from_arrays([df["PLAYER_ID"], df["SEASON"].astype(str)])
    salary = pd.Series(by_key.reindex(key).to_numpy(), index=df.index, dtype=float)
    fair = _fair_salary_share(df["snapshot_z"])

    shares, counts = _contract_schedule(df, by_key, payroll)
    surplus = sum(c * (fair - sh).fillna(0.0) for sh, c in zip(shares, counts))
    years = sum(counts)

    lo, hi = CONTRACT_LIMITS
    factor = np.exp((CONTRACT_STRENGTH * surplus).clip(np.log(lo), np.log(hi)))
    out["salary"] = salary
    out["salary_share"] = shares[0].round(3)
    out["fair_salary_share"] = fair.round(3)
    out["contract_years"] = years.where(salary.notna()).round(2)
    out["contract_factor"] = factor.where(salary.notna(), 1.0).round(3)  # no salary data -> neutral
    return out


def _season_year(season: pd.Series) -> pd.Series:
    """'2023-24' → 2023"""
    return season.astype(str).str[:4].astype(int)


def _qualified(df: pd.DataFrame) -> pd.Series:
    mask = pd.Series(True, index=df.index)
    if "GP" in df.columns:
        mask &= df["GP"] >= QUALIFIED_MIN_GP
    if "MIN" in df.columns:
        mask &= df["MIN"] >= QUALIFIED_MIN_MIN
    return mask


def _season_z(df: pd.DataFrame, values: pd.Series, qualified: pd.Series) -> pd.Series:
    """
    Standard score within each season: how many standard deviations above the
    qualified average. Unlike min-max, one outlier season (Jokić) doesn't
    shrink everyone else's number.
    """
    groups = df["SEASON"] if "SEASON" in df.columns else pd.Series(0, index=df.index)
    ref = values.where(qualified)
    mean = ref.groupby(groups).transform("mean")
    std = ref.groupby(groups).transform("std").replace(0, np.nan)
    # no spread (or a one-player season) → everyone is average
    return ((values - mean) / std).astype(float).fillna(0.0)


def _production(df: pd.DataFrame, weights: dict[str, float]) -> pd.Series:
    """Weighted production z-score per player-season."""
    qualified = _qualified(df)
    total = sum(weights.values())
    raw = pd.Series(0.0, index=df.index)
    for stat, weight in weights.items():
        stat_z = _season_z(df, pd.to_numeric(df[stat], errors="coerce"), qualified)
        raw += stat_z.clip(-3, 4) * (weight / total)

    z = _season_z(df, raw, qualified)
    if "GP" in df.columns:
        z = z * (df["GP"] / FULL_SAMPLE_GP).clip(upper=1.0)
    return z


def _assign_tier(score: float) -> str:
    for threshold, label in TIER_THRESHOLDS:
        if score >= threshold:
            return label
    return "Minimum Contract"


def _stars(tier: str) -> str:
    """Tier → star string with half stars, e.g. '★★★★½'."""
    value = TIER_STARS.get(tier, 1.0)
    full = int(value)
    half = value - full >= 0.5
    return "★" * full + ("½" if half else "") + "☆" * (5 - full - int(half))


def _pick_value(trade_score: float) -> str:
    for threshold, label in PICK_LADDER:
        if trade_score >= threshold:
            return label
    return PICK_LADDER[-1][1]


def _prior(df: pd.DataFrame, col: str, years_back: int) -> pd.Series:
    """The same player's value of `col` from `years_back` seasons earlier (NaN if no row)."""
    lookup = df.set_index(["PLAYER_ID", "_year"])[col]
    key = pd.MultiIndex.from_arrays([df["PLAYER_ID"], df["_year"] - years_back])
    return pd.Series(lookup.reindex(key).to_numpy(), index=df.index)


def _trade_model_weights(df: pd.DataFrame) -> tuple[str, dict[str, float]]:
    """Choose a complete scoring profile that matches the available data."""
    if "NET_RATING" in df.columns and df["NET_RATING"].notna().any():
        return "advanced_net_rating", STAT_WEIGHTS
    return "traditional_plus_minus", BASE_STAT_WEIGHTS


def compute_trade_value(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add production_score, tier, stars, trade_score, pick_value and the trade
    factors. Pass every season you have: the snapshot, availability and
    progression look back up to two seasons per player.
    """
    df = add_epm(add_efficiency_metrics(df.copy()))
    model_profile, selected_weights = _trade_model_weights(df)
    weights = {s: w for s, w in selected_weights.items() if s in df.columns}
    if not weights:
        raise ValueError("No stat columns found to compute trade value")

    # ── production → tier and stars ─────────────────────────────────────────
    df["defense_bonus"] = _defense_bonus(df)
    if "EPM_DEF" in df.columns:
        df["defense_bonus"] = df["defense_bonus"].where(df["EPM_DEF"].isna(), df["defense_bonus"] * DEFENSE_BONUS_WITH_EPM)
    playoffs = _playoff_bonus(df)
    df[playoffs.columns] = playoffs
    df["playoff_bonus"] = (playoffs["playoff_perf"] + playoffs["playoff_run"]).round(1)
    # bonuses are in production points; 12 points = one standard deviation
    df["production_z"] = _production(df, weights) + (df["defense_bonus"] + df["playoff_bonus"]) / 12
    df["production_score"] = (55 + 12 * df["production_z"]).clip(0, 100).round(1)
    df["tier"] = df["production_score"].apply(_assign_tier)
    df["stars"] = df["tier"].apply(_stars)
    df["model_profile"] = model_profile

    # ── history lookups ──────────────────────────────────────────────────────
    has_history = {"PLAYER_ID", "SEASON"}.issubset(df.columns)
    if has_history:
        df["_year"] = _season_year(df["SEASON"])
        season_games = df["_year"].map(lambda y: SEASON_GAMES.get(y, 82))
        df["_share"] = (df["GP"] / season_games).clip(upper=1.0) if "GP" in df.columns else 1.0

        first_year = df.groupby("PLAYER_ID")["_year"].transform("min")
        z1, z2 = _prior(df, "production_z", 1), _prior(df, "production_z", 2)
        s1, s2 = _prior(df, "_share", 1), _prior(df, "_share", 2)
        # a season he was already in the league for but has no row = missed it entirely
        s1 = s1.where(s1.notna(), (df["_year"] - 1 >= first_year).map({True: 0.0, False: float("nan")}))
        s2 = s2.where(s2.notna(), (df["_year"] - 2 >= first_year).map({True: 0.0, False: float("nan")}))
    else:
        df["_share"] = 1.0
        z1 = z2 = s1 = s2 = pd.Series(float("nan"), index=df.index)

    # ── 3-season snapshot, weighted by games actually played ────────────────
    # Kawhi 2017-18 (9 games) mostly reads as his 2016-17 season.
    w0 = SNAPSHOT_WEIGHTS[0] * df["_share"].clip(lower=0.05)
    w1 = SNAPSHOT_WEIGHTS[1] * s1.fillna(0)
    w2 = SNAPSHOT_WEIGHTS[2] * s2.fillna(0)
    df["snapshot_z"] = (
        (w0 * df["production_z"] + w1 * z1.fillna(0) + w2 * z2.fillna(0)) / (w0 + w1 + w2)
    )

    # ── availability: share of team games over the last 3 seasons ───────────
    a0, a1, a2 = AVAILABILITY_WEIGHTS
    avail = (a0 * df["_share"] + a1 * s1.fillna(0) + a2 * s2.fillna(0)) / (
        a0 + a1 * s1.notna() + a2 * s2.notna()
    )
    df["availability"] = avail.round(3)
    df["durability_factor"] = (0.5 + 0.5 * avail).round(3)

    # ── progression: PPG change vs the season right before ──────────────────
    if has_history and "PTS" in df.columns:
        pts_change = (df["PTS"] - _prior(df, "PTS", 1)).clip(-5, 10)
        df["progression_bonus"] = pts_change.round(1)
        df["progression_factor"] = (1 + 0.03 * pts_change).fillna(1.0).round(3)
    else:
        df["progression_bonus"] = float("nan")
        df["progression_factor"] = 1.0

    # ── age ─────────────────────────────────────────────────────────────────
    if "AGE" in df.columns:
        age = df["AGE"].fillna(27)
        base = age.round().clip(19, 35).map(AGE_CURVE)
        # stars age slower: up to half the decline is forgiven
        established = ((df["snapshot_z"] - 1.5) / 1.5).clip(0, 1)
        age_factor = base.where(base >= 1, base + (1 - base) * 0.5 * established)
        # proven young stars: +10% per year of prime (before 27), full at All-Star level
        star = ((df["snapshot_z"] - YOUNG_STAR_FROM) / (YOUNG_STAR_FULL - YOUNG_STAR_FROM)).clip(0, 1)
        age_factor = age_factor * (1 + YOUNG_STAR_RATE * (27 - age).clip(0, 6) * star)
        df["age_factor"] = age_factor.round(3)
    else:
        df["age_factor"] = 1.0

    # ── draft pedigree ──────────────────────────────────────────────────────
    draft = load_draft_history() if has_history else None
    if draft is not None:
        info = df[["PLAYER_ID"]].merge(draft, on="PLAYER_ID", how="left").set_index(df.index)
        df["draft_pick"] = info["OVERALL_PICK"]
        bonus = pd.Series(1.0, index=df.index)
        for last_pick, mult in reversed(DRAFT_PEDIGREE):
            bonus = bonus.where(~(info["OVERALL_PICK"] <= last_pick), mult)
        career_year = df["_year"] - info["DRAFT_YEAR"] + 1
        by_time = (1 - (career_year - 1) / PEDIGREE_FADE_YEARS).clip(0, 1).fillna(0.0)
        unproven = (1 - df["snapshot_z"].abs() / PEDIGREE_PROVEN_Z).clip(0, 1)
        df["pedigree_factor"] = (1 + (bonus - 1) * by_time * unproven).round(3)
    else:
        df["draft_pick"] = float("nan")
        df["pedigree_factor"] = 1.0

    # ── contract ────────────────────────────────────────────────────────────
    contract = _contract_factor(df)
    df[contract.columns] = contract
    df["prestige_factor"] = _prestige_factor(df)

    # ── trade score ─────────────────────────────────────────────────────────
    log_value = PRODUCTION_CURVE * df["snapshot_z"] + np.log(
        df["age_factor"] * df["durability_factor"] * df["progression_factor"]
        * df["pedigree_factor"] * df["contract_factor"] * df["prestige_factor"]
    )
    df["trade_score"] = (
        100 / (1 + np.exp(-(log_value - TRADE_CURVE_MID) / TRADE_CURVE_SCALE))
    ).round(1)
    df["pick_value"] = df["trade_score"].apply(_pick_value)

    df["production_z"] = df["production_z"].round(3)
    df["snapshot_z"] = df["snapshot_z"].round(3)
    return df.drop(columns=[c for c in ["_year", "_share"] if c in df.columns])


def trade_value_rankings(
    df: pd.DataFrame,
    season: str | None = None,
    tier: str | None = None,
    min_games: int = 20,
    n: int = 50,
    sort_by: str = "trade_score"
) -> pd.DataFrame:
    # Score every season first: the snapshot, availability and progression
    # need each player's earlier seasons. Already-scored frames are reused.
    df = df.copy() if "trade_score" in df.columns else compute_trade_value(df)

    if season is None and "SEASON" in df.columns:
        season = df["SEASON"].max()

    if season and "SEASON" in df.columns:
        df = df[df["SEASON"] == season]

    if "GP" in df.columns:
        df = df[df["GP"] >= min_games]

    if tier:
        df = df[df["tier"] == tier]

    display_cols = [c for c in [
        # identity
        "PLAYER_NAME", "TEAM_ABBREVIATION", "SEASON", "AGE", "GP",

        # standard stats scouts look at first
        "PTS",          # PPG
        "REB",          # RPG
        "AST",          # APG
        "FG_PCT",       # FG%
        "TS_PCT",       # True shooting %
        "USG_PCT",      # Usage rate
        "NET_RATING",   # preferred impact metric when available
        "PLUS_MINUS_PER_GAME",  # fallback impact metric
        "PIE",

        # model output
        "stars",            # production rating (half stars)
        "tier",             # production tier
        "production_score", # how well they played, 0-100 (includes defense bonus)
        "defense_bonus",    # production points from DPOY / All-Defensive
        "playoff_bonus",    # production points from playoff play and depth of run
        "trade_score",      # what they'd cost: production + age + health + trend + pedigree
        "pick_value",       # trade_score as a pick package
        "age_factor",
        "durability_factor",
        "progression_factor",
        "pedigree_factor",
        "contract_factor",
        "prestige_factor",
        "salary",
        "model_profile",
    ] if c in df.columns]

    return (
        df[display_cols]
        .sort_values(sort_by, ascending=False)
        .head(n)
        .reset_index(drop=True)
    )


def format_trade_value_prompt(player_row: dict) -> str:
    name       = player_row.get("PLAYER_NAME", "This player")
    tier       = player_row.get("tier", "Unknown")
    score      = player_row.get("trade_score", 0)
    production = player_row.get("production_score", 0)
    age        = player_row.get("AGE", "Unknown")
    gp         = player_row.get("GP", "Unknown")
    pts        = player_row.get("PTS", 0)
    reb        = player_row.get("REB", 0)
    ast        = player_row.get("AST", 0)
    ts_pct     = player_row.get("TS_PCT", 0)
    net_rating = player_row.get("NET_RATING")
    plus_minus = player_row.get("PLUS_MINUS_PER_GAME")
    usg_pct    = player_row.get("USG_PCT", "N/A")
    pie        = player_row.get("PIE")
    model_profile = player_row.get("model_profile", "traditional_plus_minus")
    progression_bonus = player_row.get("progression_bonus", 0)
    season     = player_row.get("SEASON", "Unknown")

    if pd.notna(net_rating):
        impact_line = f"{float(net_rating):.1f} NET_RATING"
        impact_instruction = "reference NET_RATING and efficiency"
    elif pd.notna(plus_minus):
        impact_line = f"{float(plus_minus):.1f} PLUS_MINUS per game"
        impact_instruction = (
            "reference PLUS_MINUS as a noisy team-impact proxy and efficiency; "
            "do not claim NET_RATING is available"
        )
    else:
        impact_line = "No team-impact metric available"
        impact_instruction = "explain that team-impact data is unavailable"

    if pd.notna(pie):
        impact_line += f", {pie} PIE"

    return f"""You are an NBA front office analyst evaluating trade value.

Player: {name}
Season: {season}
Production tier: {tier} (production {production}/100)
Trade score: {score}/100 (production adjusted for age, availability, trend and draft pedigree)
Age: {age} | Games Played: {gp}

Counting stats: {pts} PPG, {reb} RPG, {ast} APG
Efficiency: {ts_pct:.1%} True Shooting, {usg_pct} Usage Rate
Team impact: {impact_line}
Scoring model: {model_profile}

In 3-4 sentences:
1. Explain why this player has this trade value tier - {impact_instruction}, not just counting stats
2. What they offer a team acquiring them
3. What type of team should target them and why

Be specific with the numbers. Analytical tone, not hype.
Note if their counting stats over or understate their value based on team impact metrics."""
