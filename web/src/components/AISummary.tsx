"use client";

import { Fragment, useEffect, useState } from "react";
import { RefreshCw, Sparkles } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { API_URL } from "@/lib/api";

type Summary = { text: string; model: string };

// Renders the model's plain text with **bold** and numbered/bulleted lines.
// Built from React nodes (never innerHTML), so model output can't inject markup.
function RichText({ text }: { text: string }) {
  const lines = text.split(/\n+/).map((l) => l.trim()).filter(Boolean);
  return (
    <div className="space-y-4">
      {lines.map((line, i) => {
        const m = line.match(/^(\d+)[.)]\s+(.*)$/) ?? line.match(/^[-*•]\s+()(.*)$/);
        const num = m?.[1];
        const body = m ? m[2] : line;
        const parts = body.split(/(\*\*[^*]+\*\*)/g);
        const content = parts.map((p, j) =>
          p.startsWith("**") && p.endsWith("**") ? (
            <strong key={j} className="font-semibold text-ink">
              {p.slice(2, -2)}
            </strong>
          ) : (
            <Fragment key={j}>{p}</Fragment>
          )
        );
        return (
          <motion.div
            key={i}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.06 }}
            className="flex gap-4"
          >
            {m && (
              <span className="mt-0.5 w-6 shrink-0 font-display text-xl font-bold text-gold tabular">{num || "•"}</span>
            )}
            <p className="leading-relaxed text-muted">{content}</p>
          </motion.div>
        );
      })}
    </div>
  );
}

export default function AISummary({ playerId, season }: { playerId: number; season: string }) {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [state, setState] = useState<"checking" | "idle" | "loading" | "error">("checking");
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    fetch(`${API_URL}/api/players/${playerId}/summary?season=${encodeURIComponent(season)}`, { cache: "no-store" })
      .then((r) => r.json())
      .then((d) => {
        if (!alive) return;
        setSummary(d.summary ?? null);
        setState("idle");
      })
      .catch(() => alive && setState("idle"));
    return () => {
      alive = false;
    };
  }, [playerId, season]);

  async function generate(refresh = false) {
    setState("loading");
    setError("");
    try {
      const res = await fetch(
        `${API_URL}/api/players/${playerId}/summary?season=${encodeURIComponent(season)}${refresh ? "&refresh=true" : ""}`,
        { method: "POST" }
      );
      const d = await res.json();
      if (!res.ok) throw new Error(d.detail ?? "Something went wrong. Try again.");
      setSummary(d.summary);
      setState("idle");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong. Try again.");
      setState("error");
    }
  }

  return (
    <section className="relative mt-6 overflow-hidden rounded-3xl border border-line bg-surface/70 p-8">
      <div
        className="pointer-events-none absolute -right-24 -top-24 h-64 w-64 rounded-full bg-gold/10 blur-3xl"
        aria-hidden
      />
      <div className="relative flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="flex items-center gap-2 text-xs font-medium uppercase tracking-[0.25em] text-gold">
            <Sparkles className="h-3.5 w-3.5" aria-hidden />
            Key takeaways · AI summary
          </p>
          <p className="mt-2 text-sm text-dim">
            Built from this season&apos;s stats, the model&apos;s tier, and the comparable trades below.
          </p>
        </div>
        {summary && state !== "loading" && (
          <button
            onClick={() => generate(true)}
            className="inline-flex items-center gap-2 rounded-full border border-line-strong px-4 py-2 text-sm text-muted transition hover:border-gold/60 hover:text-gold"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden />
            Regenerate
          </button>
        )}
      </div>

      <div className="relative mt-6">
        <AnimatePresence mode="wait">
          {state === "loading" ? (
            <motion.div key="loading" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="space-y-3">
              {[92, 84, 96, 70].map((w, i) => (
                <div key={i} className="h-4 animate-pulse rounded bg-white/[0.06]" style={{ width: `${w}%` }} />
              ))}
              <p className="pt-2 text-xs text-dim">Writing the analysis…</p>
            </motion.div>
          ) : summary ? (
            <motion.div key={summary.text} initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
              <RichText text={summary.text} />
              {state === "error" && <p className="mt-4 text-sm text-bad">{error}</p>}
              <p className="mt-6 text-[11px] text-dim">
                Generated by {summary.model} on Groq. AI can get facts wrong, especially contracts, which aren&apos;t in the data.
              </p>
            </motion.div>
          ) : state === "checking" ? (
            <motion.div key="checking" className="h-11" />
          ) : (
            <motion.div key="empty" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
              <button
                onClick={() => generate(false)}
                className="inline-flex items-center gap-2 rounded-full bg-gold px-5 py-2.5 text-sm font-semibold text-bg transition hover:brightness-110"
              >
                <Sparkles className="h-4 w-4" aria-hidden />
                Generate AI summary
              </button>
              {state === "error" && <p className="mt-3 text-sm text-bad">{error}</p>}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </section>
  );
}
