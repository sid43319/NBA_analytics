"""
Current NBA rosters and how each player got there, from NBA.com.

    python src/scripts/fetch_rosters.py [season, default 2026-27]

Writes data/processed/rosters.csv: PLAYER_ID, PLAYER_NAME, TEAM (now),
MOVE_TYPE / MOVE_DATE (the trade or signing that brought him to that team
since the last season ended), AS_OF. Values and stats are not touched;
the site only uses this to show where players are today. Re-run any time.
Run it on your own computer: NBA.com blocks most cloud servers.
"""

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from nba_api.stats.endpoints import playerindex
from nba_api.stats.library.http import STATS_HEADERS

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "processed" / "rosters.csv"
MOVES_URL = "https://stats.nba.com/js/data/playermovement/NBA_Player_Movement.json"
MOVE_TYPES = {"Trade": "trade", "Signing": "signing", "AwardOnWaivers": "waivers"}


def main() -> None:
    season = sys.argv[1] if len(sys.argv) > 1 else "2026-27"
    since = f"{season[:4]}-06-01"
    players = playerindex.PlayerIndex(season=season, timeout=40).get_data_frames()[0]
    players = players[players["TEAM_ABBREVIATION"].fillna("") != ""]

    r = requests.get(MOVES_URL, timeout=40, headers={
        "User-Agent": STATS_HEADERS["User-Agent"], "Referer": "https://www.nba.com/"})
    r.raise_for_status()
    moves = pd.DataFrame(r.json()["NBA_Player_Movement"]["rows"])
    moves = moves[(moves["TRANSACTION_DATE"] >= since) & moves["Transaction_Type"].isin(MOVE_TYPES)]
    # TEAM_ID is the team that received the player. Take the first move of his
    # current stint there, so an extension signed after a trade stays a trade.
    moves = moves.sort_values("TRANSACTION_DATE", kind="stable")
    stint = moves.groupby("PLAYER_ID")["TEAM_ID"].transform(lambda t: (t != t.shift()).cumsum())
    last = moves[stint == stint.groupby(moves["PLAYER_ID"]).transform("max")]
    last = last.drop_duplicates("PLAYER_ID", keep="first")
    last = last.astype({"PLAYER_ID": "int64", "TEAM_ID": "int64"}).set_index(["PLAYER_ID", "TEAM_ID"])

    keys = pd.MultiIndex.from_arrays([players["PERSON_ID"].astype("int64"), players["TEAM_ID"].astype("int64")])
    out = pd.DataFrame({
        "PLAYER_ID": players["PERSON_ID"].to_numpy(),
        "PLAYER_NAME": (players["PLAYER_FIRST_NAME"] + " " + players["PLAYER_LAST_NAME"]).str.strip().to_numpy(),
        "TEAM": players["TEAM_ABBREVIATION"].to_numpy(),
        "MOVE_TYPE": last["Transaction_Type"].map(MOVE_TYPES).reindex(keys).to_numpy(),
        "MOVE_DATE": last["TRANSACTION_DATE"].str[:10].reindex(keys).to_numpy(),
        "AS_OF": date.today().isoformat(),
    })
    out.sort_values(["TEAM", "PLAYER_NAME"]).to_csv(OUT, index=False)
    print(f"{len(out)} players on {out['TEAM'].nunique()} teams; {out['MOVE_TYPE'].notna().sum()} arrived since {since}")


if __name__ == "__main__":
    main()
