from pathlib import Path
import pandas as pd

# Project root, inferred from this script's location.
PROJECT_ROOT = Path(__file__).parent.parent.parent

# Raw data source produced by fetch_data.py.
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "player_stats_all_seasons.csv"

# Destination for the cleaned, filtered dataset.
PROCESSED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "player_stats_clean.csv"

# Columns we want to keep in the cleaned dataset.
# If a column does not exist in older raw data, it will be skipped.
DESIRED_COLUMNS = [
    # ── Identity ──────────────────────────────────────────────────────────────
    "PLAYER_ID",
    "PLAYER_NAME",
    "TEAM_ABBREVIATION",
    "SEASON",
    "AGE",

    # ── Volume stats ──────────────────────────────────────────────────────────
    "GP",
    "MIN",
    "PTS",
    "REB",
    "AST",
    "STL",
    "BLK",
    "TOV",

    # ── Shooting ──────────────────────────────────────────────────────────────
    "FGM", "FGA", "FG_PCT",
    "FG3M", "FG3A", "FG3_PCT",
    "FTM", "FTA", "FT_PCT",

    # ── Team context ──────────────────────────────────────────────────────────
    "PLUS_MINUS",           # raw +/- per game — noisy but directionally useful
    "W",                    # team wins this season

    # ── Advanced stats (from the new fetch) ───────────────────────────────────
    # These are the "Nash fix" stats — they tell us IMPACT, not just counting
    "NET_RATING",           # most important — were they making their team better?
    "OFF_RATING",           # offensive efficiency per 100 possessions
    "DEF_RATING",           # defensive efficiency per 100 possessions (lower = better)
    "USG_PCT",              # usage rate — what % of possessions they use
    "PIE",                  # Player Impact Estimate — NBA's catch-all
    "AST_PCT",              # % of teammate FGs they assisted — raw AST undercounts playmakers
    "REB_PCT",              # rebound rate — adjusts for minutes/pace
    "TS_PCT",               # true shooting % — better than FG_PCT
]

MIN_GAMES = 10


def main():
    # Load the raw season-level player stats and clean them.
    print("Reading:", RAW_DATA_PATH.resolve())

    if not RAW_DATA_PATH.exists():
        print("Raw file not found — run fetch_data.py first")
        return

    df = pd.read_csv(RAW_DATA_PATH)
    print(f"Raw shape: {df.shape}")
    print(f"Raw columns: {df.columns.tolist()}")

    # Keep only the desired columns that are available in this raw dataset.
    existing = [c for c in DESIRED_COLUMNS if c in df.columns]
    missing  = [c for c in DESIRED_COLUMNS if c not in df.columns]

    print(f"\nKeeping {len(existing)} columns")
    if missing:
        print(f"Not found (older seasons may lack these): {missing}")

    df = df[existing].copy()

    # Filter out players with too few games to be meaningful.
    before = len(df)
    if "GP" in df.columns:
        df = df[df["GP"] >= MIN_GAMES]
    print(f"Removed {before - len(df)} rows with < {MIN_GAMES} GP")

    # drop rows missing key stats
    key_cols = [c for c in ["PTS", "REB", "AST"] if c in df.columns]
    df = df.dropna(subset=key_cols)

    # Drop rows with missing core statistics after filtering.
    key_cols = [c for c in ["PTS", "REB", "AST"] if c in df.columns]
    df = df.dropna(subset=key_cols)

    # Convert DEF_RATING so higher values mean better defense.
    # The original DEF_RATING is lower-is-better, which conflicts with
    # models that expect larger numbers to represent stronger performance.
    if "DEF_RATING" in df.columns:
        df["DEF_RATING_INV"] = df["DEF_RATING"].max() - df["DEF_RATING"]
        df = df.drop(columns=["DEF_RATING"])
        df = df.rename(columns={"DEF_RATING_INV": "DEF_RATING"})

    # Use categorical dtype for text columns to reduce memory usage.
    for col in ["PLAYER_NAME", "TEAM_ABBREVIATION", "SEASON"]:
        if col in df.columns:
            df[col] = df[col].astype("category")

    # Sort by player and season for a clean output order.
    if {"PLAYER_NAME", "SEASON"}.issubset(df.columns):
        df = df.sort_values(["PLAYER_NAME", "SEASON"]).reset_index(drop=True)

    # Save the cleaned dataset to the processed data folder.
    PROCESSED_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED_DATA_PATH, index=False)

    print(f"\nCleaned shape: {df.shape}")
    print(f"Seasons: {sorted(df['SEASON'].unique().tolist())}")
    print(f"Players: {df['PLAYER_NAME'].nunique()} unique")
    print(f"\nFinal columns: {df.columns.tolist()}")
    print(f"Saved to: {PROCESSED_DATA_PATH.resolve()}")


if __name__ == "__main__":
    main()