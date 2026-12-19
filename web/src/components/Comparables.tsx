"use client";

import { motion } from "motion/react";
import { fmt, type Comparable } from "@/lib/api";
import { team } from "@/lib/teams";

function picksText(c: Comparable) {
  const parts: string[] = [];
  if (c.first_round_picks) parts.push(`${c.first_round_picks} first${c.first_round_picks > 1 ? "s" : ""}`);
  if (c.second_round_picks) parts.push(`${c.second_round_picks} second${c.second_round_picks > 1 ? "s" : ""}`);
  return parts.length ? parts.join(" + ") : "No picks";
}

export default function Comparables({ items }: { items: Comparable[] }) {
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {items.map((c, i) => {
        const from = team(c.from_team);
        const to = team(c.to_team);
        return (
          <motion.article
            key={c.trade_id}
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-60px" }}
            transition={{ delay: i * 0.06, duration: 0.45 }}
            className="flex flex-col rounded-3xl border border-line bg-surface/70 p-6"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0">
                <p className="text-xs text-muted tabular">{c.season}</p>
                <h3 className="truncate font-display text-2xl font-bold leading-tight">{c.main_player}</h3>
              </div>
              <span className="shrink-0 rounded-full bg-white/[0.06] px-2.5 py-1 text-[11px] text-muted tabular" title="Similarity distance from the model. Lower means closer.">
                dist {c.similarity_score.toFixed(3)}
              </span>
            </div>

            <div className="mt-4 flex items-center gap-2 text-xs font-semibold">
              <span className="rounded-md px-2 py-1" style={{ background: from.base, boxShadow: `inset 0 -2px 0 ${from.accent}` }}>
                {c.from_team}
              </span>
              <span className="text-dim" aria-label="traded to">
                →
              </span>
              <span className="rounded-md px-2 py-1" style={{ background: to.base, boxShadow: `inset 0 -2px 0 ${to.accent}` }}>
                {c.to_team}
              </span>
              <span className="ml-auto font-normal text-muted">Age {fmt.int(c.player_age)}</span>
            </div>

            <div className="mt-4 grid grid-cols-4 gap-2 border-y border-line py-3 text-center">
              {[
                ["PTS", fmt.num(c.pts)],
                ["REB", fmt.num(c.reb)],
                ["AST", fmt.num(c.ast)],
                ["NET", fmt.signed(c.net_rating)],
              ].map(([k, v]) => (
                <div key={k}>
                  <p className="text-[10px] uppercase tracking-wider text-dim">{k}</p>
                  <p className="font-display text-xl font-bold tabular">{v}</p>
                </div>
              ))}
            </div>

            <p className="mt-4 text-[11px] uppercase tracking-wider text-dim">Price paid</p>
            <p className="mt-1 text-sm">
              <span className="text-gold">{picksText(c)}</span>
              {c.notable_players_paid && <span className="text-muted"> · {c.notable_players_paid.replaceAll(";", ",")}</span>}
            </p>
            {c.context && <p className="mt-4 text-sm leading-relaxed text-muted">{c.context}</p>}
          </motion.article>
        );
      })}
    </div>
  );
}
