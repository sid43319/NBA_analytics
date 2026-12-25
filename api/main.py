"""
Thin HTTP layer over the existing analytics code in src/.

This file only *calls* analyze.py and trades.py. It does not change any
scoring, similarity, or cleaning logic. If a number looks wrong in the
web app, the fix belongs in src/, not here.

Run from the project root:
    .venv\\Scripts\\python.exe -m uvicorn api.main:app --port 8000
On Render, see render.yaml (ALLOWED_ORIGINS and GROQ_API_KEY are settings).
"""

from __future__ import annotations

import json
import math
import os
import sys
import threading
import time
import unicodedata
from collections import deque
from functools import lru_cache
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
load_dotenv(PROJECT_ROOT / ".env")  # GROQ_API_KEY, same file the Streamlit app reads

# Strongest free model on Groq (llama-3.1-8b-instant was retired).
GROQ_MODEL = "openai/gpt-oss-120b"

import analyze  # noqa: E402
from api import awards as awards_mod  # noqa: E402
import trades  # noqa: E402

CACHE_DIR = PROJECT_ROOT / "api" / ".cache"
SCORED_CACHE = CACHE_DIR / "scored.pkl"
SUMMARY_CACHE = CACHE_DIR / "summaries.json"
_summary_lock = threading.Lock()

app = FastAPI(title="NBA Analytics Lab API", version="2.0.0")
# Sites allowed to call the API from the browser. Locally that's the Next.js
# dev server; on Render, set ALLOWED_ORIGINS to the Vercel address(es),
# comma-separated, e.g. https://nba-value.vercel.app
ALLOWED_ORIGINS = [
    o.strip().rstrip("/")
    for o in os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ── AI summary limits ─────────────────────────────────────────────────────────
# Only new Groq calls count (cached summaries are free). Keeps a public site
# from using up the free Groq quota. Per-IP and site-wide, kept in memory.
AI_LIMIT_PER_IP_HOUR = int(os.environ.get("AI_LIMIT_PER_IP_HOUR", "10"))
AI_LIMIT_PER_DAY = int(os.environ.get("AI_LIMIT_PER_DAY", "300"))
_ai_calls: dict[str, deque] = {}
_ai_day: deque = deque()
_ai_lock = threading.Lock()


def _client_ip(request: Request) -> str:
    # Render and Vercel sit behind a proxy that puts the real address first
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")


def _check_ai_limit(request: Request) -> None:
    now = time.time()
    ip = _client_ip(request)
    with _ai_lock:
        while _ai_day and now - _ai_day[0] > 86400:
            _ai_day.popleft()
        calls = _ai_calls.setdefault(ip, deque())
        while calls and now - calls[0] > 3600:
            calls.popleft()
        if len(_ai_day) >= AI_LIMIT_PER_DAY:
            raise HTTPException(429, "The site's daily AI summary limit is used up. Try again tomorrow.")
        if len(calls) >= AI_LIMIT_PER_IP_HOUR:
            raise HTTPException(429, "You've made a lot of AI summaries this hour. Try again later.")
        calls.append(now)
        _ai_day.append(now)


# ── Data loading ──────────────────────────────────────────────────────────────
# compute_trade_value is run ONCE on the full multi-season dataset: production
# is measured against each whole season, and the trade score looks back up to
# two seasons per player (snapshot, availability, progression). Scoring takes
# well under a second; the disk cache just skips it when nothing changed.


def _source_stamp() -> float:
    files = [
        analyze.DATA_PATH, analyze.DRAFT_PATH, analyze.DEFENSE_PATH,
        analyze.SALARY_PATH, analyze.CONTRACTS_PATH, analyze.EPM_PATH, analyze.PLAYOFF_PATH, PROJECT_ROOT / "src" / "analyze.py",
    ]
    return max(f.stat().st_mtime for f in files if f.exists())


@lru_cache(maxsize=1)
def get_raw() -> pd.DataFrame:
    return analyze.add_efficiency_metrics(analyze.load_data())


@lru_cache(maxsize=1)
def get_scored() -> pd.DataFrame:
    stamp = _source_stamp()
    if SCORED_CACHE.exists() and SCORED_CACHE.stat().st_mtime >= stamp:
        return pd.read_pickle(SCORED_CACHE)

    scored = analyze.compute_trade_value(get_raw())
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    scored.to_pickle(SCORED_CACHE)
    return scored


@lru_cache(maxsize=1)
def get_trades() -> pd.DataFrame:
    return trades.load_trades()


ROSTER_PATH = PROJECT_ROOT / "data" / "processed" / "rosters.csv"


@lru_cache(maxsize=1)
def get_rosters() -> dict[int, dict]:
    """Where each player is now (src/scripts/fetch_rosters.py). Display only: no score uses it."""
    if not ROSTER_PATH.exists():
        return {}
    df = pd.read_csv(ROSTER_PATH)
    return {int(r["PLAYER_ID"]): r for r in df.to_dict(orient="records")}


@lru_cache(maxsize=1)
def _latest_season() -> str:
    return str(get_scored()["SEASON"].astype(str).max())


def _now(player_id: int, season: str, last_team: str) -> dict:
    """
    Today's team, for rows from the latest season only (older rows stay as
    they were). current_team is null when he isn't on an NBA roster.
    """
    rosters = get_rosters()
    if not rosters or season != _latest_season():
        return {}
    r = rosters.get(int(player_id))
    if r is None:
        return {"current_team": None, "moved": False}
    moved = r["TEAM"] != last_team
    return {
        "current_team": r["TEAM"],
        "moved": moved,
        "move_type": _clean(r["MOVE_TYPE"]) if moved else None,
        "move_date": _clean(r["MOVE_DATE"]) if moved else None,
    }


# ── Serialization helpers ─────────────────────────────────────────────────────

# CSV column -> JSON key. Only columns present in the data are sent.
FIELD_MAP = {
    "PLAYER_ID": "player_id",
    "PLAYER_NAME": "name",
    "TEAM_ABBREVIATION": "team",
    "SEASON": "season",
    "AGE": "age",
    "GP": "gp",
    "MIN": "min",
    "PTS": "pts",
    "REB": "reb",
    "AST": "ast",
    "STL": "stl",
    "BLK": "blk",
    "TOV": "tov",
    "FG_PCT": "fg_pct",
    "FG3_PCT": "fg3_pct",
    "FT_PCT": "ft_pct",
    "TS_PCT": "ts_pct",
    "USG_PCT": "usg_pct",
    "NET_RATING": "net_rating",
    "OFF_RATING": "off_rating",
    "DEF_RATING": "def_rating",
    "PIE": "pie",
    "AST_PCT": "ast_pct",
    "REB_PCT": "reb_pct",
    "PLUS_MINUS": "plus_minus",
    "W": "team_wins",
    "trade_score": "trade_score",
    "production_score": "production_score",
    "defense_bonus": "defense_bonus",
    "playoff_bonus": "playoff_bonus",
    "playoff_gp": "playoff_gp",
    "prestige_factor": "prestige_factor",
    "EPM_OFF": "epm_off",
    "EPM_DEF": "epm_def",
    "EPM": "epm",
    "snapshot_z": "snapshot_z",
    "age_factor": "age_factor",
    "durability_factor": "durability_factor",
    "availability": "availability",
    "progression_factor": "progression_factor",
    "pedigree_factor": "pedigree_factor",
    "contract_factor": "contract_factor",
    "salary": "salary",
    "salary_share": "salary_share",
    "fair_salary_share": "fair_salary_share",
    "contract_years": "contract_years",
    "draft_pick": "draft_pick",
    "progression_bonus": "progression_bonus",
    "tier": "tier",
    "stars": "stars_text",
    "pick_value": "pick_value",
    "model_profile": "model_profile",
}


def _clean(value):
    """Make a pandas/numpy scalar JSON-safe; NaN becomes null, never 0."""
    if value is None:
        return None
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and math.isnan(value):
        return None
    return value


def _row(row: pd.Series) -> dict:
    out = {key: _clean(row[col]) for col, key in FIELD_MAP.items() if col in row.index}
    stars_text = out.get("stars_text") or ""
    out["stars"] = stars_text.count("★") + (0.5 if "½" in stars_text else 0)
    out.update(_now(out["player_id"], str(out["season"]), out["team"]))
    return out


def _fold(text: str) -> str:
    """Lowercase and strip accents so 'doncic' finds 'Dončić'."""
    normalized = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in normalized if not unicodedata.combining(c)).lower()


def _player_rows(player_id: int) -> pd.DataFrame:
    df = get_scored()
    rows = df[df["PLAYER_ID"] == player_id]
    if rows.empty:
        raise HTTPException(status_code=404, detail=f"No player with id {player_id}")
    return rows.sort_values("SEASON")


# ── Endpoints ─────────────────────────────────────────────────────────────────


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/meta")
def meta():
    df = get_scored()
    seasons = sorted(df["SEASON"].astype(str).unique().tolist())
    return {
        "seasons": seasons,
        "latest_season": seasons[-1] if seasons else None,
        "tiers": [label for _, label in analyze.TIER_THRESHOLDS],
        "player_count": int(df["PLAYER_ID"].nunique()),
        "rosters_as_of": next((r["AS_OF"] for r in get_rosters().values()), None),
        "model_profile": _clean(df["model_profile"].iloc[0]) if len(df) else None,
    }


@app.get("/api/players")
def search_players(q: str = Query("", max_length=60), limit: int = Query(12, ge=1, le=50)):
    """Search by name. Returns each player's most recent season as a summary."""
    df = get_scored()
    latest = df.sort_values("SEASON").groupby("PLAYER_ID").tail(1)
    if q.strip():
        needle = _fold(q.strip())
        latest = latest[latest["PLAYER_NAME"].map(_fold).str.contains(needle, regex=False)]
    latest = latest.sort_values("trade_score", ascending=False).head(limit)
    season_counts = df.groupby("PLAYER_ID")["SEASON"].nunique()
    results = []
    for _, row in latest.iterrows():
        item = _row(row)
        item["season_count"] = int(season_counts.get(row["PLAYER_ID"], 1))
        results.append(item)
    return results


@app.get("/api/players/{player_id}")
def player_detail(player_id: int):
    rows = _player_rows(player_id)
    seasons = [_row(r) for _, r in rows.iterrows()]
    return {
        "player_id": player_id,
        "name": seasons[-1]["name"],
        "seasons": seasons,
    }


@app.get("/api/leaderboard")
def leaderboard(
    season: str | None = None,
    tier: str | None = None,
    min_gp: int = Query(20, ge=0, le=82),
    limit: int = Query(50, ge=1, le=200),
):
    df = get_scored()
    if season is None:
        season = str(df["SEASON"].astype(str).max())
    df = df[df["SEASON"].astype(str) == season]
    df = df[df["GP"] >= min_gp]
    if tier:
        df = df[df["tier"] == tier]
    df = df.sort_values("trade_score", ascending=False).head(limit)
    return {"season": season, "players": [_row(r) for _, r in df.iterrows()]}


@app.get("/api/moves")
def moves():
    """Everyone who changed teams since last season, most valuable first."""
    df = get_scored()
    df = df[df["SEASON"].astype(str) == _latest_season()].sort_values("trade_score", ascending=False)
    rows = [_row(r) for _, r in df.iterrows()]
    return {
        "season": _latest_season(),
        "as_of": next((r["AS_OF"] for r in get_rosters().values()), None),
        "players": [r for r in rows if r.get("moved")],
    }


@app.get("/api/season-leaders")
def season_leaders(min_gp: int = Query(20, ge=0, le=82)):
    """The top player by trade score in every season, newest first."""
    df = get_scored()
    df = df[df["GP"] >= min_gp]
    top = df.sort_values("trade_score", ascending=False).groupby("SEASON", observed=True).head(1)
    top = top.sort_values("SEASON", ascending=False)
    counts = df.groupby("SEASON", observed=True)["PLAYER_ID"].count()
    out = []
    for _, r in top.iterrows():
        item = _row(r)
        item["player_count"] = int(counts.get(r["SEASON"], 0))
        out.append(item)
    return out


@app.get("/api/players/{player_id}/comparables")
def comparables(player_id: int, season: str | None = None, n: int = Query(5, ge=1, le=15)):
    """Similar historical trades, using trades.get_trade_evaluation unchanged."""
    return _evaluation(player_id, season, n)


def _evaluation(player_id: int, season: str | None, n: int) -> dict:
    rows = _player_rows(player_id)
    if season:
        season_rows = rows[rows["SEASON"].astype(str) == season]
        if season_rows.empty:
            raise HTTPException(status_code=404, detail=f"No {season} season for player {player_id}")
        rows = season_rows
    target = rows.iloc[-1]
    name = str(target["PLAYER_NAME"])
    season_str = str(target["SEASON"])

    # extract_player_stats_for_comparison looks players up by name, so pass
    # only this player's rows to avoid picking up a namesake.
    stats = trades.extract_player_stats_for_comparison(
        get_raw()[get_raw()["PLAYER_ID"] == player_id], name, season_str
    )
    comp_df, prompt = trades.get_trade_evaluation(
        player_name=name,
        player_stats=stats,
        player_tier=str(target["tier"]),
        player_trade_score=float(target["trade_score"]),
        player_production_score=float(target["production_score"]),
        trades_df=get_trades(),
        n_comparables=n,
    )
    comps = [{k: _clean(v) for k, v in rec.items()} for rec in comp_df.to_dict(orient="records")]
    return {
        "player": _row(target),
        "target_stats": {k: _clean(v) for k, v in stats.items()},
        "comparables": comps,
        "prompt": prompt,
    }


# ── Awards ────────────────────────────────────────────────────────────────────


@app.get("/api/players/{player_id}/awards")
def player_awards(player_id: int):
    _player_rows(player_id)  # 404 for unknown players
    return awards_mod.get_awards(player_id)


# ── AI summary ────────────────────────────────────────────────────────────────
# The page asks for this automatically on load. It gives Groq the player's
# career line from the dataset, official awards, the model's verdict for the
# selected season, and the comparable trades from trades.get_trade_evaluation.
# Results are cached on disk per player and season, so each one uses the free
# quota once. Bump SUMMARY_VERSION when the prompt changes to regenerate.

SUMMARY_VERSION = "v10"

SUMMARY_INSTRUCTIONS = """You write the "key takeaways" panel on a player's page for an NBA trade value site.
Use only the facts below. Do not invent awards, contracts, salaries, injuries, or trade rumors.
If the contract is relevant, say it isn't in the data rather than guessing.

Return a JSON object with exactly these string fields:
- "career": 2-3 sentences on who this player is across his career: role, arc, and the accomplishments listed.
- "season": 2-3 sentences on the selected season: production, the model's tier and score, and any awards that season.
- "trade_value": 3-4 sentences on what he would realistically cost, grounded in the comparable trades
  (name them), what pushes the price up or down, and one risk for the acquiring team.
Plain sentences, no markdown, no bullet points."""


def _load_summaries() -> dict:
    if SUMMARY_CACHE.exists():
        try:
            return json.loads(SUMMARY_CACHE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def _save_summary(key: str, summary: dict) -> None:
    with _summary_lock:
        data = _load_summaries()
        data[key] = summary
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        SUMMARY_CACHE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _groq_json(prompt: str) -> str:
    """One Groq call in JSON mode; returns the raw text. Errors become clear HTTP errors."""
    from groq import APIConnectionError, APIStatusError, Groq

    try:
        response = Groq().chat.completions.create(
            model=GROQ_MODEL,
            reasoning_effort="medium",
            max_completion_tokens=4000,  # room for reasoning plus the answer
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
        )
    except APIStatusError as e:
        if e.status_code == 429:
            raise HTTPException(429, "Groq free-tier limit reached. Try again in a minute.")
        if e.status_code == 401:
            raise HTTPException(502, "Groq rejected the API key. Check the GROQ_API_KEY setting.")
        raise HTTPException(502, f"Groq returned an error ({e.status_code}).")
    except APIConnectionError:
        raise HTTPException(502, "Couldn't reach Groq. Check your internet connection.")
    return (response.choices[0].message.content or "").strip()


def _now_line(p: dict) -> str:
    if not p.get("moved"):
        return ""
    how = f", {p['move_type']} on {p['move_date']}" if p.get("move_type") else ""
    return (f"\nMOVED AFTER THIS SEASON: he played for {p['team']} in {p['season']}, and every stat below is with "
            f"{p['team']}. He has since joined {p['current_team']}{how} and has no stats there in this data. "
            f"Say his {p['season']} numbers were with {p['team']}, and mention once that he is now with {p['current_team']}.")


def _contract_line(p: dict) -> str:
    if p.get("salary") is None:
        return "no salary data"
    paid, fair = p.get("salary_share"), p.get("fair_salary_share")
    verdict = "underpaid" if fair > paid * 1.1 else "overpaid" if paid > fair * 1.1 else "about fairly paid"
    return (f"${p['salary'] / 1e6:.1f}M this season, {paid:.0%} of an average team payroll "
            f"vs {fair:.0%} that his production is worth, so {verdict}")


def _summary_prompt(player_id: int, season: str) -> str:
    rows = _player_rows(player_id)
    evaluation = _evaluation(player_id, season, 5)
    p = evaluation["player"]
    awards = awards_mod.get_awards(player_id)

    career_lines = [
        f"{r['SEASON']} {r['TEAM_ABBREVIATION']} age {_clean(r['AGE'])}: "
        f"{r['PTS']:.1f} pts / {r['REB']:.1f} reb / {r['AST']:.1f} ast, "
        f"TS {r['TS_PCT']:.3f}, net rating {r['NET_RATING']:+.1f}, "
        f"trade score {r['trade_score']:.1f} ({r['tier']})"
        for _, r in rows.iterrows()
    ]
    season_awards = awards.get("by_season", {}).get(season, [])

    comp_lines = []
    for c in evaluation["comparables"]:
        picks = f"{c.get('first_round_picks') or 0} firsts, {c.get('second_round_picks') or 0} seconds"
        comp_lines.append(
            f"- {c['main_player']} ({c['season']}, age {c.get('player_age')}, {c['from_team']} to {c['to_team']}): "
            f"{c.get('pts')} pts / {c.get('reb')} reb / {c.get('ast')} ast, net {c.get('net_rating')}. "
            f"Paid: {picks}; players: {c.get('notable_players_paid') or 'none'}. {c.get('context') or ''}"
        )

    return f"""{SUMMARY_INSTRUCTIONS}

PLAYER: {p['name']}
SELECTED SEASON: {season} ({p['team']}, age {p['age']}){_now_line(p)}

CAREER IN THE DATASET (regular season, per game):
{chr(10).join(career_lines)}

OFFICIAL AWARDS (NBA.com), CAREER: {awards_mod.describe_for_prompt(awards)}
AWARDS IN {season}: {', '.join(season_awards) if season_awards else 'none'}

MODEL VERDICT FOR {season}: production tier {p['tier']} (production {p['production_score']}/100, how well he played; includes +{p['defense_bonus']} for defensive honors and {p.get('playoff_bonus'):+} for playoffs over {p.get('playoff_gp'):.0f} games; EPM offense {p.get('epm_off')} / defense {p.get('epm_def')}),
trade score {p['trade_score']}/100 (production over 3 seasons adjusted for age x{p['age_factor']},
availability x{p['durability_factor']}, scoring trend x{p['progression_factor']}, draft pedigree x{p['pedigree_factor']},
contract x{p['contract_factor']}: {_contract_line(p)}, prestige from All-NBA/MVP votes x{p.get('prestige_factor')}),
estimated price: {p['pick_value']}

MOST SIMILAR HISTORICAL TRADES (from the similarity model):
{chr(10).join(comp_lines)}"""


@app.get("/api/players/{player_id}/summary")
def get_summary(player_id: int, season: str):
    """Return a cached summary, or null if none has been generated yet."""
    return {"summary": _load_summaries().get(f"{SUMMARY_VERSION}:{player_id}:{season}")}


@app.post("/api/players/{player_id}/summary")
def create_summary(player_id: int, season: str, request: Request, refresh: bool = False):
    key = f"{SUMMARY_VERSION}:{player_id}:{season}"
    if not refresh:
        cached = _load_summaries().get(key)
        if cached:
            return {"summary": cached}
    _check_ai_limit(request)

    raw = _groq_json(_summary_prompt(player_id, season))
    try:
        parsed = json.loads(raw)
        sections = {k: str(parsed.get(k, "")).strip() for k in ("career", "season", "trade_value")}
    except json.JSONDecodeError:
        sections = {"career": "", "season": "", "trade_value": raw}
    if not any(sections.values()):
        raise HTTPException(502, "The model returned an empty answer. Try regenerating.")

    summary = {**sections, "model": GROQ_MODEL}
    _save_summary(key, summary)
    return {"summary": summary}


# ── Career overview summary ───────────────────────────────────────────────────
# The player overview page: who he is across the whole career. No trade talk.

CAREER_SUMMARY_VERSION = "c3"

CAREER_INSTRUCTIONS = """You write the career overview on an NBA player's profile page.
Use only the facts below. Do not invent awards, injuries, contracts, teams, or stats.
Do not discuss trade value or what he would cost.
Only credit an award or championship to a season if it appears on that season's line below; count titles and honors exactly as listed.

Return a JSON object with exactly these string fields:
- "overview": 3-4 sentences on who this player is: position/role as the stats suggest it, how his career arc went, and what he is known for.
- "peak": 2-3 sentences on his best stretch, naming the seasons, his production then, and the honors from those years.
Plain sentences, no markdown, no bullet points."""


def _career_prompt(player_id: int) -> str:
    rows = _player_rows(player_id)
    name = str(rows["PLAYER_NAME"].iloc[-1])
    awards = awards_mod.get_awards(player_id)
    lines = [
        f"{r['SEASON']} {r['TEAM_ABBREVIATION']} age {_clean(r['AGE'])}, {int(r['GP'])} games: "
        f"{r['PTS']:.1f} pts / {r['REB']:.1f} reb / {r['AST']:.1f} ast, TS {r['TS_PCT']:.3f}, "
        f"production {r['production_score']:.1f}/100 ({r['tier']})"
        f"{'; awards: ' + ', '.join(awards['by_season'][r['SEASON']]) if r['SEASON'] in awards.get('by_season', {}) else ''}"
        for _, r in rows.iterrows()
    ]
    return f"""{CAREER_INSTRUCTIONS}

PLAYER: {name}

SEASONS IN THE DATASET (regular season, per game; production is relative to that season's league):
{chr(10).join(lines)}

OFFICIAL AWARDS (NBA.com), CAREER: {awards_mod.describe_for_prompt(awards)}"""


@app.post("/api/players/{player_id}/career-summary")
def create_career_summary(player_id: int, request: Request, refresh: bool = False):
    key = f"{CAREER_SUMMARY_VERSION}:{player_id}"
    if not refresh:
        cached = _load_summaries().get(key)
        if cached:
            return {"summary": cached}
    _check_ai_limit(request)

    raw = _groq_json(_career_prompt(player_id))
    try:
        parsed = json.loads(raw)
        sections = {k: str(parsed.get(k, "")).strip() for k in ("overview", "peak")}
    except json.JSONDecodeError:
        sections = {"overview": raw, "peak": ""}
    if not any(sections.values()):
        raise HTTPException(502, "The model returned an empty answer. Try regenerating.")

    summary = {**sections, "model": GROQ_MODEL}
    _save_summary(key, summary)
    return {"summary": summary}
