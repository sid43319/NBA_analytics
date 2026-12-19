import { fmt, type SeasonRow } from "@/lib/api";

// The multipliers that turn production into trade value, so the score is explainable.
export default function ValueFactors({ row }: { row: SeasonRow }) {
  const avail = row.availability == null ? null : Math.round(row.availability * 100);
  const contractNote =
    row.salary == null || row.salary_share == null || row.fair_salary_share == null
      ? "no salary data"
      : `$${(row.salary / 1e6).toFixed(1)}M · paid ${Math.round(row.salary_share * 100)}% of a payroll, worth ${Math.round(row.fair_salary_share * 100)}%`;
  const items: { label: string; factor: number | null; note: string; wide?: boolean }[] = [
    { label: "Age", factor: row.age_factor, note: row.age == null ? "" : `${row.age} years old` },
    { label: "Availability", factor: row.durability_factor, note: avail == null ? "" : `${avail}% of games, last 3 seasons` },
    {
      label: "Trend",
      factor: row.progression_factor,
      note: row.progression_bonus == null ? "first season" : `${fmt.signed(row.progression_bonus)} PPG vs last season`,
    },
    {
      label: "Draft pedigree",
      factor: row.pedigree_factor,
      note: row.draft_pick == null ? "undrafted / no data" : `#${row.draft_pick} pick`,
    },
    { label: "Prestige", factor: row.prestige_factor, note: row.prestige_factor > 1 ? "recent All-NBA / MVP votes" : "no recent All-NBA or MVP votes" },
    { label: "Contract", factor: row.contract_factor, note: contractNote },
  ];
  return (
    <div className="mt-8 border-t border-line pt-6">
      <p className="text-xs font-medium uppercase tracking-[0.2em] text-dim">What moves the price</p>
      <ul className="mt-4 grid grid-cols-2 gap-3">
        {items.map(({ label, factor, note, wide }) => {
          const f = factor ?? 1;
          const tone = f > 1.005 ? "text-good" : f < 0.995 ? "text-bad" : "text-muted";
          return (
            <li key={label} className={`rounded-xl bg-white/[0.03] px-3 py-2.5 ${wide ? "col-span-2" : ""}`}>
              <div className="flex items-baseline justify-between">
                <span className="text-sm">{label}</span>
                <span className={`font-display text-xl font-bold tabular ${tone}`}>×{f.toFixed(2)}</span>
              </div>
              <p className="mt-0.5 truncate text-[11px] text-dim">{note}</p>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
