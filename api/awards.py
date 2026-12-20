"""
Official player awards from NBA.com (nba_api PlayerAwards endpoint).

Used only for display and for the AI summary's context. Awards do not feed
the trade value model. Each player's awards are cached on disk for a week.
"""

from __future__ import annotations

import csv
import json
import os
import threading
import time
from pathlib import Path

CACHE_FILE = Path(__file__).resolve().parent / ".cache" / "awards.json"
CACHE_TTL = 7 * 24 * 3600
_lock = threading.Lock()

# NBA.com often blocks cloud servers. After a failed fetch, stop trying for
# a while and use the honors we already have (data/processed/honors.csv:
# All-NBA, All-Defensive, MVP, DPOY) instead of making every page wait.
FETCH_TIMEOUT = int(os.environ.get("NBA_AWARDS_TIMEOUT", "30"))
RETRY_AFTER = 3600
_blocked_until = 0.0
HONORS_FILE = Path(__file__).resolve().parent.parent / "data" / "processed" / "honors.csv"
HONORS_DESC = {
    "MVP": ("NBA Most Valuable Player", None),
    "DPOY": ("NBA Defensive Player of the Year", None),
    "ALL_NBA_1": ("All-NBA", "1"), "ALL_NBA_2": ("All-NBA", "2"), "ALL_NBA_3": ("All-NBA", "3"),
    "ALL_DEF_1": ("All-Defensive Team", "1"), "ALL_DEF_2": ("All-Defensive Team", "2"),
}
_honors: dict[str, list[dict]] | None = None

# description -> (short label, category). Order of this dict sets display order.
# "major" awards get badges; "minor" ones (weekly/monthly) are only counted.
AWARDS = {
    "NBA Champion": ("NBA Champion", "major"),
    "NBA Most Valuable Player": ("MVP", "major"),
    "NBA Finals Most Valuable Player": ("Finals MVP", "major"),
    "NBA Defensive Player of the Year": ("Defensive Player of the Year", "major"),
    "NBA Rookie of the Year": ("Rookie of the Year", "major"),
    "NBA Sixth Man of the Year": ("Sixth Man of the Year", "major"),
    "NBA Most Improved Player": ("Most Improved Player", "major"),
    "NBA Clutch Player of the Year": ("Clutch Player of the Year", "major"),
    "All-NBA": ("All-NBA", "major"),
    "All-Defensive Team": ("All-Defensive", "major"),
    "NBA All-Star": ("All-Star", "major"),
    "NBA All-Star Most Valuable Player": ("All-Star Game MVP", "major"),
    "Western Conference Finals Most Valuable Player": ("West Finals MVP", "major"),
    "Eastern Conference Finals Most Valuable Player": ("East Finals MVP", "major"),
    "NBA Cup Most Valuable Player": ("NBA Cup MVP", "major"),
    "NBA Cup All-Tournament Team": ("NBA Cup All-Tournament", "major"),
    "All-Rookie Team": ("All-Rookie", "major"),
    "Olympic Gold Medal": ("Olympic Gold", "major"),
    "Olympic Silver Medal": ("Olympic Silver", "major"),
    "Olympic Bronze Medal": ("Olympic Bronze", "major"),
    "NBA Player of the Month": ("Player of the Month", "minor"),
    "NBA Player of the Week": ("Player of the Week", "minor"),
    "NBA Rookie of the Month": ("Rookie of the Month", "minor"),
}
ORDER = list(AWARDS)
ORDINAL = {"1": "1st", "2": "2nd", "3": "3rd"}
HEADLINE = {"NBA Champion", "MVP", "Finals MVP"}


def _label(desc: str, team_number) -> str:
    label = AWARDS[desc][0]
    num = str(team_number).strip() if team_number is not None else ""
    if label in ("All-NBA", "All-Defensive", "All-Rookie") and num in ORDINAL:
        return f"{label} {ORDINAL[num]} Team"
    return label


def _fetch(player_id: int) -> list[dict]:
    from nba_api.stats.endpoints import playerawards

    df = playerawards.PlayerAwards(player_id=player_id, timeout=FETCH_TIMEOUT).get_data_frames()[0]
    out = []
    for rec in df.to_dict(orient="records"):
        desc = str(rec.get("DESCRIPTION") or "")
        if desc not in AWARDS:
            continue  # sponsor/legacy awards (IBM Award, Sporting News, ...) are skipped
        team_number = rec.get("ALL_NBA_TEAM_NUMBER")
        if isinstance(team_number, float):
            team_number = None if team_number != team_number else str(int(team_number))
        out.append({"desc": desc, "season": str(rec.get("SEASON") or ""), "team_number": team_number})
    return out


def _from_honors(player_id: int) -> list[dict]:
    """Fallback awards from honors.csv, in the same shape _fetch returns."""
    global _honors
    if _honors is None:
        _honors = {}
        if HONORS_FILE.exists():
            with HONORS_FILE.open(encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    if row["AWARD"] in HONORS_DESC:
                        desc, num = HONORS_DESC[row["AWARD"]]
                        _honors.setdefault(row["PLAYER_ID"], []).append(
                            {"desc": desc, "season": row["SEASON"], "team_number": num}
                        )
    return _honors.get(str(player_id), [])


def _load() -> dict:
    if CACHE_FILE.exists():
        try:
            return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def get_awards(player_id: int) -> dict:
    """Awards grouped by season and summarized for the whole career.

    Returns {"available": False, ...} if NBA.com can't be reached, so pages
    still render without awards.
    """
    key = str(player_id)
    cache = _load()
    entry = cache.get(key)
    global _blocked_until
    if not entry or time.time() - entry.get("fetched", 0) > CACHE_TTL:
        try:
            if time.time() < _blocked_until:
                raise RuntimeError("NBA.com recently unreachable")
            raw = _fetch(player_id)
        except Exception:
            _blocked_until = max(_blocked_until, time.time() + RETRY_AFTER)
            if entry:
                raw = entry["raw"]  # stale is better than nothing
            else:
                raw = _from_honors(player_id)
                if not raw:
                    return {"available": False, "by_season": {}, "career": [], "minor": []}
        else:
            with _lock:
                cache = _load()
                cache[key] = {"fetched": time.time(), "raw": raw}
                CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
                CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    else:
        raw = entry["raw"]

    by_season: dict[str, list[str]] = {}
    career: dict[str, dict] = {}
    minor: dict[str, int] = {}

    for a in sorted(raw, key=lambda a: (ORDER.index(a["desc"]), a["season"])):
        label = _label(a["desc"], a["team_number"])
        if AWARDS[a["desc"]][1] == "minor":
            minor[label] = minor.get(label, 0) + 1
            continue
        season_list = by_season.setdefault(a["season"], [])
        if label not in season_list:
            season_list.append(label)
        c = career.setdefault(label, {"label": label, "count": 0, "seasons": [], "headline": label in HEADLINE})
        if a["season"] not in c["seasons"]:
            c["seasons"].append(a["season"])
            c["count"] += 1

    return {
        "available": True,
        "by_season": by_season,
        "career": list(career.values()),
        "minor": [{"label": k, "count": v} for k, v in minor.items()],
    }


def describe_for_prompt(awards: dict) -> str:
    if not awards.get("available"):
        return "Not available."
    if not awards["career"] and not awards["minor"]:
        return "None on record."
    parts = [f"{c['count']}x {c['label']} ({', '.join(c['seasons'])})" for c in awards["career"]]
    parts += [f"{m['count']}x {m['label']}" for m in awards["minor"]]
    return "; ".join(parts)
