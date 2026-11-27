"use client";
// "EKG hospitalizace": linka od příjmu po propuštění, každý den jeden klidný úder.
// Komplikace = špička: VÝŠKA = stupeň CDC, BARVA = stupeň, čárkovaně = nejistá.
// Trojúhelník pod linkou = alert včasného varování. Svislá čára = replay ("den po dni").
import type { Alert, Complication, Grade } from "@/lib/types";
import { GRADES } from "@/lib/types";
import { gradeColor } from "./Grade";

const W = 1000, H = 190, BASE = 120, PADL = 30, PADR = 20;

export default function EkgTimeline({
  admission, discharge, complications, alerts, nowHours, confidence, onPick,
}: {
  admission: number; discharge: number; complications: Complication[]; alerts: Alert[];
  nowHours: number | null; confidence: number; onPick?: (c: Complication) => void;
}) {
  const d0 = Math.min(admission, -1), d1 = Math.max(discharge, 1);
  const x = (day: number) => PADL + ((day - d0) / (d1 - d0 + 1)) * (W - PADL - PADR);
  const dayW = x(1) - x(0);

  let path = `M ${PADL} ${BASE}`;
  for (let d = d0; d <= d1; d++) {
    const cx = x(d) + dayW / 2;
    path += ` L ${cx - 6} ${BASE} L ${cx - 3} ${BASE - 6} L ${cx} ${BASE + 6} L ${cx + 3} ${BASE - 14} L ${cx + 6} ${BASE} `;
  }
  path += ` L ${W - PADR} ${BASE}`;

  const real = complications.filter((c) => c.grade !== "0" && c.day != null);
  const nowX = nowHours != null ? x(nowHours / 24) : null;

  return (
    <svg className="ekg" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Průběh hospitalizace s komplikacemi">
      {[admission, 0, discharge].map((d, i) => (
        <g key={i}>
          <line x1={x(d)} x2={x(d)} y1={30} y2={BASE + 40} stroke="var(--border)" strokeDasharray="3 4" />
          <text x={i === 2 ? x(d) - 3 : x(d) + 3} y={38} textAnchor={i === 2 ? "end" : "start"}>{["Příjem", "Operace", "Propuštění"][i]} (D{d >= 0 ? "+" : ""}{d})</text>
        </g>
      ))}
      <path d={path} fill="none" stroke="#0b8bd6" strokeWidth={2} strokeLinejoin="round" />
      {real.map((c) => {
        const rank = GRADES.indexOf(c.grade as Grade);
        const cx = x(c.day as number) + dayW / 2;
        const h = 16 + rank * 11;
        const col = gradeColor(c.grade);
        const unsure = confidence < 0.8 || c.borderline.length > 0;
        return (
          <g key={c.id} style={{ cursor: onPick ? "pointer" : undefined }} onClick={() => onPick?.(c)}>
            <title>{`D+${c.day}: ${c.label} → ${c.grade}`}</title>
            <path d={`M ${cx - 8} ${BASE} L ${cx - 4} ${BASE - h * 0.35} L ${cx} ${BASE - h} L ${cx + 4} ${BASE + h * 0.3} L ${cx + 8} ${BASE}`}
              fill="none" stroke={col} strokeWidth={3.5} strokeLinejoin="round" strokeDasharray={unsure ? "5 3" : undefined} />
            <circle cx={cx} cy={BASE - h} r={5} fill={col} />
            <text x={cx} y={BASE - h - 10} textAnchor="middle" style={{ fontWeight: 700, fill: col, fontSize: 13 }}>{c.grade}</text>
          </g>
        );
      })}
      {alerts.map((a) => {
        const ax = x(a.hours / 24);
        return (
          <g key={a.id}>
            <title>{`${a.title}: ${a.suspected}${a.lead_hours != null ? ` (předstih ${a.lead_hours} h)` : ""}`}</title>
            <path d={`M ${ax} ${BASE + 18} l -7 12 l 14 0 z`} fill="var(--accent)" />
            <text x={ax} y={BASE + 28} textAnchor="middle" style={{ fill: "#fff", fontSize: 10, fontWeight: 700 }}>!</text>
          </g>
        );
      })}
      {nowX != null && (
        <g>
          <rect x={nowX} y={20} width={Math.max(0, W - PADR - nowX)} height={BASE + 30} fill="var(--surface)" opacity={0.65} />
          <line x1={nowX} x2={nowX} y1={20} y2={BASE + 40} stroke="var(--accent)" strokeWidth={2} />
          <text x={nowX + 4} y={BASE + 48} style={{ fill: "var(--accent)", fontWeight: 700 }}>teď: D{(nowHours as number) >= 0 ? "+" : ""}{Math.floor((nowHours as number) / 24)}</text>
        </g>
      )}
      {Array.from({ length: d1 - d0 + 1 }, (_, i) => d0 + i).filter((d) => d % 2 === 0).map((d) => (
        <text key={d} x={x(d) + dayW / 2} y={H - 8} textAnchor="middle">{d}</text>
      ))}
    </svg>
  );
}
