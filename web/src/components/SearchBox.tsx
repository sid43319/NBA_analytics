"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Search } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { api, teamNow, type SeasonRow } from "@/lib/api";
import Stars from "./Stars";
import Face from "./Face";
import TeamLine from "./TeamLine";

export default function SearchBox({ autoFocus = false, large = false }: { autoFocus?: boolean; large?: boolean }) {
  const router = useRouter();
  const [q, setQ] = useState("");
  const [results, setResults] = useState<SeasonRow[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [error, setError] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const term = q.trim();
    // The dropdown is hidden below 2 characters, so stale results never show.
    if (term.length < 2) return;
    const ctrl = new AbortController();
    const t = setTimeout(() => {
      api
        .search(term, 8, ctrl.signal)
        .then((r) => {
          setResults(r);
          setActive(0);
          setError(false);
        })
        .catch((e) => {
          if (e.name !== "AbortError") setError(true);
        });
    }, 160);
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [q]);

  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (!boxRef.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  function go(p: SeasonRow) {
    setOpen(false);
    setQ("");
    router.push(`/player/${p.player_id}`);
  }

  return (
    <div ref={boxRef} className="relative">
      <div
        className={`flex items-center gap-3 rounded-full border border-line-strong bg-surface/80 px-4 transition focus-within:border-gold/60 focus-within:bg-surface ${
          large ? "h-14" : "h-10"
        }`}
      >
        <Search className="h-4 w-4 text-muted shrink-0" aria-hidden />
        <input
          autoFocus={autoFocus}
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          onKeyDown={(e) => {
            if (!results.length) return;
            if (e.key === "ArrowDown") {
              e.preventDefault();
              setActive((a) => Math.min(a + 1, results.length - 1));
            } else if (e.key === "ArrowUp") {
              e.preventDefault();
              setActive((a) => Math.max(a - 1, 0));
            } else if (e.key === "Enter") {
              go(results[active]);
            } else if (e.key === "Escape") {
              setOpen(false);
            }
          }}
          placeholder="Search any player since 1996"
          aria-label="Search players"
          className={`w-full bg-transparent outline-none placeholder:text-dim ${large ? "text-lg" : "text-sm"}`}
        />
      </div>

      <AnimatePresence>
        {open && q.trim().length >= 2 && (
          <motion.ul
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.15 }}
            className="absolute left-0 right-0 top-full z-50 mt-2 overflow-hidden rounded-2xl border border-line-strong bg-surface shadow-2xl shadow-black/60"
            role="listbox"
          >
            {error && <li className="px-4 py-3 text-sm text-bad">Search isn&apos;t responding. It may be waking up; try again in a minute.</li>}
            {!error && results.length === 0 && <li className="px-4 py-3 text-sm text-muted">No players match &ldquo;{q}&rdquo;</li>}
            {results.map((p, i) => {
              return (
                <li key={p.player_id} role="option" aria-selected={i === active}>
                  <button
                    onMouseEnter={() => setActive(i)}
                    onClick={() => go(p)}
                    className={`flex w-full items-center gap-3 px-4 py-3 text-left transition ${
                      i === active ? "bg-surface-2" : ""
                    }`}
                  >
                    <Face playerId={p.player_id} name={p.name} teamAbbr={teamNow(p)} size={40} />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate font-display text-lg font-bold leading-tight">{p.name}</span>
                      <span className="block text-xs text-muted">
                        <TeamLine player={p} /> · last season {p.season} · {p.season_count} season{p.season_count === 1 ? "" : "s"}
                      </span>
                    </span>
                    <Stars count={p.stars} size="sm" animate={false} />
                  </button>
                </li>
              );
            })}
          </motion.ul>
        )}
      </AnimatePresence>
    </div>
  );
}
