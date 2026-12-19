"""Import the tables the model uses from the big NBA database export
(a ~6 GB zip of CSVs, mostly Basketball-Reference and EPM data). Reads
straight from the zip; only small, NBA.com-ID-keyed files are written:

    data/processed/player_id_map.csv   Basketball-Reference ID -> NBA.com PLAYER_ID
    data/processed/salaries.csv        PLAYER_ID, SEASON, SALARY (1996-97 through the current season)
    data/processed/contracts.csv       current deals: salary per future season + options
    data/processed/honors.csv          All-NBA / All-Defensive teams, DPOY + MVP voting
    data/processed/epm.csv             EPM (offense / defense / total), 2001-02 on
    data/processed/playoff_stats.csv   per-game playoff stats per season, 1996-97 on

    python src/scripts/import_archive.py "C:/Users/you/Downloads/archive (1).zip"
"""
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "processed"
STATS = OUT / "player_stats_clean.csv"
FIRST_SEASON = 1997  # season end year of 1996-97, where our stats start


def season_label(end_year) -> str:
    """2025 -> '2024-25'"""
    y = int(end_year)
    return f"{y - 1}-{y % 100:02d}"


def name_key(name) -> str:
    """'Nikola Jokić' / 'Nikola Jokic' / 'Jaren Jackson Jr.' -> comparable key."""
    n = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    n = re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", n)
    return re.sub(r"[^a-z]", "", n)


class Archive:
    def __init__(self, path: Path):
        self.zip = zipfile.ZipFile(path)
        self.names = {Path(n).name: n for n in self.zip.namelist()}

    def read(self, table: str, **kw) -> pd.DataFrame:
        with self.zip.open(self.names[f"public.{table}.csv"]) as f:
            return pd.read_csv(f, low_memory=False, **kw)


class IdMatcher:
    """Basketball-Reference IDs and names -> our NBA.com PLAYER_ID."""

    def __init__(self, stats: pd.DataFrame, epm: pd.DataFrame):
        pairs = epm[["br_player_id", "nba_player_id"]].dropna().drop_duplicates("br_player_id")
        self.br = dict(zip(pairs["br_player_id"], pairs["nba_player_id"].astype(int)))
        s = stats.assign(key=stats["PLAYER_NAME"].map(name_key))
        # name + season -> id, only where that name is unique that season
        by_season = s.groupby(["key", "SEASON"])["PLAYER_ID"].unique()
        self.by_season = {k: int(v[0]) for k, v in by_season.items() if len(v) == 1}
        # name -> id, only where the name belongs to one player ever
        by_name = s.groupby("key")["PLAYER_ID"].unique()
        self.by_name = {k: int(v[0]) for k, v in by_name.items() if len(v) == 1}

    def match(self, br_id=None, name=None, season=None):
        if br_id is not None and br_id in self.br:
            return self.br[br_id]
        key = name_key(name) if name is not None else None
        if key and season and (key, season) in self.by_season:
            pid = self.by_season[(key, season)]
        elif key and key in self.by_name:
            pid = self.by_name[key]
        else:
            return None
        if br_id is not None:
            self.br[br_id] = pid  # remember it for later tables
        return pid

    def apply(self, df, br_col=None, name_col=None, season_col=None) -> pd.Series:
        return pd.Series(
            [
                self.match(
                    r.get(br_col) if br_col else None,
                    r.get(name_col) if name_col else None,
                    r.get(season_col) if season_col else None,
                )
                for r in df.to_dict(orient="records")
            ],
            index=df.index,
            dtype="Int64",
        )


def report(label: str, ids: pd.Series):
    print(f"  {label}: matched {ids.notna().sum()} of {len(ids)} ({ids.notna().mean():.1%})")


def main(zip_path: Path):
    arc = Archive(zip_path)
    stats = pd.read_csv(STATS, usecols=["PLAYER_ID", "PLAYER_NAME", "SEASON", "GP", "PTS"])

    print("EPM…")
    epm = arc.read("player_epm")
    ids = IdMatcher(stats, epm)
    epm = epm[epm["season"] >= FIRST_SEASON].copy()
    epm["SEASON"] = epm["season"].map(season_label)
    # several snapshots per season: keep each player's last one
    epm = epm.sort_values("game_dt").groupby(["br_player_id", "SEASON"]).tail(1)
    epm["PLAYER_ID"] = ids.apply(epm, "br_player_id", "player_name", "SEASON")
    report("EPM", epm["PLAYER_ID"])
    (
        epm.dropna(subset=["PLAYER_ID"])
        .rename(columns={"epm_off": "EPM_OFF", "epm_def": "EPM_DEF", "epm_tot": "EPM"})
        [["PLAYER_ID", "SEASON", "EPM_OFF", "EPM_DEF", "EPM"]]
        .round(2)
        .to_csv(OUT / "epm.csv", index=False)
    )

    print("Salaries…")
    sal = arc.read("player_salaries_historical")
    sal = sal[sal["season"] >= FIRST_SEASON].copy()
    sal["SEASON"] = sal["season"].map(season_label)
    sal["PLAYER_ID"] = ids.apply(sal, None, "player_name", "SEASON")
    report("salaries", sal["PLAYER_ID"])
    # a player traded mid-season shows up once per team with the same contract: keep the largest
    salaries = (
        sal.dropna(subset=["PLAYER_ID"])
        .groupby(["PLAYER_ID", "SEASON"], as_index=False)["salary"].max()
        .rename(columns={"salary": "SALARY"})
    )

    print("Contracts…")
    league = arc.read("player_contracts_league")
    teams = arc.read("player_contracts")
    teams = teams[teams["is_two_way"].astype(str) != "t"]
    con = pd.concat([league, teams[[c for c in league.columns if c in teams.columns]]])
    con = con.drop_duplicates("player_id", keep="first")  # league-wide table wins
    con["PLAYER_ID"] = ids.apply(con, "player_id", "player_name", "season")
    report("contracts", con["PLAYER_ID"])
    years = [c for c in con.columns if c.startswith("salary_")]
    opts = [c for c in con.columns if c.startswith("opt_")]
    rename = {c: "SALARY_" + c[len("salary_"):] for c in years} | {c: "OPTION_" + c[len("opt_"):] for c in opts}
    (
        con.dropna(subset=["PLAYER_ID"])
        .rename(columns=rename | {"season": "SEASON", "guaranteed": "GUARANTEED"})
        [["PLAYER_ID", "SEASON", *rename.values(), "GUARANTEED"]]
        .to_csv(OUT / "contracts.csv", index=False)
    )
    # the contracts table is the only source for the current season's salary
    current = con.dropna(subset=["PLAYER_ID", years[0]])
    current = pd.DataFrame({
        "PLAYER_ID": current["PLAYER_ID"],
        "SEASON": current["season"],
        "SALARY": current[years[0]].astype("int64"),
    })
    salaries = pd.concat([salaries, current]).drop_duplicates(["PLAYER_ID", "SEASON"], keep="first")
    salaries.sort_values(["SEASON", "PLAYER_ID"]).to_csv(OUT / "salaries.csv", index=False)

    print("Honors…")
    teams_ = arc.read("end_of_season_teams")
    teams_ = teams_[(teams_["season"] >= FIRST_SEASON) & (teams_["lg"].str.upper() == "NBA")].copy()
    kind = teams_["type"].str.lower().str.replace("-", "_")
    slot = teams_["number_tm"].astype(str).str[0]  # '1st' / '1T' (tie) -> '1'
    teams_["AWARD"] = None
    teams_.loc[(kind == "all_nba") & slot.isin(["1", "2", "3"]), "AWARD"] = "ALL_NBA_" + slot
    teams_.loc[(kind == "all_defense") & slot.isin(["1", "2"]), "AWARD"] = "ALL_DEF_" + slot
    teams_ = teams_.dropna(subset=["AWARD"])
    teams_["SEASON"] = teams_["season"].map(season_label)
    teams_["SHARE"] = 1.0

    votes = arc.read("player_award_shares")
    votes = votes[(votes["season"] >= FIRST_SEASON) & votes["award"].isin(["nba dpoy", "nba mvp"])].copy()
    votes["SEASON"] = votes["season"].map(season_label)
    won = votes["winner"].astype(str) == "t"
    prefix = votes["award"].map({"nba dpoy": "DPOY", "nba mvp": "MVP"})
    votes["AWARD"] = prefix.where(won, prefix + "_VOTES")  # winner, or just received votes
    votes["SHARE"] = votes["share"]

    honors = pd.concat([
        teams_[["player_id", "player", "SEASON", "AWARD", "SHARE"]],
        votes[["player_id", "player", "SEASON", "AWARD", "SHARE"]],
    ])
    honors["PLAYER_ID"] = ids.apply(honors, "player_id", "player", "SEASON")
    report("honors", honors["PLAYER_ID"])
    (
        honors.dropna(subset=["PLAYER_ID"])
        .drop_duplicates(["PLAYER_ID", "SEASON", "AWARD"])  # the export lists most teams twice
        [["PLAYER_ID", "SEASON", "AWARD", "SHARE"]]
        .sort_values(["SEASON", "AWARD"])
        .to_csv(OUT / "honors.csv", index=False)
    )

    print("Playoffs…")
    po = arc.read("player_playoffs_series")
    po = po[(po["lg"] == "NBA") & po["season_end"].between(FIRST_SEASON, 2030)].copy()
    po["SEASON"] = po["season_end"].map(season_label)
    po["MIN_TOT"] = po["mp_per_g"] * po["games"]
    totals = po.groupby(["player_id", "SEASON"], as_index=False)[
        ["games", "MIN_TOT", "pts", "trb", "ast", "stl", "blk", "tov", "fga", "fta"]
    ].sum()
    g = totals["games"].where(totals["games"] > 0)
    playoffs = pd.DataFrame({
        "player_id": totals["player_id"],
        "SEASON": totals["SEASON"],
        "GP": totals["games"],
        "MIN": totals["MIN_TOT"] / g,
        "PTS": totals["pts"] / g,
        "REB": totals["trb"] / g,
        "AST": totals["ast"] / g,
        "STL": totals["stl"] / g,
        "BLK": totals["blk"] / g,
        "TOV": totals["tov"] / g,
        "TS_PCT": totals["pts"] / (2 * (totals["fga"] + 0.44 * totals["fta"])).where(lambda x: x > 0),
    })
    playoffs["PLAYER_ID"] = ids.apply(playoffs, "player_id", None, "SEASON")
    report("playoffs", playoffs["PLAYER_ID"])
    (
        playoffs.dropna(subset=["PLAYER_ID"])
        .drop(columns="player_id")
        [["PLAYER_ID", "SEASON", "GP", "MIN", "PTS", "REB", "AST", "STL", "BLK", "TOV", "TS_PCT"]]
        .round(3)
        .to_csv(OUT / "playoff_stats.csv", index=False)
    )

    pd.DataFrame(sorted(ids.br.items()), columns=["BR_ID", "PLAYER_ID"]).to_csv(
        OUT / "player_id_map.csv", index=False
    )
    print(f"\nWrote salaries, contracts, honors, epm, playoff_stats and player_id_map to {OUT}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
