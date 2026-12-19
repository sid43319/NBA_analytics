"use client";

import { useEffect, useRef } from "react";
import { animate, useInView } from "motion/react";

export type Stat = { label: string; value: number | null; decimals?: number; signed?: boolean; tone?: "good" | "bad" | null };

function CountUp({ value, decimals = 1, signed = false }: { value: number; decimals?: number; signed?: boolean }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });

  useEffect(() => {
    if (!inView || !ref.current) return;
    const node = ref.current;
    const controls = animate(0, value, {
      duration: 0.9,
      ease: [0.22, 1, 0.36, 1],
      onUpdate: (v) => {
        const r = Number(v.toFixed(decimals));
        node.textContent = `${signed && r > 0 ? "+" : ""}${r.toFixed(decimals)}`;
      },
    });
    return () => controls.stop();
  }, [inView, value, decimals, signed]);

  const r = Number(value.toFixed(decimals));
  return (
    <span ref={ref} className="tabular">
      {`${signed && r > 0 ? "+" : ""}${r.toFixed(decimals)}`}
    </span>
  );
}

export default function StatStrip({ stats }: { stats: Stat[] }) {
  return (
    <div className="grid grid-cols-3 gap-y-8 md:grid-cols-6">
      {stats.map((s) => (
        <div key={s.label} className="border-l border-line pl-5 first:border-0 first:pl-0 [&:nth-child(4)]:border-0 [&:nth-child(4)]:pl-0 md:[&:nth-child(4)]:border-l md:[&:nth-child(4)]:pl-5">
          <p className="text-[11px] font-medium uppercase tracking-[0.18em] text-dim">{s.label}</p>
          <p
            className={`mt-1 font-display text-5xl font-bold leading-none md:text-6xl ${
              s.tone === "good" ? "text-good" : s.tone === "bad" ? "text-bad" : ""
            }`}
          >
            {s.value == null ? <span className="text-dim">—</span> : <CountUp value={s.value} decimals={s.decimals} signed={s.signed} />}
          </p>
        </div>
      ))}
    </div>
  );
}
