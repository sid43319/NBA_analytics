"use client";

import Image from "next/image";
import Link from "next/link";
import { motion } from "motion/react";
import { fmt, splitName, teamNow, type SeasonRow } from "@/lib/api";
import { team, tierStyle } from "@/lib/teams";
import type { PlayerPhoto } from "@/lib/wiki";
import Stars from "./Stars";
import Face from "./Face";
import TeamLine from "./TeamLine";

export function Spotlight({ players, photos = [] }: { players: SeasonRow[]; photos?: (PlayerPhoto | null)[] }) {
  return (
    <div className="grid gap-5 md:grid-cols-3">
      {players.map((p, i) => {
        const t = team(teamNow(p));
        const { first, last } = splitName(p.name);
        const ts = tierStyle(p.tier);
        const photo = photos[i];
        return (
          <motion.div
            key={p.player_id}
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 + i * 0.08, duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
            whileHover={{ y: -4 }}
          >
            <Link
              href={`/player/${p.player_id}/${p.season}`}
              className="group relative flex h-full flex-col overflow-hidden rounded-3xl ring-1 ring-white/10"
              style={{ background: `linear-gradient(170deg, ${t.base} 0%, ${t.base} 55%, #06080d 140%)` }}
            >
              <div className="relative h-56 overflow-hidden">
                {photo ? (
                  <Image
                    src={photo.src}
                    alt={p.name}
                    fill
                    sizes="(min-width: 768px) 33vw, 100vw"
                    unoptimized
                    className="object-cover object-[50%_18%] transition duration-700 group-hover:scale-105"
                  />
                ) : (
                  <div className="grid h-full place-items-center" style={{ background: `${t.accent}22` }}>
                    <span className="font-display text-8xl font-extrabold uppercase" style={{ color: t.accent }}>
                      {(first[0] ?? "") + last[0]}
                    </span>
                  </div>
                )}
                <div
                  className="absolute inset-0"
                  style={{ background: `linear-gradient(to top, ${t.base} 2%, ${t.base}00 60%)` }}
                  aria-hidden
                />
                <span
                  className="absolute left-5 top-3 font-display text-7xl font-extrabold leading-none text-white drop-shadow-[0_4px_12px_rgba(0,0,0,0.6)] tabular"
                  aria-hidden
                >
                  {i + 1}
                </span>
                {photo && (
                  <span className="absolute bottom-2 right-3 max-w-[70%] truncate text-[9px] text-white/50">
                    {photo.author} · {photo.license}
                  </span>
                )}
              </div>
              <span className="absolute inset-x-0 top-0 h-1" style={{ background: t.accent }} aria-hidden />
              <div className="flex flex-1 flex-col px-7 pb-7 pt-2">
              <p className="text-xs font-medium uppercase tracking-[0.18em] text-white/60">
                {t.city} {t.name}
                {p.moved && <span className="normal-case tracking-normal text-white/60"> · from {team(p.team).name}</span>}
              </p>
              <p className="mt-5 text-base text-white/80">{first}</p>
              <p
                className={`font-display font-extrabold uppercase leading-[0.9] tracking-tight ${
                  last.length > 13 ? "text-3xl" : last.length > 10 ? "text-4xl" : "text-5xl"
                }`}
              >
                {last}
              </p>
              <div className="mb-6 mt-5 flex items-center justify-between">
                <Stars count={p.stars} size="md" foil={p.tier === "Superstar"} />
                <span className="text-xs font-medium" style={{ color: ts.color }}>
                  {p.tier}
                </span>
              </div>
              <div className="mt-auto grid grid-cols-3 gap-3 border-t border-white/10 pt-5">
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
      <div className="hidden grid-cols-[2.5rem_minmax(0,1fr)_6rem_2.5rem_repeat(3,3rem)_8rem] items-center gap-4 border-b border-line px-6 py-3 text-[11px] uppercase tracking-wider text-dim md:grid lg:grid-cols-[2.5rem_minmax(0,1fr)_7rem_3rem_repeat(3,3.5rem)_10rem]">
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
          const ts = tierStyle(p.tier);
          return (
            <li key={p.player_id}>
              <Link
                href={`/player/${p.player_id}/${p.season}`}
                className="group grid grid-cols-[1.75rem_minmax(0,1fr)_auto] items-center gap-3 border-b border-line px-4 py-3 transition last:border-0 sm:gap-4 sm:px-6 hover:bg-white/[0.03] md:grid-cols-[2.5rem_minmax(0,1fr)_6rem_2.5rem_repeat(3,3rem)_8rem] lg:grid-cols-[2.5rem_minmax(0,1fr)_7rem_3rem_repeat(3,3.5rem)_10rem]"
              >
                <span className="font-display text-2xl font-bold text-dim tabular">{startRank + i}</span>
                <span className="flex min-w-0 items-center gap-3.5">
                  <Face playerId={p.player_id} name={p.name} teamAbbr={teamNow(p)} />
                  <span className="min-w-0">
                    <span className="block truncate font-display text-xl font-bold leading-tight transition group-hover:text-gold">
                      {p.name}
                    </span>
                    <span className="block text-xs text-muted">
                      <TeamLine player={p} /> · <span style={{ color: ts.color }}>{p.tier}</span>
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
            </li>
          );
        })}
      </ul>
    </div>
  );
}
