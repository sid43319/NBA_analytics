"use client";

import { useCallback, useEffect, useState } from "react";
import { RefreshCw, Sparkles } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { API_URL, type Summary } from "@/lib/api";

const SECTIONS: { key: keyof Omit<Summary, "model">; title: string }[] = [
  { key: "career", title: "Career" },
  { key: "season", title: "This season" },
  { key: "trade_value", title: "Trade value" },
];

// Loads on its own: shows a cached summary instantly, otherwise generates one.
export default function AISummary({ playerId, season }: { playerId: number; season: string }) {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  const [error, setError] = useState("");

  const generate = useCallback(
    async (refresh: boolean) => {
      setState("loading");
      setError("");
      try {
        const res = await fetch(
          `${API_URL}/api/players/${playerId}/summary?season=${encodeURIComponent(season)}${refresh ? "&refresh=true" : ""}`,
          { method: "POST" }
        );
        const d = await res.json();
        if (!res.ok) throw new Error(d.detail ?? "Something went wrong.");
        setSummary(d.summary);
        setState("ready");
      } catch (e) {
        setError(e instanceof Error ? e.message : "Something went wrong.");
        setState("error");
      }
    },
    [playerId, season]
  );

  useEffect(() => {
    // POST returns the cached summary when there is one, so this is cheap on revisits.
    const t = setTimeout(() => generate(false), 0);
    return () => clearTimeout(t);
  }, [generate]);

  return (
    <section className="relative mt-6 overflow-hidden rounded-3xl border border-line bg-surface/70 p-8">
      <div className="pointer-events-none absolute -right-24 -top-24 h-64 w-64 rounded-full bg-gold/10 blur-3xl" aria-hidden />
      <div className="relative flex flex-wrap items-start justify-between gap-4">
        <p className="flex items-center gap-2 text-xs font-medium uppercase tracking-[0.25em] text-gold">
          <Sparkles className="h-3.5 w-3.5" aria-hidden />
          Key takeaways
        </p>
        {state !== "loading" && (
          <button
            onClick={() => generate(true)}
            className="inline-flex items-center gap-2 rounded-full border border-line-strong px-3.5 py-1.5 text-xs text-muted transition hover:border-gold/60 hover:text-gold"
          >
            <RefreshCw className="h-3 w-3" aria-hidden />
            {state === "error" ? "Try again" : "Regenerate"}
          </button>
        )}
      </div>

      <AnimatePresence mode="wait">
        {state === "loading" ? (
          <motion.div
            key="loading"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="relative mt-6 grid gap-8 md:grid-cols-3"
          >
            {SECTIONS.map((s) => (
              <div key={s.key} className="space-y-2.5">
                <div className="h-3 w-24 animate-pulse rounded bg-white/[0.08]" />
                {[95, 88, 92, 60].map((w, i) => (
                  <div key={i} className="h-3.5 animate-pulse rounded bg-white/[0.05]" style={{ width: `${w}%` }} />
                ))}
              </div>
            ))}
          </motion.div>
        ) : state === "error" ? (
          <motion.p key="error" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="relative mt-6 text-sm text-bad">
            {error}
          </motion.p>
        ) : summary ? (
          <motion.div key="ready" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="relative mt-6">
            <div className="grid gap-8 md:grid-cols-3">
              {SECTIONS.filter((s) => summary[s.key]).map((s, i) => (
                <motion.div
                  key={s.key}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.08 }}
                  className={s.key === "trade_value" ? "md:border-l md:border-line md:pl-8" : ""}
                >
                  <h3 className={`font-display text-xl font-bold uppercase ${s.key === "trade_value" ? "text-gold" : ""}`}>
                    {s.title}
                  </h3>
                  <p className="mt-2 text-[15px] leading-relaxed text-muted">{summary[s.key]}</p>
                </motion.div>
              ))}
            </div>
            <p className="mt-6 text-[11px] text-dim">
              Written by {summary.model} on Groq from this page&apos;s data and official NBA.com awards. AI can still get details
              wrong.
            </p>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </section>
  );
}
