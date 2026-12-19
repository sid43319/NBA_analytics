This is my NBA analytics project in progress.

Summary:
- Working on a dataset-driven analytics pipeline for NBA player performance.
- Includes data cleaning, loading, exploration, and model-ready preparation.
- Still under development: more analysis, improved visualizations, and predictive modeling coming soon.

Status: In progress — iterating quickly and refining the workflow.
## Running v2 (web app)

v2 has two parts. Run each in its own terminal, from the project root.

1. API: a thin FastAPI layer over `src/analyze.py` and `src/trades.py`. The first start scores every season, which takes about 30 seconds; after that the result is cached in `api/.cache/`.

   ```powershell
   .venv\Scripts\python.exe -m pip install -r api\requirements.txt
   .venv\Scripts\python.exe -m uvicorn api.main:app --reload --port 8000
   ```

2. Web: a Next.js app in `web/`.

   ```powershell
   cd web
   npm install
   npm run dev
   ```

Then open http://localhost:3000. The original Streamlit app still runs with `.venv\Scripts\streamlit.exe run src/app.py`.

Player photos come from Wikimedia Commons, use free licenses only, and are credited on each player page.
