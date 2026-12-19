"""Download every NBA draft pick (nba_api DraftHistory) for the trade model's
draft-pedigree factor. Run again after each draft:

    python src/scripts/fetch_draft.py
"""
from pathlib import Path

from nba_api.stats.endpoints import drafthistory

OUT = Path(__file__).resolve().parents[2] / "data" / "processed" / "draft_history.csv"

if __name__ == "__main__":
    draft = drafthistory.DraftHistory(timeout=60).get_data_frames()[0]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    draft.to_csv(OUT, index=False)
    print(f"Saved {len(draft)} picks to {OUT}")
