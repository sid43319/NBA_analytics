"use client";

import Image from "next/image";
import Link from "next/link";
import { motion } from "motion/react";
import { fmt, splitName, type SeasonRow } from "@/lib/api";
import type { PlayerPhoto } from "@/lib/wiki";
import { team, tierStyle } from "@/lib/teams";
import Stars from "./Stars";

type Props = {
  row: SeasonRow;
  seasons: SeasonRow[];
  photo: PlayerPhoto | null;
  seasonAwards?: string[];
  awardSeasons?: string[];
};

const ease = [0.22, 1, 0.36, 1] as const;

export default function PlayerHero({ row, seasons, photo, seasonAwards = [], awardSeasons }: Props) {
  const t = team(row.team);
  const ts = tierStyle(row.tier);
  const { first, last } = splitName(row.name);

  return (
    <section className="relative overflow-hidden">
      <div
        className="absolute inset-0"
        style={{ background: `linear-gradient(115deg, ${t.base} 0%, ${t.base}E6 38%, ${t.base}55 70%, transparent 100%)` }}
        aria-hidden
      />
      <div className="court-lines absolute inset-0 opacity-70" aria-hidden />
      <div className="absolute inset-x-0 bottom-0 h-40 bg-gradient-to-t from-bg to-transparent" aria-hidden />
      <span
        className="pointer-events-none absolute -bottom-10 right-0 select-none font-display text-[16rem] font-extrabold uppercase leading-none text-white/[0.04] md:text-[22rem]"
        aria-hidden
      >
        {row.team}
      </span>

      <div className="relative mx-auto grid max-w-7xl gap-10 px-6 pt-14 pb-10 md:grid-cols-[minmax(0,320px)_minmax(0,1fr)] md:items-end">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, ease }}
          className="relative mx-auto w-full max-w-[320px]"
        >
          <div
            className="relative aspect-[4/5] overflow-hidden rounded-[2rem] ring-1 ring-white/15"
            style={{ background: `linear-gradient(160deg, ${t.accent}55, ${t.base})` }}
          >
            {photo ? (
              <Image
                src={photo.src}
                alt={row.name}
                fill
                sizes="320px"
                className="object-cover object-top"
                priority
                unoptimized
              />
            ) : (
              <div className="grid h-full place-items-center">
                <span className="font-display text-[9rem] font-extrabold uppercase leading-none" style={{ color: t.accent }}>
                  {(first[0] ?? "") + last[0]}
                </span>
              </div>
            )}
            <div className="absolute inset-x-0 bottom-0 h-1/3 bg-gradient-to-t from-black/60 to-transparent" aria-hidden />
          </div>
          {photo && (
            <a
              href={photo.fileUrl}
              target="_blank"
              rel="noreferrer"
              className="mt-2 block truncate text-[10px] text-white/45 hover:text-white/70"
            >
              Photo: {photo.author} · {photo.license} · Wikimedia Commons
            </a>
          )}
        </motion.div>

        <div className="min-w-0 pb-2">
          <Link
            href={`/player/${row.player_id}`}
            className="mb-4 inline-flex items-center gap-1.5 rounded-full border border-white/15 px-3 py-1 text-xs text-white/70 transition hover:border-white/40 hover:text-white"
          >
            ← Career overview
          </Link>
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.1 }}
            className="text-xs font-medium uppercase tracking-[0.25em] text-white/70"
          >
            <span className="mr-2 inline-block h-2 w-2 rounded-full align-middle" style={{ background: t.accent }} />
            {t.city} {t.name}
            {row.moved && <span className="normal-case tracking-normal text-white/60"> · now {team(row.current_team).city} {team(row.current_team).name}</span>}
          </motion.p>
          <motion.p
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15, duration: 0.6, ease }}
            className="mt-5 text-2xl font-light text-white/85 md:text-3xl"
          >
            {first}
          </motion.p>
          <motion.h1
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2, duration: 0.7, ease }}
            className={`font-display font-extrabold uppercase leading-[0.85] tracking-tight break-words ${
              last.length > 11
                ? "text-5xl sm:text-6xl md:text-7xl"
                : last.length > 9
                  ? "text-6xl sm:text-7xl md:text-8xl"
                  : "text-6xl sm:text-7xl md:text-8xl lg:text-9xl"
            }`}
          >
            {last}
          </motion.h1>

          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.35 }}
            className="mt-5 text-sm text-white/70 tabular"
          >
            {row.season} · Age {fmt.int(row.age)} · {fmt.int(row.gp)} games · {fmt.num(row.min)} min
          </motion.p>

          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="mt-8 flex flex-wrap items-end gap-x-6 gap-y-3"
          >
            <Stars count={row.stars} size="xl" foil={row.tier === "Superstar"} />
            <div className="pb-1">
              <p className="font-display text-2xl font-bold uppercase leading-none" style={{ color: ts.color }}>
                {row.tier}
              </p>
              <p className="mt-1 text-xs text-white/55 tabular">Trade score {fmt.num(row.trade_score)}</p>
            </div>
          </motion.div>

          {seasonAwards.length > 0 && (
            <motion.ul
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.45 }}
              className="mt-6 flex flex-wrap gap-2"
              aria-label={`${row.season} awards`}
            >
              {seasonAwards.map((a) => {
                const headline = a === "NBA Champion" || a === "MVP" || a === "Finals MVP";
                return (
                  <li
                    key={a}
                    className={`rounded-full px-3 py-1 text-xs font-medium ${
                      headline ? "bg-gold text-bg" : "bg-white/10 text-white/85 ring-1 ring-white/15"
                    }`}
                  >
                    {headline ? "★ " : ""}
                    {a}
                  </li>
                );
              })}
            </motion.ul>
          )}
        </div>
      </div>

      <nav aria-label="Seasons" className="relative mx-auto max-w-7xl overflow-x-auto px-6 [scrollbar-width:none]">
        <div className="flex gap-1 border-b border-white/10">
          {seasons.map((s) => {
            const on = s.season === row.season;
            return (
              <Link
                key={s.season}
                href={`/player/${s.player_id}/${s.season}`}
                scroll={false}
                className={`relative shrink-0 px-4 pt-2 pb-3 text-center transition ${on ? "text-ink" : "text-white/45 hover:text-white/80"}`}
              >
                <span className="block text-sm font-medium tabular">{s.season}</span>
                <span className="block text-[10px] tracking-wider">
                  {s.team}
                  {awardSeasons?.includes(s.season) && <span className="ml-1 text-gold" aria-label="title or MVP season">★</span>}
                </span>
                {on && (
                  <motion.span
                    layoutId="season-underline"
                    className="absolute inset-x-2 -bottom-px h-0.5 rounded-full"
                    style={{ background: t.accent }}
                  />
                )}
              </Link>
            );
          })}
        </div>
      </nav>
    </section>
  );
}
