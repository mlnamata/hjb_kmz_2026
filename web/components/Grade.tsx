import type { Grade } from "@/lib/types";

export function GradeBadge({ g, large = false, title }: { g: Grade; large?: boolean; title?: string }) {
  return (
    <span className={`grade g-${g}${large ? " lg" : ""}`} title={title ?? `Clavien–Dindo ${g}`}>
      {g === "0" ? "0" : g}
    </span>
  );
}

export function Confidence({ v }: { v: number }) {
  const pct = Math.round(v * 100);
  const color = v >= 0.8 ? "var(--ok)" : v >= 0.5 ? "var(--warn)" : "var(--crit)";
  return (
    <span className="conf" title={`Jistota modelu ${pct} %`}>
      <span className="bar" aria-hidden>
        <i style={{ width: `${pct}%`, background: color }} />
      </span>
      <span className="small">{pct} %</span>
    </span>
  );
}

export const gradeColor = (g: Grade) =>
  ({ "0": "var(--g0)", I: "var(--g1)", II: "var(--g2)", IIIa: "var(--g3a)", IIIb: "var(--g3b)", IVa: "var(--g4a)", IVb: "var(--g4b)", V: "var(--g5)" })[g];
