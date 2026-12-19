"use client";

import { useCallback, useEffect, useState } from "react";
import { RefreshCw, Sparkles } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { API_URL, type CareerSummaryText } from "@/lib/api";

// Career-level AI overview for the player profile. Loads on its own (cached after the first time).
export default function CareerSummary({ playerId }: { playerId: number }) {
  const [summary, setSummary] = useState<CareerSummaryText | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  const [error, setError] = useState("");

  const load = useCallback(
    async (refresh: boolean) => {
      setState("loading");
      setError("");
      try {
        const res = await fetch(`${API_URL}/api/players/${playerId}/career-summary${refresh ? "?refresh=true" : ""}`, {
          method: "POST",
        });
        const d = await res.json();
        if (!res.ok) throw new Error(d.detail ?? "Something went wrong.");
        setSummary(d.summary);
        setState("ready");
      } catch (e) {
        setError(e instanceof Error ? e.message : "Something went wrong.");
        setState("error");
      }
    },
    [playerId]
  );

  useEffect(() => {
    const t = setTimeout(() => load(false), 0);
    return () => clearTimeout(t);
  }, [load]);

  return (
    <section className="relative overflow-hidden rounded-3xl border border-line bg-surface/70 p-8">
      <div className="pointer-events-none absolute -left-24 -top-24 h-64 w-64 rounded-full bg-gold/10 blur-3xl" aria-hidden />
      <div className="relative flex flex-wrap items-start justify-between gap-4">
        <p className="flex items-center gap-2 text-xs font-medium uppercase tracking-[0.25em] text-gold">
          <Sparkles className="h-3.5 w-3.5" aria-hidden />
          The story
        </p>
        {state !== "loading" && (
          <button
            onClick={() => load(true)}
            className="inline-flex items-center gap-2 rounded-full border border-line-strong px-3.5 py-1.5 text-xs text-muted transition hover:border-gold/60 hover:text-gold"
          >
            <RefreshCw className="h-3 w-3" aria-hidden />
            {state === "error" ? "Try again" : "Regenerate"}
          </button>
        )}
      </div>

      <AnimatePresence mode="wait">
        {state === "loading" ? (
          <motion.div key="loading" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="relative mt-6 space-y-3">
            {[96, 90, 94, 70, 0, 88, 60].map((w, i) =>
              w ? (
                <div key={i} className="h-4 animate-pulse rounded bg-white/[0.06]" style={{ width: `${w}%` }} />
              ) : (
                <div key={i} className="h-2" />
              )
            )}
          </motion.div>
        ) : state === "error" ? (
          <motion.p key="error" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="relative mt-6 text-sm text-bad">
            {error}
          </motion.p>
        ) : summary ? (
          <motion.div key="ready" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="relative mt-6">
            <p className="text-lg leading-relaxed text-ink/90">{summary.overview}</p>
            {summary.peak && (
              <div className="mt-6 border-l-2 border-gold/60 pl-5">
                <p className="text-xs font-medium uppercase tracking-[0.2em] text-dim">At his peak</p>
                <p className="mt-2 text-[15px] leading-relaxed text-muted">{summary.peak}</p>
              </div>
            )}
            <p className="mt-6 text-[11px] text-dim">
              Written by {summary.model} on Groq from this player&apos;s stats and official NBA.com awards. AI can still get
              details wrong.
            </p>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </section>
  );
}
