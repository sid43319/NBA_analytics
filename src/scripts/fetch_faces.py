"""
Small face crops for the player lists on the site.

    pip install torch torchvision tqdm      (large; only this script needs them,
    pip install --no-deps facenet-pytorch    so use a separate environment)
    python src/scripts/fetch_faces.py

Photos come from Wikipedia / Wikimedia Commons, free licenses only. Each one
is cropped around the face and saved as web/public/faces/<PLAYER_ID>.webp;
author, license and source go to web/src/data/faces.json (shown on /credits).
Covers everyone in the latest season plus every season's top 53. Players with
no clear face in their photo are left out and show initials. Originals are
kept in data/raw/faces, so it can be stopped and run again.
"""

import io
import json
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import analyze  # noqa: E402

# facenet-pytorch ships its weights in an older file format that newer PyTorch
# only loads when told to; they come from the installed package itself.
os.environ["TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD"] = "1"
from facenet_pytorch import MTCNN  # noqa: E402

OUT = ROOT / "web" / "public" / "faces"
CREDITS = ROOT / "web" / "src" / "data" / "faces.json"
HEADERS = {"User-Agent": "NBA-Analytics-Lab/2.0 (hobby project)"}
RAW = ROOT / "data" / "raw" / "faces"  # originals, not in git; re-cropping needs no download
INDEX = RAW / "index.json"
SIZE = 128
PER_SEASON = 53
# Checked by eye: the photo's clearest face is someone else (a fan, coach or
# opponent), or the article is a different player with the same name.
WRONG_PHOTO = {
    "1630173",  # Precious Achiuwa
    "1630174",  # Aaron Nesmith
    "1631120",  # JD Davison
    "1642262",  # Cody Williams
    "1642281",  # Jaylon Tyson
    "1641747",  # DaRon Holmes II
    "120",  # Steven Smith
}
MIN_SCORE = 0.97  # face detector confidence
MIN_FACE = 34     # pixels; smaller ones are blurry or someone in the crowd
detector = MTCNN(keep_all=True, min_face_size=24, device="cpu")


def query(host: str, **params) -> dict:
    """One API call at a time, waiting as long as Wikimedia asks when it says slow down."""
    for _ in range(8):
        r = requests.get(f"https://{host}/w/api.php", headers=HEADERS, timeout=30,
                         params={"action": "query", "format": "json", "formatversion": 2, **params})
        if r.ok and "error" not in r.json():
            time.sleep(0.5)
            return r.json().get("query", {})
        time.sleep(int(r.headers.get("retry-after") or 5) + 1)
    raise SystemExit("Wikimedia kept refusing requests; run this again later.")


def is_player(page: dict) -> bool:
    return bool(page.get("pageimage") and page.get("thumbnail")
                and re.search("basketball", page.get("description") or "", re.I))


PAGE_PROPS = {"prop": "pageimages|description", "piprop": "thumbnail|name",
              "pithumbsize": 500, "pilimit": 50, "pilicense": "free"}


def lookup(titles: list[str]) -> dict:
    q = query("en.wikipedia.org", redirects=1, titles="|".join(titles), **PAGE_PROPS)
    alias = {x["from"]: x["to"] for k in ("normalized", "redirects") for x in q.get(k, [])}
    pages = {p["title"]: p for p in q.get("pages", [])}
    found = {}
    for title in titles:
        t = title
        for _ in range(3):
            t = alias.get(t, t)
        if t in pages and is_player(pages[t]):
            found[title] = pages[t]
    return found


def credits(files: list[str]) -> dict:
    q = query("commons.wikimedia.org", prop="imageinfo", iiprop="extmetadata|url",
              titles="|".join(f"File:{f}" for f in files))
    out = {}
    for p in q.get("pages", []):
        info = (p.get("imageinfo") or [None])[0]
        if info:
            meta = info.get("extmetadata", {})
            text = lambda k: re.sub(r"\s+", " ", re.sub(r"<[^>]*>", "", meta.get(k, {}).get("value", ""))).strip()
            out[p["title"].removeprefix("File:").replace("_", " ")] = {
                "author": text("Artist")[:80] or "Unknown author", "license": text("LicenseShortName") or "See file page",
                "url": info["descriptionurl"]}
    return out


def crop_face(raw: bytes) -> Image.Image | None:
    """Square crop around the player's face, or None when no face is clear enough."""
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = im.size
    boxes, probs = detector.detect(im)
    # crowd faces are small and score low; the player is the biggest sharp one.
    # Boxes hanging off the edge are cut-off people or false matches.
    faces = [] if boxes is None else [
        b for b, p in zip(boxes, probs)
        if p >= MIN_SCORE and b[3] - b[1] >= MIN_FACE
        and b[0] > -0.1 * (b[2] - b[0]) and b[1] > -0.1 * (b[3] - b[1])
        and b[2] < w + 0.1 * (b[2] - b[0]) and b[3] < h + 0.1 * (b[3] - b[1])
    ]
    if not faces:
        return None
    x0, y0, x1, y1 = max(faces, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
    side = min((y1 - y0) * 1.75, w, h)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - (y1 - y0) * 0.06
    left, top = min(max(cx - side / 2, 0), w - side), min(max(cy - side / 2, 0), h - side)
    return im.crop((int(left), int(top), int(left + side), int(top + side))).resize((SIZE, SIZE), Image.LANCZOS)


def find_photos(people: pd.DataFrame) -> dict:
    """{player id: {name, src, author, license, url}}; looked up once, then read from disk."""
    index = json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else {}
    todo = {str(i): n for i, n in zip(people["PLAYER_ID"], people["PLAYER_NAME"]) if str(i) not in index}
    if not todo:
        return index
    pages: dict = {}

    def find(titles: list[str]) -> None:
        for i in range(0, len(titles), 50):
            pages.update(lookup(titles[i:i + 50]))

    find([t for n in todo.values() for t in (f"{n} (basketball)", n)])
    # names shared with other people: "Brandon Miller (basketball, born 2002)"
    born = people["SEASON"].str[:4].astype(int) - people["AGE"].round().fillna(0).astype(int)
    years = {str(i): (y, y + 1, y - 1) for i, y in zip(people["PLAYER_ID"], born)}
    options = {i: [f"{n} (basketball)", n, *(f"{n} (basketball, born {y})" for y in years[i])] for i, n in todo.items()}
    find([t for o in options.values() if not any(t in pages for t in o) for t in o[2:]])

    picked = {i: next((pages[t] for t in o if t in pages), None) for i, o in options.items()}
    files = [p["pageimage"].replace("_", " ") for p in picked.values() if p]
    credit: dict = {}
    for i in range(0, len(files), 50):
        credit.update(credits(files[i:i + 50]))
    for i, p in picked.items():
        c = p and credit.get(p["pageimage"].replace("_", " "))
        # not on Commons: skip rather than show uncredited
        index[i] = {"name": todo[i], "src": p["thumbnail"]["source"], **c} if c else None
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    return index


def download(photos: dict) -> None:
    """One at a time with a pause; Wikimedia blocks faster downloads for 10 minutes."""
    todo = [i for i in photos if not (RAW / f"{i}.img").exists()]
    for n, i in enumerate(todo, 1):
        for _ in range(4):
            r = requests.get(photos[i]["src"], headers=HEADERS, timeout=30)
            if r.status_code != 429:
                break
            time.sleep(int(r.headers.get("retry-after") or 30) + 1)
        if r.ok:
            (RAW / f"{i}.img").write_bytes(r.content)
        if n % 50 == 0:
            print(f"downloaded {n} of {len(todo)}", flush=True)
        time.sleep(0.8)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    CREDITS.parent.mkdir(parents=True, exist_ok=True)
    df = analyze.compute_trade_value(analyze.add_efficiency_metrics(analyze.load_data()))
    top = df[df["GP"] >= 20].sort_values("trade_score", ascending=False).groupby("SEASON").head(PER_SEASON)
    people = pd.concat([df[df["SEASON"] == df["SEASON"].max()], top]).drop_duplicates("PLAYER_ID")

    found = find_photos(people)
    photos = {str(i): found[str(i)] for i in people["PLAYER_ID"] if found.get(str(i))}
    print(f"{len(people)} players, {len(photos)} with a free photo", flush=True)
    download(photos)

    shown = {}
    for i, photo in sorted(photos.items()):
        raw = RAW / f"{i}.img"
        face = crop_face(raw.read_bytes()) if raw.exists() and i not in WRONG_PHOTO else None
        if face:
            face.save(OUT / f"{i}.webp", quality=80)
            shown[i] = {k: photo[k] for k in ("name", "author", "license", "url")}
        else:
            (OUT / f"{i}.webp").unlink(missing_ok=True)
    CREDITS.write_text(json.dumps(shown, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(shown)} faces saved; the rest show initials")


if __name__ == "__main__":
    main()
