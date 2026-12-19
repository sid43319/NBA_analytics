"""
trades.py — Trade evaluation using historical comparables + AI

HOW THIS WORKS:
1. Load the trade database (real historical trades)
2. Given a target player's stats, find the most similar historical trades
3. Feed those comparable trades as context to the AI
4. AI reasons from precedent: "based on what teams actually paid for
   similar players, here is what this player is worth"

This is better than a pure formula because:
- It learns from real market behavior, not just math
- It captures context: leverage, desperation, contract situation
- It's defensible: "based on real comparable trades"
"""

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).parent.parent
TRADES_PATH = PROJECT_ROOT / "data" / "trades" / "trade_database.csv"


# ── Loading ───────────────────────────────────────────────────────────────────

def load_trades() -> pd.DataFrame:
    """Load the historical trade database."""
    if not TRADES_PATH.exists():
        raise FileNotFoundError(
            f"Trade database not found at {TRADES_PATH.resolve()}. "
            "Create data/trades/trade_database.csv first."
        )
    return pd.read_csv(TRADES_PATH)


# ── Similarity Search ─────────────────────────────────────────────────────────

# These are the features we use to compare players
# and how much we weight each one in the similarity calculation
# weights don't need to sum to 1 — they're relative importance

SIMILARITY_FEATURES = {
    "pts":        1.5,   # scoring always matters
    "reb":        0.8,
    "ast":        1.0,   # playmaking important for value
    "net_rating": 2.0,   # most important — impact on winning
    "ts_pct":     1.2,   # efficiency matters for value
    "player_age": 1.8,   # age drives upside premium significantly
}

# typical ranges for each stat — used to normalize differences
# so a 5 point PPG gap doesn't dominate a 5 year age gap
STAT_RANGES = {
    "pts":        35.0,
    "reb":        15.0,
    "ast":        12.0,
    "net_rating": 20.0,
    "ts_pct":     0.25,
    "player_age": 15.0,
}


def _compute_similarity(target: dict, trade_row: pd.Series) -> float:
    """
    How similar is a target player to a historical trade's main player?

    Uses weighted normalized distance:
    - normalize each feature difference by its typical range
      (so PPG and AGE are on comparable scales)
    - multiply by feature weight (net_rating matters more than rebounds)
    - sum everything up — lower total = more similar

    Returns a distance score: 0 = identical, higher = more different
    """
    total_distance = 0.0
    total_weight = 0.0

    for feature, weight in SIMILARITY_FEATURES.items():
        target_val = target.get(feature)
        trade_val = trade_row.get(feature)

        # Skip unavailable features. Missing NET_RATING must not be converted
        # to 0.0 because unknown impact is not the same as average impact.
        if target_val is None or pd.isna(target_val) or pd.isna(trade_val):
            continue

        # normalize: divide raw difference by typical range for this stat
        # example: 5 PPG difference → 5/35 = 0.14
        #          5 year age difference → 5/15 = 0.33
        # now they're on comparable scales
        raw_diff = abs(float(target_val) - float(trade_val))
        normalized_diff = raw_diff / STAT_RANGES.get(feature, 1.0)

        # multiply by weight — features with higher weight
        # contribute more to the total distance
        total_distance += normalized_diff * weight
        total_weight += weight

    if total_weight == 0:
        return float("inf")  # no features to compare — no similarity

    # return average weighted distance
    return total_distance / total_weight


def find_comparable_trades(
    target_stats: dict,
    trades_df: pd.DataFrame,
    n: int = 5
) -> pd.DataFrame:
    """
    Find the n most similar historical trades to a target player.

    target_stats: dict with keys matching SIMILARITY_FEATURES
                  e.g. {"pts": 25.3, "reb": 7.2, "ast": 6.1,
                        "net_rating": 4.2, "ts_pct": 0.591, "player_age": 27}

    Returns a DataFrame of the n most comparable trades, sorted by similarity.
    """
    trades = trades_df.copy()

    # compute similarity score for each historical trade
    trades["similarity_score"] = trades.apply(
        lambda row: _compute_similarity(target_stats, row),
        axis=1
        # axis=1 = apply function to each ROW
        # row is a Series, row.get("pts") gets that row's pts value
    )

    # sort by similarity — lower distance = more similar = better match
    comparable = (
        trades
        .sort_values("similarity_score", ascending=True)
        .head(n)
        .reset_index(drop=True)
    )

    return comparable


# ── AI Prompt Building ────────────────────────────────────────────────────────

def format_comparables_prompt(
    player_name: str,
    player_stats: dict,
    comparable_trades: pd.DataFrame,
    player_tier: str,
    player_trade_score: float,
    player_production_score: float
) -> str:
    """
    Build the AI prompt for trade evaluation.

    KEY DESIGN DECISION:
    We don't ask the AI to compute a value from scratch.
    We give it real precedents and ask it to REASON from them.
    This produces much more grounded, defensible answers.

    The prompt structure:
    1. Target player's stats and tier
    2. 5 most comparable historical trades (what teams actually paid)
    3. Ask AI to estimate value based on those precedents
    4. Ask for nuance: what factors push the price up or down?
    """

    # format target player section
    pts        = player_stats.get("pts", "N/A")
    reb        = player_stats.get("reb", "N/A")
    ast        = player_stats.get("ast", "N/A")
    net_rating = player_stats.get("net_rating")
    ts_pct     = player_stats.get("ts_pct", "N/A")
    age        = player_stats.get("player_age", "N/A")
    season     = player_stats.get("season", "N/A")

    # format each comparable trade as a readable summary
    comp_lines = []
    for _, trade in comparable_trades.iterrows():
        # build the assets string
        assets_parts = []

        picks = int(trade.get("first_round_picks", 0))
        seconds = int(trade.get("second_round_picks", 0))
        players = trade.get("notable_players_paid", "")
        contract = trade.get("contract_situation", "")
        situation = trade.get("acquiring_situation", "")

        if picks > 0:
            assets_parts.append(f"{picks} first round pick{'s' if picks > 1 else ''}")
        if seconds > 0:
            assets_parts.append(f"{seconds} second round pick{'s' if seconds > 1 else ''}")
        if players and not pd.isna(players):
            assets_parts.append(f"players: {players}")

        assets_str = " + ".join(assets_parts) if assets_parts else "minimal assets"

        # similarity label for context
        sim_score = trade.get("similarity_score", 1.0)
        if sim_score < 0.15:   similarity_label = "very similar"
        elif sim_score < 0.30: similarity_label = "similar"
        else:                  similarity_label = "somewhat similar"

        comp_lines.append(
            f"  • {trade['main_player']} ({trade['season']}, age {trade['player_age']}) "
            f"— {trade['pts']} PPG, {trade['reb']} RPG, {trade['ast']} APG, "
            f"{trade['net_rating']:+.1f} NET_RATING — "
            f"Cost: {assets_str} — "
            f"Situation: {contract} contract, {situation} team — "
            f"Context: {trade.get('context', 'N/A')[:80]} — "
            f"({similarity_label} match)"
        )

    comparables_block = "\n".join(comp_lines)

    if net_rating is None or pd.isna(net_rating):
        impact_text = "NET_RATING unavailable; similarity excludes it"
    else:
        target_net_rating = float(net_rating)
        impact_text = f"NET_RATING: {target_net_rating:+.1f}"

    return f"""You are an NBA front office analyst with deep knowledge of the trade market.

TARGET PLAYER TO EVALUATE:
Name: {player_name}
Season: {season} | Age: {age}
Stats: {pts} PPG, {reb} RPG, {ast} APG | {impact_text} | TS%: {ts_pct:.1%}
Production tier: {player_tier} (production {player_production_score}/100) | Trade score: {player_trade_score}/100 (includes age, availability, trend, draft pedigree)

COMPARABLE HISTORICAL TRADES (what teams actually paid for similar players):
{comparables_block}

Based on these real trade precedents, answer the following in 5-6 sentences:

1. TRADE VALUE: What would this player realistically cost in today's market?
   Give a specific asset range (e.g., "1-2 first round picks + a quality starter")
   grounded in the comparable trades above.

2. MARKET FACTORS: What specific factors about this player push their price
   UP or DOWN compared to the comparable trades? Consider age, contract,
   efficiency, and team leverage.

3. IDEAL TRADE PARTNER: What type of team should pursue this player
   (contender/rebuilding/etc.) and why does this player fit their timeline?

4. RISK: Name one specific concern a front office should have before trading for them.

Be analytical and specific. Reference the actual comparable trades by player name.
Do not pad with generic basketball analysis."""


# ── Full Evaluation Pipeline ──────────────────────────────────────────────────

def extract_player_stats_for_comparison(
    df: pd.DataFrame,
    player_name: str,
    season: str | None = None
) -> dict:
    """
    Pull a player's stats from the main dataframe and format them
    for use in the similarity search.

    This connects the trade evaluator to the existing nba_api data —
    we don't store stats separately, we pull from what we already have.
    """
    player_rows = df[df["PLAYER_NAME"] == player_name]

    if player_rows.empty:
        raise ValueError(f"'{player_name}' not found in dataset")

    if season:
        season_rows = player_rows[player_rows["SEASON"] == season]
        if not season_rows.empty:
            player_rows = season_rows

    # use most recent season if multiple
    if "SEASON" in player_rows.columns:
        player_rows = player_rows.sort_values("SEASON").tail(1)

    row = player_rows.iloc[0]
    gp_value = row.get("GP", 1)
    gp = float(gp_value) if pd.notna(gp_value) and gp_value != 0 else 1.0

    # The checked-in CSV stores totals, while fetch_data.py produces PerGame
    # counting stats. Detect the dataset shape so a future advanced-stat
    # refresh does not divide already-per-game values by GP a second time.
    totals_source = pd.to_numeric(df["PTS"], errors="coerce").quantile(0.95) > 100

    def per_game(column: str) -> float:
        value = row.get(column, 0)
        numeric_value = float(value) if pd.notna(value) else 0.0
        return numeric_value / gp if totals_source else numeric_value

    net_rating_value = row.get("NET_RATING")

    return {
        "pts":         per_game("PTS"),
        "reb":         per_game("REB"),
        "ast":         per_game("AST"),
        "net_rating":  float(net_rating_value) if pd.notna(net_rating_value) else None,
        "ts_pct":      float(row.get("TS_PCT", 0)) if pd.notna(row.get("TS_PCT")) else 0.0,
        "player_age":  float(row.get("AGE", 25)),
        "season":      str(row.get("SEASON", "Unknown")),
    }


def get_trade_evaluation(
    player_name: str,
    player_stats: dict,
    player_tier: str,
    player_trade_score: float,
    player_production_score: float,
    trades_df: pd.DataFrame,
    n_comparables: int = 5
) -> tuple[pd.DataFrame, str]:
    """
    Full pipeline: find comparables + build prompt.
    Returns (comparable_trades_df, prompt_string).

    Separated from the actual API call so we can display
    the comparable trades in the UI even before the AI runs.
    """
    comparable_trades = find_comparable_trades(player_stats, trades_df, n=n_comparables)

    prompt = format_comparables_prompt(
        player_name=player_name,
        player_stats=player_stats,
        comparable_trades=comparable_trades,
        player_tier=player_tier,
        player_trade_score=player_trade_score,
        player_production_score=player_production_score,
    )

    return comparable_trades, prompt
