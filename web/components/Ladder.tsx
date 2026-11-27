"use client";
// CDC žebřík: proč tento stupeň – a proč ne vyšší / nižší. Každá příčka = kritérium + důkaz z textu.
import type { Evidence, LadderRung } from "@/lib/types";
import { GradeBadge } from "./Grade";

export default function Ladder({ rungs, onPick }: { rungs: LadderRung[]; onPick: (e: Evidence) => void }) {
  return (
    <section className="card pad" aria-labelledby="ladder-h">
      <h2 id="ladder-h">Proč tento stupeň? (CDC žebřík)</h2>
      <ol className="trace" style={{ listStyle: "none", paddingLeft: 0 }}>
        {[...rungs].reverse().map((r) => (
          <li key={r.grade} style={{ display: "flex", gap: 10, alignItems: "flex-start", padding: "6px 0",
            borderTop: "1px solid var(--border)", background: r.is_proposed ? "var(--surface-2)" : undefined }}>
            <span style={{ width: 22, textAlign: "center", fontWeight: 700,
              color: r.status === "doloženo" ? "var(--ok)" : r.status === "nenalezeno" ? "var(--muted)" : "var(--muted)" }}
              aria-label={r.status}>
              {r.status === "doloženo" ? "✓" : r.status === "nenalezeno" ? "✗" : "·"}
            </span>
            <GradeBadge g={r.grade} />
            <div style={{ flex: 1 }}>
              <div>{r.criterion} {r.is_proposed && <strong>← návrh</strong>}</div>
              {r.evidence ? (
                <button className="quote" style={{ display: "block", width: "100%", textAlign: "left", border: 0 }} onClick={() => onPick(r.evidence!)}>
                  „{r.evidence.quote.slice(0, 160)}{r.evidence.quote.length > 160 ? "…" : ""}“
                </button>
              ) : (
                <div className="small muted">{r.status === "nenalezeno" ? "V dokumentaci nenalezeno → vyšší stupeň nelze doložit." : "Není podmínkou pro navržený stupeň."}</div>
              )}
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
