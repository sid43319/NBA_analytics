"use client";

import Image from "next/image";
import Link from "next/link";
import { motion } from "motion/react";
import { ArrowRight } from "lucide-react";
import { HEROES } from "@/lib/heroes";
import Basketball from "./Basketball";

const ease = [0.22, 1, 0.36, 1] as const;

// 2K-cover style: five skewed action panels behind a huge title.
export default function CoverHero({
  latestSeason,
  bestSeasons = {},
}: {
  latestSeason: string;
  bestSeasons?: Record<number, string>;
}) {
  return (
    <section className="relative overflow-hidden border-b border-line">
      {/* glow + court lines */}
      <div className="pointer-events-none absolute inset-0" aria-hidden>
        <div className="absolute left-1/2 top-[-20%] h-[70vh] w-[90vw] -translate-x-1/2 rounded-full bg-[#F07A1A]/15 blur-[120px]" />
        <svg className="absolute inset-x-0 bottom-0 h-1/2 w-full opacity-[0.07]" viewBox="0 0 1200 400" preserveAspectRatio="none">
          <g fill="none" stroke="white" strokeWidth="2">
            <circle cx="600" cy="400" r="160" />
            <circle cx="600" cy="400" r="60" />
            <path d="M0 400h1200" />
          </g>
        </svg>
      </div>

      {/* panels */}
      <div className="relative mx-auto flex h-[78vh] min-h-[560px] max-w-[1500px] items-stretch gap-2 px-2 pt-6 sm:gap-3 sm:px-6">
        {HEROES.map((h, i) => (
          <motion.figure
            key={h.key}
            initial={{ opacity: 0, y: 60 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15 + i * 0.09, duration: 0.8, ease }}
            className={`group relative flex-1 overflow-hidden [clip-path:polygon(14%_0,100%_0,86%_100%,0_100%)] transition-[flex-grow] duration-500 hover:flex-[1.6] ${
              i % 2 ? "mt-10" : "mb-10"
            }`}
          >
            <Image
              src={h.src}
              alt={`${h.name} in action`}
              fill
              priority
              sizes="(min-width: 1024px) 22vw, 30vw"
              className="object-cover grayscale-[35%] transition duration-700 group-hover:scale-105 group-hover:grayscale-0"
              style={{ objectPosition: h.focus }}
            />
            <div className="absolute inset-0 bg-gradient-to-t from-bg via-bg/30 to-transparent" aria-hidden />
            <div className="absolute inset-x-0 top-0 h-28 bg-gradient-to-b from-bg/80 to-transparent" aria-hidden />
            <div className="absolute inset-x-0 top-0 h-1" style={{ background: h.accent }} aria-hidden />
            <Link
              href={bestSeasons[h.playerId] ? `/player/${h.playerId}/${bestSeasons[h.playerId]}` : `/player/${h.playerId}`}
              className="absolute inset-0 z-[1]"
              aria-label={`${h.name}${bestSeasons[h.playerId] ? `, best season ${bestSeasons[h.playerId]}` : ""}`}
            />
            <figcaption className="pointer-events-none absolute inset-x-0 top-0 z-[2] pl-[20%] pr-[8%] pt-4">
              <Link
                href={`/player/${h.playerId}`}
                className="pointer-events-auto block font-display text-lg font-extrabold uppercase leading-none tracking-tight underline-offset-4 hover:underline sm:text-2xl"
                aria-label={`${h.name} career overview`}
              >
                {h.name.split(" ").slice(-1)[0].replace("O'Neal", "Shaq")}
              </Link>
              <span className="mt-1 flex flex-wrap gap-x-3 text-[10px] font-medium uppercase tracking-wider text-white/0 transition group-hover:text-white/80">
                {bestSeasons[h.playerId] && <span>Best season {bestSeasons[h.playerId]} →</span>}
                <Link href={`/player/${h.playerId}`} className="pointer-events-auto hover:text-white">
                  Career →
                </Link>
              </span>
              <a
                href={h.fileUrl}
                target="_blank"
                rel="noreferrer"
                className="pointer-events-auto mt-1 block truncate text-[9px] text-white/40 hover:text-white/70"
              >
                {h.author} · {h.license}
              </a>
            </figcaption>
          </motion.figure>
        ))}
      </div>

      {/* title block, overlapping the panels */}
      <div className="relative z-10 mx-auto -mt-[30vh] max-w-7xl px-6 pb-16">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6, duration: 0.8, ease }}
          className="flex items-end gap-5"
        >
          <motion.div
            className="hidden shrink-0 sm:block"
            animate={{ y: [0, -18, 0] }}
            transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
          >
            <Basketball size={96} />
          </motion.div>
          <div>
            <p className="text-xs font-medium uppercase tracking-[0.35em] text-[#F07A1A]">Basketball Lab presents</p>
            <h1 className="mt-2 font-display text-6xl font-extrabold uppercase leading-[0.85] tracking-tight drop-shadow-[0_6px_30px_rgba(0,0,0,0.8)] sm:text-8xl lg:text-[9rem]">
              NBA Value
              <br />
              <span className="bg-gradient-to-r from-[#FFB054] via-[#F07A1A] to-[#FFB054] bg-clip-text text-transparent">
                Calculator
              </span>
            </h1>
          </div>
        </motion.div>
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.9 }}
          className="mt-8 flex flex-wrap items-center gap-4"
        >
          <p className="max-w-xl text-lg text-muted">
            Every player since 1996-97, scored on what they&apos;d cost in a trade, rated in stars, and checked against real deals.
          </p>
          <Link
            href={`/board?season=${latestSeason}`}
            className="group inline-flex items-center gap-2 rounded-full bg-[#F07A1A] px-6 py-3 font-medium text-bg transition hover:bg-[#FFB054]"
          >
            Open the {latestSeason} board
            <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" aria-hidden />
          </Link>
        </motion.div>
      </div>
    </section>
  );
}
