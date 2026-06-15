from pathlib import Path
import pandas as pd
import time
from nba_api.stats.endpoints import leaguedashplayerstats

# Project root path, inferred from this script's file location.
PROJECT_ROOT = Path(__file__).parent.parent.parent

# Path to the output CSV that stores raw season player stats.
OUTPUT_PATH = PROJECT_ROOT / "data" / "raw" / "player_stats_all_seasons.csv"

# List of NBA seasons to retrieve from the stats API.
SEASONS = [
    "1996-97", "1997-98", "1998-99", "1999-00",
    "2000-01", "2001-02", "2002-03", "2003-04", "2004-05",
    "2005-06", "2006-07", "2007-08", "2008-09", "2009-10",
    "2010-11", "2011-12", "2012-13", "2013-14", "2014-15",
    "2015-16", "2016-17", "2017-18", "2018-19", "2019-20",
    "2020-21", "2021-22", "2022-23", "2023-24", "2024-25",
    "2025-26"
]


def fetch_season(season: str) -> pd.DataFrame:
    """
    Fetch both traditional and advanced stats for one season,
    then merge them into a single DataFrame by player.

    Traditional stats come from the "Base" measure type and include
    counting statistics like points, rebounds, and assists.
    Advanced stats come from the "Advanced" measure type and include
    efficiency metrics like NET_RATING and USG_PCT.
    """

    # Fetch the traditional stats for the requested season.
    trad_endpoint = leaguedashplayerstats.LeagueDashPlayerStats(
        season=season,
        season_type_all_star="Regular Season",
        measure_type_detailed_defense="Base",
        per_mode_detailed="PerGame",
        timeout=30
    )
    trad_df = trad_endpoint.get_data_frames()[0]

    # Record the season so the combined dataset can be grouped later.
    trad_df["SEASON"] = season

    # Wait briefly to avoid hitting the API too quickly.
    time.sleep(0.6)

    # Fetch the advanced stats for the same season.
    adv_endpoint = leaguedashplayerstats.LeagueDashPlayerStats(
        season=season,
        season_type_all_star="Regular Season",
        measure_type_detailed_defense="Advanced",
        per_mode_detailed="PerGame",
        timeout=30
    )
    adv_df = adv_endpoint.get_data_frames()[0]

    # Columns to keep from the advanced dataset. Some older seasons may not
    # include all of these columns, so we will filter them below.
    adv_cols = [
        "PLAYER_ID",
        "NET_RATING",
        "OFF_RATING",
        "DEF_RATING",
        "USG_PCT",
        "PIE",
        "AST_PCT",
        "REB_PCT",
        "TS_PCT",  # true shooting percentage, more useful than raw FG%.
    ]

    existing_adv_cols = [c for c in adv_cols if c in adv_df.columns]
    if "NET_RATING" not in existing_adv_cols:
        raise ValueError(
            f"Advanced response for {season} did not include NET_RATING. "
            "Refusing to save an incomplete advanced-stat season."
        )
    adv_df = adv_df[existing_adv_cols]

    # Merge the traditional and advanced stats using PLAYER_ID as the key.
    merged = trad_df.merge(
        adv_df,
        on="PLAYER_ID",
        how="left",
        suffixes=("", "_adv")
    )

    # Return the merged result. Players without advanced stats will still be
    # retained, with NaN values for the missing advanced metrics.
    return merged


def main():
    # Store the data fetched for every season.
    all_seasons = []

    # Keep track of any seasons that fail during fetching.
    failed = []

    for i, season in enumerate(SEASONS):
        print(f"[{i+1}/{len(SEASONS)}] Fetching {season}...", end=" ")

        try:
            df = fetch_season(season)
            all_seasons.append(df)
            print(f"✓ {len(df)} players, {len(df.columns)} columns")
        except Exception as e:
            # Record failures and continue with the next season.
            print(f"✗ Failed: {e}")
            failed.append(season)

        # Pause between seasons to avoid API throttling.
        time.sleep(0.8)

    if not all_seasons:
        # Nothing succeeded, so there is no DataFrame to write.
        print("\nNo data fetched — check your internet connection")
        return

    print(f"\n{'='*40}")
    if failed:
        print(f"Failed seasons: {failed}")
        print("Raw dataset was not replaced because the refresh was incomplete.")
        return

    combined = pd.concat(all_seasons, ignore_index=True)
    print(f"Total rows:    {len(combined)}")
    print(f"Total seasons: {combined['SEASON'].nunique()}")
    print(f"Columns:       {len(combined.columns)}")

    # Ensure the directory exists before attempting to write the CSV file.
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(OUTPUT_PATH, index=False)
    print(f"\nSaved to: {OUTPUT_PATH.resolve()}")
    print("\nAll columns available:")
    print(combined.columns.tolist())


if __name__ == "__main__":
    main()
