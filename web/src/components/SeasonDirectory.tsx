"use client";

import Link from "next/link";
import { motion } from "motion/react";
import { ArrowUpRight } from "lucide-react";
import { fmt, type SeasonRow } from "@/lib/api";
import { team, tierStyle } from "@/lib/teams";
import { shortAward } from "@/lib/awards";
import Stars from "./Stars";

const HEADLINE = new Set(["NBA Champion", "MVP", "Finals MVP"]);

// One card per season, newest first; each opens that season's full page.
export default function SeasonDirectory({
  seasons,
  awardsBySeason,
  peakSeason,
}: {
  seasons: SeasonRow[];
  awardsBySeason: Record<string, string[]>;
  peakSeason: string;
}) {
  return (
    <ol className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {[...seasons].reverse().map((s, i) => {
        const t = team(s.team);
        const ts = tierStyle(s.tier);
        const awards = awardsBySeason[s.season] ?? [];
        const headline = awards.filter((a) => HEADLINE.has(a));
        const others = awards.length - headline.length;
        return (
          <motion.li
            key={s.season}
            initial={{ opacity: 0, y: 12 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-30px" }}
            transition={{ delay: Math.min(i, 8) * 0.03 }}
          >
            <Link
              href={`/player/${s.player_id}/${s.season}`}
              className={`group relative flex h-full flex-col overflow-hidden rounded-2xl border bg-surface/70 p-5 transition hover:-translate-y-0.5 hover:border-line-strong ${
                s.season === peakSeason ? "border-gold/40" : "border-line"
              }`}
            >
              <span className="absolute inset-y-0 left-0 w-1" style={{ background: t.accent }} aria-hidden />
              <div className="flex items-baseline justify-between">
                <span className="font-display text-3xl font-extrabold tabular">{s.season}</span>
                <ArrowUpRight
                  className="h-4 w-4 text-dim transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-ink"
                  aria-hidden
                />
              </div>
              <p className="mt-1 text-xs text-dim">
                {t.city} {t.name} · age {fmt.int(s.age)} · {fmt.int(s.gp)} games
              </p>
              <div className="mt-4 flex items-center justify-between">
                <Stars count={s.stars} size="sm" animate={false} foil={s.tier === "Superstar"} />
                <span className="text-xs font-medium" style={{ color: ts.color }}>
                  {s.tier}
                </span>
              </div>
              <p className="mt-3 text-sm text-muted tabular">
                {fmt.num(s.pts)} pts · {fmt.num(s.reb)} reb · {fmt.num(s.ast)} ast
              </p>
              <div className="mt-auto flex flex-wrap gap-1.5 pt-4">
                {s.season === peakSeason && (
                  <span className="rounded-full border border-gold/50 px-2 py-0.5 text-[10px] font-medium text-gold">Peak</span>
                )}
                {headline.map((a) => (
                  <span key={a} className="rounded-full bg-gold px-2 py-0.5 text-[10px] font-medium text-bg">
                    ★ {shortAward(a)}
                  </span>
                ))}
                {others > 0 && (
                  <span className="rounded-full bg-white/[0.07] px-2 py-0.5 text-[10px] text-muted" title={awards.filter((a) => !HEADLINE.has(a)).join(", ")}>
                    +{others} {others === 1 ? "honor" : "honors"}
                  </span>
                )}
              </div>
            </Link>
          </motion.li>
        );
      })}
    </ol>
  );
}
