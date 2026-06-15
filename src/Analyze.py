from pathlib import Path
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


# ── Trade Value Model ─────────────────────────────────────────────────────────

# Updated weights — three categories now:
#
# COUNTING STATS (30%) — what they produce
#   Still matter but reduced because volume can deceive.
#   A high-usage player on a bad team inflates these.
#
# EFFICIENCY STATS (40%) — HOW they produce
#   TS_PCT: are they scoring efficiently?
#   USG_PCT: how much of the offense runs through them?
#   PIE: overall impact on the game (NBA's catch-all)
#   AST_PCT: playmaking impact beyond raw AST numbers
#             → this is the Nash fix: his AST_PCT was elite
#             even when raw AST numbers looked modest
#
# TEAM IMPACT (30%) — did winning happen WITH them?
#   NET_RATING: the most important single stat for trade value
#               Steve Nash 2004-05: +12.1 NET_RATING
#               a player with 25 PPG but -5 NET_RATING is hurting their team
#   PLUS_MINUS: raw, noisy, but directionally correct
#   DEF_RATING: already inverted in clean_data.py so higher = better defender

STAT_WEIGHTS = {
    # counting
    "PTS":        0.12,
    "REB":        0.08,
    "AST":        0.06,
    "STL":        0.04,
    "BLK":        0.04,  # reduced — BLK inflated for rim-only bigs

    # efficiency
    "TS_PCT":     0.12,
    "USG_PCT":    0.08,  # high usage = trusted, but penalized by NET_RATING if inefficient
    "PIE":        0.12,
    "AST_PCT":    0.08,

    # team impact
    "NET_RATING": 0.15,  # highest single weight — this is the Nash fix
    "PLUS_MINUS_PER_GAME": 0.07,
    "DEF_RATING": 0.04,  # already inverted — higher = better defender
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

TIER_THRESHOLDS = [
    (85, "Superstar"),
    (70, "All-Star"),
    (55, "Quality Starter"),
    (40, "Solid Role Player"),
    (25, "Role Player"),
    (0,  "Minimum Contract"),
]

def _age_factor(age: float, performance_score: float) -> float:
    """
    Age multiplier — WITH a superstar floor.

    PROBLEM THIS FIXES:
    A flat age curve discounts a 31-year-old Giannis the same as
    a 31-year-old bench player. But elite talent is scarce —
    teams pay premiums for proven stars regardless of age because
    there's no replacement available. KD at 35 still got 4 firsts.

    HOW IT WORKS:
    performance_score is the player's CURRENT production score (0-1),
    computed before any age adjustment. If it's high enough to mean
    "this person is a genuine star right now," age barely matters
    until deep decline. If it's lower, the normal steep curve applies —
    replacement-level talent at any age is plentiful.
    """
    # tier 1 — franchise/superstar-level production right now
    # scarcity premium: age barely matters until undeniable decline
    if performance_score >= 0.70:
        if age <= 28:   return 1.10
        if age <= 32:   return 1.00   # no penalty — still elite, still scarce
        if age <= 35:   return 0.90   # KD at 35 still commanded a premium
        return 0.78

    # tier 2 — all-star level production
    elif performance_score >= 0.50:
        if age <= 23:   return 1.15
        if age <= 28:   return 1.10
        if age <= 31:   return 0.95
        if age <= 34:   return 0.80
        return 0.65

    # tier 3 — role player / replacement-level production
    # age matters MOST here — easily replaceable at any age
    else:
        if age <= 23:   return 1.15
        if age <= 28:   return 1.10
        if age <= 31:   return 0.90
        return 0.70


def _durability_factor(gp: float, performance_score: float) -> float:
    """
    Games played multiplier — also with an elite floor.

    A star who plays 55 games due to load management is still
    a known quantity worth building around. A replacement-level
    player who plays 55 games is a bigger red flag — there's less
    proven ceiling to offset the missed time.
    """
    if performance_score >= 0.70:
        if gp >= 50:    return 1.00
        if gp >= 35:    return 0.90
        return 0.80

    else:
        if gp >= 60:    return 1.00
        if gp >= 40:    return 0.85
        if gp >= 20:    return 0.70
        return 0.55


def _scarcity_bonus(performance_score: float) -> float:
    """
    Smooth scarcity premium for elite performers.

    WHY: Top-tier talent is irreplaceable. Teams pay premiums
    beyond what raw stats suggest because there's no alternative
    supply — this is the "Giannis effect."

    HOW: ramps smoothly from 1.0x at performance_score=0.60
    up to 1.20x at performance_score=0.85+.
    Smooth ramp avoids a hard cliff where 0.69 vs 0.71 produces
    a jarring jump in trade_score.
    """
    if performance_score <= 0.60:
        return 1.0

    # min(..., 1.0) caps the ramp so it never exceeds the 0.60→0.85 range
    ramp = min((performance_score - 0.60) / 0.25, 1.0)
    return 1.0 + (0.20 * ramp)


def _assign_tier(score: float) -> str:
    for threshold, label in TIER_THRESHOLDS:
        if score >= threshold:
            return label
    return "Minimum Contract"

def _stars(trade_score: float) -> str:
    """Convert 0-100 score to 0-5 star display string."""
    if trade_score >= 90: return "★★★★★"
    if trade_score >= 75: return "★★★★☆"
    if trade_score >= 55: return "★★★☆☆"
    if trade_score >= 35: return "★★☆☆☆"
    return "★☆☆☆☆"


def _pick_value(trade_score: float, age: float) -> str:
    """
    Express a player's trade value in first round pick equivalents.
    This is how real front offices price trades.

    Age matters here separately from the trade score —
    a 22-year-old All-Star gets a premium over a 31-year-old All-Star
    because you're buying more years of control.
    """
    # youth bonus — young players command more picks
    # even at the same current performance level
    if age <= 23:   youth = "high"
    elif age <= 27: youth = "mid"
    elif age <= 31: youth = "low"
    else:           youth = "none"

    if trade_score >= 90:
        # superstar — franchise piece, costs multiple firsts
        picks = {
            "high": "2-3 unprotected firsts + All-Star player + decent role players",
            "mid":  "2 unprotected firsts +  2-3 quality role players",
            "low":  "1-2 firsts + multiple pieces",
            "none": "1 first + decent role players",
        }
    elif trade_score >= 75:
        # all-star — expensive but not untouchable
        picks = {
            "high": "1-2 firsts + quality starter",
            "mid":  "1 unprotected first + role players",
            "low":  "1 first (possibly protected)",
            "none": "1 protected first or 2 seconds",
        }
    elif trade_score >= 55:
        # quality starter — mid-level trade piece
        picks = {
            "high": "1 first or 2 seconds + player",
            "mid":  "1 protected first or 2 seconds",
            "low":  "1-2 second round picks",
            "none": "1 second round pick",
        }
    elif trade_score >= 35:
        # role player — depth piece
        picks = {
            "high": "1-2 second round picks",
            "mid":  "1 second round pick",
            "low":  "1 late second or filler",
            "none": "expiring contract / filler",
        }
    else:
        # minimum value
        picks = {
            "high": "1 late second",
            "mid":  "expiring contract",
            "low":  "waiver / buyout candidate",
            "none": "waiver / buyout candidate",
        }

    return picks[youth]

def _upside_score(age: float, trade_score: float) -> float:
    """Bonus for young players with high trade scores — they have more room to grow."""
    if age <= 21: 
        age_mult = 1.50
    elif age <= 23:
        age_mult = 1.25
    elif age <= 25:
        age_mult = 1.15
    elif age <= 27:
        age_mult = 1.00
    elif age <= 30:
        age_mult = 0.85
    elif age <= 33:
        age_mult = 0.65
    elif age <= 36:
        age_mult = 0.40
    else:
        age_mult = 0.25
    return round(min(trade_score * age_mult, 100), 1)

def progression_bonus(df: pd.DataFrame, player_id: int, current_season = str) -> float:
    "Check if player improved from last season. Improving players get a bonus -"
    "declining players get a penalty."

    if "PLAYER_ID" not in df.columns or "SEASON" not in df.columns or "trade_score" not in df.columns:
        return 0.0
    
    player_seasons = df[df["PLAYER_ID"] == player_id].sort_values("SEASON")

    seasons_list = player_seasons["SEASON"].tolist()

    if current_season not in seasons_list:
        return 0.0  
    
    current_idx = seasons_list.index(current_season)
    if current_idx == 0:
        return 0.0
    
    prev_season = seasons_list[current_idx - 1]
    curr_pts = player_seasons[player_seasons["SEASON"] == current_season]["PTS"].values
    prev_pts = player_seasons[player_seasons["SEASON"] == prev_season]["PTS"].values
    if len(curr_pts) == 0 or len(prev_pts) == 0:
        return 0.0
    pts_change = float(curr_pts[0] - prev_pts[0])
    return round(max(min(pts_change * 1.0, 10.0), -10.0), 1)  # cap bonus/penalty between -10 and +10


def _era_normalize(df: pd.DataFrame, stat: str) -> pd.Series:
    """
    Normalize a stat WITHIN each season rather than across all seasons.

    WHY THIS MATTERS:
    The NBA changes dramatically era to era:
    - 2004-05 league avg pace: ~90 possessions/game
    - 2023-24 league avg pace: ~100 possessions/game

    More possessions = more counting stats for everyone.
    A 25 PPG scorer in 2024 is NOT the same as a 25 PPG scorer in 2005.

    By normalizing within each season, we're asking:
    "How good was this player RELATIVE TO THEIR ERA?"
    not "How do their raw numbers compare across time?"

    Steve Nash 2004-05: 11.5 AST/game
    League average that year: ~5.5 AST/game
    He was WAY above average for his era — era normalization captures this.

    HOW IT WORKS:
    .groupby("SEASON")[stat] — split into one group per season
    .transform(lambda x: ...) — apply function to each group
                                 BUT keep the original index alignment
                                 (unlike .agg which collapses rows)

    So the result is the same length as df — each player gets their
    era-normalized score aligned back to their original row.
    """
    if "SEASON" not in df.columns:
        # fallback: normalize across full dataset if no season column
        col = df[stat].fillna(0)
        col_min, col_max = col.min(), col.max()
        if col_max == col_min:
            return pd.Series(0.5, index=df.index)
        return (col - col_min) / (col_max - col_min)

    def normalize_group(x):
        x = x.fillna(0)
        x_min, x_max = x.min(), x.max()
        if x_max == x_min:
            return pd.Series(0.5, index=x.index)
        return (x - x_min) / (x_max - x_min)

    return df.groupby("SEASON")[stat].transform(normalize_group)


def _trade_model_weights(df: pd.DataFrame) -> tuple[str, dict[str, float]]:
    """Choose a complete scoring profile that matches the available data."""
    if "NET_RATING" in df.columns and df["NET_RATING"].notna().any():
        return "advanced_net_rating", STAT_WEIGHTS
    return "traditional_plus_minus", BASE_STAT_WEIGHTS


def compute_trade_value(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add trade_score (0-100) and tier columns.
    Uses era normalization so cross-era comparisons are fair.
    """
    df = add_efficiency_metrics(df.copy())
    model_profile, selected_weights = _trade_model_weights(df)

    # only use weights for stats that exist in this dataframe
    available_weights = {
        stat: weight
        for stat, weight in selected_weights.items()
        if stat in df.columns
    }

    if not available_weights:
        raise ValueError("No stat columns found to compute trade value")

    # re-normalize weights to sum to 1.0 in case some stats are missing
    total_weight = sum(available_weights.values())
    normalized_weights = {
        stat: weight / total_weight
        for stat, weight in available_weights.items()
    }

    # build weighted era-normalized score for each stat
    # then sum them — result is a 0-1 performance score
    stat_scores = pd.DataFrame(index=df.index)

    for stat, weight in normalized_weights.items():
        era_normalized = _era_normalize(df, stat)
        # multiply normalized value by weight
        # a player who is 0.9 in PTS (top scorer in their era)
        # contributes 0.9 * 0.12 = 0.108 to their total score
        stat_scores[stat] = era_normalized * weight

    df["performance_score"] = stat_scores.sum(axis=1)

    # age and durability now depend on performance_score (superstar floor)
    # .apply(lambda row: ..., axis=1) runs per ROW so both AGE and
    # performance_score from the SAME row are available together
    if "AGE" in df.columns:
        df["age_factor"] = df.apply(
            lambda row: _age_factor(row["AGE"], row["performance_score"]),
            axis=1
        )
    else:
        df["age_factor"] = 1.0

    if "GP" in df.columns:
        df["durability_factor"] = df.apply(
            lambda row: _durability_factor(row["GP"], row["performance_score"]),
            axis=1
        )
    else:
        df["durability_factor"] = 1.0

    # scarcity bonus — separate multiplier for irreplaceable talent
    df["scarcity_bonus"] = df["performance_score"].apply(_scarcity_bonus)

    # final score 0-100
    df["trade_score"] = (
        df["performance_score"]
        * df["age_factor"]
        * df["durability_factor"]
        * df["scarcity_bonus"]
        * 100
    ).clip(0, 100).round(1)
    df["model_profile"] = model_profile

    df["tier"] = df["trade_score"].apply(_assign_tier)

    # upside and progression

    if "AGE" in df.columns:
        df["upside_score"] = df.apply(lambda row: _upside_score(row["AGE"], row["trade_score"]), axis=1)
    else:
        df["upside_score"] = df["trade_score"]

    if "PLAYER_ID" in df.columns and "SEASON" in df.columns:
        df["progression_bonus"] = df.apply(
            lambda row: progression_bonus(df, row["PLAYER_ID"], row["SEASON"]),
            axis=1
        )

        df["combined_value"] = (df["trade_score"] * 0.50 + df["upside_score"] * 0.35 + df["progression_bonus"] * 0.15).clip(0,100).round(1)

    else:
        df["combined_value"] = df["trade_score"]


    df["stars"] = df["trade_score"].apply(_stars)
    
    if "AGE" in df.columns:
        df["pick_value"] = df.apply(
            lambda row: _pick_value(row["trade_score"], row["AGE"]),
            axis=1
        )
    else:
        df["pick_value"] = df["trade_score"].apply(lambda s: _pick_value(s, 28))


    # drop intermediate columns
    df = df.drop(columns=["performance_score", "age_factor", "durability_factor", "scarcity_bonus"])

    return df


def trade_value_rankings(
    df: pd.DataFrame,
    season: str | None = None,
    tier: str | None = None,
    min_games: int = 20,
    n: int = 50,
    sort_by: str = "trade_score"
) -> pd.DataFrame:
    df = df.copy()

    if season is None and "SEASON" in df.columns:
        season = df["SEASON"].max()

    if season and "SEASON" in df.columns:
        df = df[df["SEASON"] == season]

    if "GP" in df.columns:
        df = df[df["GP"] >= min_games]

    df = compute_trade_value(df)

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
        "stars",          # visual rating
        "trade_score",    # numeric score behind stars
        "upside_score",   # future value
        "combined_value", # blended score
        "model_profile",
        "pick_value",     # what they'd cost in a trade
        "tier",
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
    trade_score = player_row.get("trade_score", 0)
    upside_score=player_row.get("upside_score", 0)
    combined_value = player_row.get("combined_value", 0)
    score      = player_row.get("trade_score", 0)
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
Tier: {tier} (score: {score}/100)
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
