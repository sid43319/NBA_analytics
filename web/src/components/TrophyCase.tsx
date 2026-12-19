"use client";

import { motion } from "motion/react";
import { Award, Crown, Medal, Star, Trophy } from "lucide-react";
import type { Awards } from "@/lib/api";

function iconFor(label: string) {
  if (label === "NBA Champion") return Trophy;
  if (label.includes("MVP")) return Crown;
  if (label.startsWith("Olympic")) return Medal;
  if (label === "All-Star") return Star;
  return Award;
}

// Career awards from NBA.com, headline awards (titles, MVPs) first and gold.
export default function TrophyCase({ awards, onSeason }: { awards: Awards; onSeason?: string }) {
  const items = [...awards.career].sort((a, b) => Number(b.headline) - Number(a.headline));
  if (!items.length) {
    return <p className="text-muted">No major awards on record.</p>;
  }
  return (
    <div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {items.map((a, i) => {
          const Icon = iconFor(a.label);
          const thisSeason = onSeason ? a.seasons.includes(onSeason) : false;
          return (
            <motion.div
              key={a.label}
              initial={{ opacity: 0, y: 14 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-40px" }}
              transition={{ delay: Math.min(i, 10) * 0.04 }}
              title={a.seasons.join(", ")}
              className={`flex items-center gap-4 rounded-2xl border p-4 ${
                a.headline ? "border-gold/30 bg-gold/[0.06]" : "border-line bg-surface/70"
              } ${thisSeason ? "ring-1 ring-gold/50" : ""}`}
            >
              <span
                className={`grid h-11 w-11 shrink-0 place-items-center rounded-full ${
                  a.headline ? "bg-gold text-bg" : "bg-white/[0.06] text-muted"
                }`}
              >
                <Icon className="h-5 w-5" aria-hidden />
              </span>
              <span className="min-w-0">
                <span className="flex items-baseline gap-1.5">
                  <span className={`font-display text-3xl font-extrabold leading-none tabular ${a.headline ? "text-gold" : ""}`}>
                    {a.count}×
                  </span>
                </span>
                <span className="mt-1 block truncate text-sm">{a.label}</span>
                <span className="block truncate text-[11px] text-dim">
                  {a.seasons.length > 3 ? `${a.seasons[0]} – ${a.seasons[a.seasons.length - 1]}` : a.seasons.join(", ")}
                </span>
              </span>
            </motion.div>
          );
        })}
      </div>
      {awards.minor.length > 0 && (
        <p className="mt-4 text-sm text-dim">
          Also: {awards.minor.map((m) => `${m.count}× ${m.label}`).join(" · ")}
        </p>
      )}
    </div>
  );
}
