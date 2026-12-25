"use client";

import Image from "next/image";
import Link from "next/link";
import { motion } from "motion/react";
import { fmt, MOVE_VERB, splitName, type CareerAward, type SeasonRow } from "@/lib/api";
import type { PlayerPhoto } from "@/lib/wiki";
import { team, tierStyle } from "@/lib/teams";
import Stars from "./Stars";

const ease = [0.22, 1, 0.36, 1] as const;

type Props = {
  name: string;
  seasons: SeasonRow[];
  peak: SeasonRow;
  peakValue: SeasonRow;
  photo: PlayerPhoto | null;
  headlineAwards: CareerAward[];
};

// Career profile header: who he is, how long, and his best level. No trade value here.
export default function OverviewHero({ name, seasons, peak, peakValue, photo, headlineAwards }: Props) {
  const latest = seasons[seasons.length - 1];
  const t = team(peak.team);
  const ps = tierStyle(peak.tier);
  const { first, last } = splitName(name);
  const teams = [...new Set([...seasons.map((s) => s.team), ...(latest.current_team ? [latest.current_team] : [])])];
  const nowTeam = latest.current_team ? team(latest.current_team) : null;
  const span =
    seasons.length === 1 ? seasons[0].season : `${seasons[0].season} – ${latest.season}`;

  return (
    <section className="relative overflow-hidden">
      <div
        className="absolute inset-0"
        style={{ background: `linear-gradient(115deg, ${t.base} 0%, ${t.base}E6 38%, ${t.base}55 70%, transparent 100%)` }}
        aria-hidden
      />
      <div className="court-lines absolute inset-0 opacity-70" aria-hidden />
      <div className="absolute inset-x-0 bottom-0 h-40 bg-gradient-to-t from-bg to-transparent" aria-hidden />

      <div className="relative mx-auto grid max-w-7xl gap-10 px-6 pt-14 pb-12 md:grid-cols-[minmax(0,320px)_minmax(0,1fr)] md:items-end">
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
              <Image src={photo.src} alt={name} fill sizes="320px" className="object-cover object-top" priority unoptimized />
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
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.1 }}
            className="flex flex-wrap items-center gap-2 text-xs font-medium uppercase tracking-[0.25em] text-white/70"
          >
            {teams.map((abbr) => (
              <span key={abbr} className="inline-flex items-center gap-1.5">
                <span className="inline-block h-2 w-2 rounded-full" style={{ background: team(abbr).accent }} />
                {abbr}
              </span>
            ))}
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
            {span} · {seasons.length} {seasons.length === 1 ? "season" : "seasons"} in the data · latest: {latest.team}, age{" "}
            {fmt.int(latest.age)}
          </motion.p>
          {nowTeam && (
            <p className="mt-2 flex flex-wrap items-center gap-2 text-sm text-white/85">
              <span className="h-2 w-2 rounded-full" style={{ background: nowTeam.accent }} aria-hidden />
              Now with the {nowTeam.city} {nowTeam.name}
              {latest.moved && latest.move_type && latest.move_date && (
                <span className="text-white/60">
                  ({MOVE_VERB[latest.move_type].toLowerCase()} {fmt.date(latest.move_date)})
                </span>
              )}
            </p>
          )}
          {latest.current_team === null && <p className="mt-2 text-sm text-white/60">Not on an NBA roster right now</p>}

          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4, duration: 0.6, ease }}
            className="mt-8 flex flex-wrap items-end gap-x-6 gap-y-3"
          >
            <Stars count={peak.stars} size="xl" foil={peak.tier === "Superstar"} />
            <div className="pb-1">
              <p className="text-[11px] uppercase tracking-[0.2em] text-white/55">Peak level</p>
              <p className="font-display text-2xl font-bold uppercase leading-none" style={{ color: ps.color }}>
                {peak.tier}
              </p>
              <Link
                href={`/player/${peak.player_id}/${peak.season}`}
                className="mt-1 inline-block text-xs text-white/60 underline-offset-4 tabular hover:text-white hover:underline"
              >
                {peak.season} · production {fmt.num(peak.production_score)}
              </Link>
            </div>
            <div className="border-l border-white/15 pb-1 pl-6">
              <p className="text-[11px] uppercase tracking-[0.2em] text-white/55">Peak trade value</p>
              <p className="font-display text-2xl font-bold leading-none tabular">{fmt.num(peakValue.trade_score)}</p>
              <Link
                href={`/player/${peakValue.player_id}/${peakValue.season}`}
                className="mt-1 inline-block text-xs text-white/60 underline-offset-4 tabular hover:text-white hover:underline"
              >
                {peakValue.season} · age {fmt.int(peakValue.age)}
              </Link>
            </div>
          </motion.div>

          {headlineAwards.length > 0 && (
            <motion.ul
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.5 }}
              className="mt-6 flex flex-wrap gap-2"
              aria-label="Career honors"
            >
              {headlineAwards.map((a) => (
                <li key={a.label} className="rounded-full bg-gold px-3 py-1 text-xs font-medium text-bg">
                  {a.count}× {a.label}
                </li>
              ))}
            </motion.ul>
          )}
        </div>
      </div>
    </section>
  );
}
