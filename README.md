This is my NBA analytics project.

Summary:
- Working on a dataset-driven analytics pipeline for NBA player performance.
- Includes data cleaning, loading, exploration, and model-ready preparation.
- Still under development: more analysis, improved visualizations, and predictive modeling coming soon.

Status: Finished version 2.4


## Running v2 (web app)

v2 has two parts. Run each in its own terminal, from the project root.

1. API: a thin FastAPI layer over `src/analyze.py` and `src/trades.py`. The first start scores every season, which takes about 30 seconds; after that the result is cached in `api/.cache/`.

   ```powershell
   .venv\Scripts\python.exe -m pip install -r api\requirements.txt
   .venv\Scripts\python.exe -m uvicorn api.main:app --port 8000
   ```

2. Web: a Next.js app in `web/`.

   ```powershell
   cd web
   npm install
   npm run dev
   ```

Then open http://localhost:3000. The original Streamlit app still runs with `.venv\Scripts\streamlit.exe run src/app.py`.

Player photos come from Wikimedia Commons, use free licenses only, and are credited on each player page.


## Deploying (free)

- **API on Render.** New > Blueprint, pick this repo; `render.yaml` sets it up. Fill in `GROQ_API_KEY` and `ALLOWED_ORIGINS` (the Vercel address). The free plan sleeps after 15 minutes idle, so the first visit after that takes 30-60 seconds.
- **Site on Vercel.** Import the repo, set the root directory to `web`, and add `NEXT_PUBLIC_API_URL` = the Render address (no trailing slash).
- AI summaries are limited to 10 new ones per visitor per hour and 300 per day (`AI_LIMIT_PER_IP_HOUR`, `AI_LIMIT_PER_DAY`). Cached summaries don't count.
- If NBA.com blocks the server, awards fall back to the All-NBA / All-Defensive / MVP / DPOY honors in `data/processed/honors.csv`.

## Rosters and faces

- `src/scripts/fetch_rosters.py` saves today's teams and how each player got there (`data/processed/rosters.csv`). It only changes which team is shown; stats and values stay on the last finished season. Run it again after big trades, then commit the file.
- `src/scripts/fetch_faces.py` makes the small face crops in `web/public/faces` from free-license Wikimedia photos and records the credits.
