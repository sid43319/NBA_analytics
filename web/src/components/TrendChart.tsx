"use client";

import { useState } from "react";
import Link from "next/link";
import { motion } from "motion/react";
import type { SeasonRow } from "@/lib/api";
import { tierStyle } from "@/lib/teams";

// Trade score by season, current season highlighted. Hover shows the value.
export default function TrendChart({ seasons, current, accent }: { seasons: SeasonRow[]; current: string; accent: string }) {
  const [hover, setHover] = useState<number | null>(null);
  const W = 640;
  const H = 220;
  const pad = { l: 34, r: 16, t: 20, b: 34 };
  const n = seasons.length;
  const x = (i: number) => pad.l + (n === 1 ? (W - pad.l - pad.r) / 2 : (i * (W - pad.l - pad.r)) / (n - 1));
  const y = (v: number) => pad.t + (1 - v / 100) * (H - pad.t - pad.b);
  const pts = seasons.map((s, i) => [x(i), y(s.trade_score)] as const);
  const line = pts.map(([px, py], i) => `${i ? "L" : "M"}${px},${py}`).join(" ");
  const area = `${line} L${x(n - 1)},${y(0)} L${x(0)},${y(0)} Z`;
  const shown = hover ?? seasons.findIndex((s) => s.season === current);

  return (
    <div className="relative">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Trade score by season">
        <defs>
          <linearGradient id="trend-fill" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor={accent} stopOpacity="0.35" />
            <stop offset="100%" stopColor={accent} stopOpacity="0" />
          </linearGradient>
        </defs>
        {[25, 50, 75, 100].map((g) => (
          <g key={g}>
            <line x1={pad.l} x2={W - pad.r} y1={y(g)} y2={y(g)} stroke="rgba(255,255,255,0.06)" />
            <text x={pad.l - 8} y={y(g) + 4} textAnchor="end" className="fill-[#5c6679] text-[10px]">
              {g}
            </text>
          </g>
        ))}
        <motion.path d={area} fill="url(#trend-fill)" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.8 }} />
        <motion.path
          d={line}
          fill="none"
          stroke={accent}
          strokeWidth={2.5}
          strokeLinejoin="round"
          strokeLinecap="round"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: 1.1, ease: [0.22, 1, 0.36, 1] }}
        />
        {seasons.map((s, i) => {
          const on = s.season === current;
          return (
            <g key={s.season} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>
              <rect x={x(i) - 14} y={pad.t} width={28} height={H - pad.t - pad.b} fill="transparent" />
              <circle
                cx={x(i)}
                cy={y(s.trade_score)}
                r={on ? 6 : i === hover ? 5 : 3.5}
                fill={on ? tierStyle(s.tier).color : "#06080d"}
                stroke={on ? "#06080d" : accent}
                strokeWidth={2}
              />
              {(n <= 12 || i % 2 === 0 || on) && (
                <text x={x(i)} y={H - 12} textAnchor="middle" className={`text-[10px] ${on ? "fill-white" : "fill-[#5c6679]"}`}>
                  {s.season.slice(2)}
                </text>
              )}
            </g>
          );
        })}
      </svg>
      {shown >= 0 && seasons[shown] && (
        <div
          className="pointer-events-none absolute -translate-x-1/2 -translate-y-full rounded-lg border border-line-strong bg-surface-2 px-3 py-1.5 text-xs shadow-lg"
          style={{ left: `${(x(shown) / W) * 100}%`, top: `${(y(seasons[shown].trade_score) / H) * 100 - 4}%` }}
        >
          <span className="text-muted">{seasons[shown].season}</span>{" "}
          <span className="font-semibold tabular">{seasons[shown].trade_score.toFixed(1)}</span>
        </div>
      )}
      <div className="sr-only">
        {seasons.map((s) => (
          <Link key={s.season} href={`?season=${s.season}`}>
            {s.season}: {s.trade_score}
          </Link>
        ))}
      </div>
    </div>
  );
}
