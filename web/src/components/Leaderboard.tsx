"use client";

import Link from "next/link";
import { motion } from "motion/react";
import { fmt, splitName, type SeasonRow } from "@/lib/api";
import { team, tierStyle } from "@/lib/teams";
import Stars from "./Stars";

export function Spotlight({ players }: { players: SeasonRow[] }) {
  return (
    <div className="grid gap-5 md:grid-cols-3">
      {players.map((p, i) => {
        const t = team(p.team);
        const { first, last } = splitName(p.name);
        const ts = tierStyle(p.tier);
        return (
          <motion.div
            key={p.player_id}
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 + i * 0.08, duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
            whileHover={{ y: -4 }}
          >
            <Link
              href={`/player/${p.player_id}?season=${p.season}`}
              className="group relative block h-full overflow-hidden rounded-3xl p-7 ring-1 ring-white/10"
              style={{ background: `linear-gradient(145deg, ${t.base} 0%, ${t.base} 45%, #06080d 130%)` }}
            >
              <span
                className="pointer-events-none absolute -right-3 -top-8 font-display text-[10rem] font-extrabold leading-none text-white/[0.07] tabular"
                aria-hidden
              >
                {i + 1}
              </span>
              <span className="absolute inset-x-0 top-0 h-1" style={{ background: t.accent }} aria-hidden />
              <p className="text-xs font-medium uppercase tracking-[0.18em] text-white/60">
                {t.city} {t.name}
              </p>
              <p className="mt-5 text-base text-white/80">{first}</p>
              <p
                className={`font-display font-extrabold uppercase leading-[0.9] tracking-tight ${
                  last.length > 13 ? "text-3xl" : last.length > 10 ? "text-4xl" : "text-5xl"
                }`}
              >
                {last}
              </p>
              <div className="mt-6 flex items-center justify-between">
                <Stars count={p.stars} size="md" foil={p.tier === "Superstar"} />
                <span className="text-xs font-medium" style={{ color: ts.color }}>
                  {p.tier}
                </span>
              </div>
              <div className="mt-6 grid grid-cols-3 gap-3 border-t border-white/10 pt-5">
                {[
                  ["PPG", fmt.num(p.pts)],
                  ["RPG", fmt.num(p.reb)],
                  ["APG", fmt.num(p.ast)],
                ].map(([k, v]) => (
                  <div key={k}>
                    <p className="text-[11px] uppercase tracking-wider text-white/50">{k}</p>
                    <p className="font-display text-3xl font-bold tabular">{v}</p>
                  </div>
                ))}
              </div>
            </Link>
          </motion.div>
        );
      })}
    </div>
  );
}

export function RankList({ players, startRank = 1 }: { players: SeasonRow[]; startRank?: number }) {
  return (
    <div className="overflow-hidden rounded-3xl border border-line bg-surface/60">
      <div className="hidden grid-cols-[3rem_minmax(0,1fr)_7rem_4rem_repeat(3,4rem)_10rem] items-center gap-4 border-b border-line px-6 py-3 text-[11px] uppercase tracking-wider text-dim md:grid">
        <span>#</span>
        <span>Player</span>
        <span>Rating</span>
        <span className="text-right">Age</span>
        <span className="text-right">PPG</span>
        <span className="text-right">RPG</span>
        <span className="text-right">APG</span>
        <span>Trade score</span>
      </div>
      <ul>
        {players.map((p, i) => {
          const t = team(p.team);
          const ts = tierStyle(p.tier);
          return (
            <motion.li
              key={p.player_id}
              initial={{ opacity: 0, x: -12 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true, margin: "-40px" }}
              transition={{ duration: 0.35, delay: Math.min(i, 8) * 0.03 }}
            >
              <Link
                href={`/player/${p.player_id}?season=${p.season}`}
                className="group grid grid-cols-[2.5rem_minmax(0,1fr)_auto] items-center gap-4 border-b border-line px-6 py-4 transition last:border-0 hover:bg-white/[0.03] md:grid-cols-[3rem_minmax(0,1fr)_7rem_4rem_repeat(3,4rem)_10rem]"
              >
                <span className="font-display text-2xl font-bold text-dim tabular">{startRank + i}</span>
                <span className="flex min-w-0 items-center gap-3">
                  <span className="h-9 w-1 shrink-0 rounded-full" style={{ background: t.accent }} aria-hidden />
                  <span className="min-w-0">
                    <span className="block truncate font-display text-xl font-bold leading-tight transition group-hover:text-gold">
                      {p.name}
                    </span>
                    <span className="block text-xs text-muted">
                      {p.team} · <span style={{ color: ts.color }}>{p.tier}</span>
                    </span>
                  </span>
                </span>
                <span className="hidden md:block">
                  <Stars count={p.stars} size="sm" animate={false} />
                </span>
                <span className="hidden text-right text-sm text-muted tabular md:block">{fmt.int(p.age)}</span>
                <span className="hidden text-right text-sm tabular md:block">{fmt.num(p.pts)}</span>
                <span className="hidden text-right text-sm tabular md:block">{fmt.num(p.reb)}</span>
                <span className="hidden text-right text-sm tabular md:block">{fmt.num(p.ast)}</span>
                <span className="flex items-center gap-3">
                  <span className="hidden h-1.5 flex-1 overflow-hidden rounded-full bg-white/[0.06] md:block">
                    <motion.span
                      className="block h-full rounded-full"
                      style={{ background: ts.color }}
                      initial={{ width: 0 }}
                      whileInView={{ width: `${p.trade_score}%` }}
                      viewport={{ once: true }}
                      transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
                    />
                  </span>
                  <span className="w-10 text-right font-display text-lg font-bold tabular">{fmt.num(p.trade_score)}</span>
                </span>
              </Link>
            </motion.li>
          );
        })}
      </ul>
    </div>
  );
}
