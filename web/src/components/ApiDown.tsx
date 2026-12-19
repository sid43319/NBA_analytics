export default function ApiDown() {
  return (
    <div className="mx-auto max-w-2xl px-6 py-32 text-center">
      <p className="font-display text-5xl font-extrabold uppercase">API offline</p>
      <p className="mt-4 text-muted">The web app couldn&apos;t reach the FastAPI server. Start it from the project root:</p>
      <pre className="mt-6 overflow-x-auto rounded-2xl border border-line bg-surface p-4 text-left text-sm text-gold">
        .venv\Scripts\python.exe -m uvicorn api.main:app --port 8000
      </pre>
    </div>
  );
}
