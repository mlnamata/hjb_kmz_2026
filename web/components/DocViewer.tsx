"use client";
// Chronologická dokumentace se zvýrazněnými citacemi (důkazy). Klik na citaci jinde => scroll sem.
import { useEffect, useRef } from "react";
import type { DocumentT, Evidence } from "@/lib/types";

function highlight(text: string, spans: { start: number; end: number; active: boolean }[]) {
  const sorted = spans.filter((x) => x.start != null && x.end != null && x.end > x.start).sort((a, b) => a.start - b.start);
  // překrývající se citace sloučit (jinak by se aktivní citace mohla ztratit); aktivní = kterákoli sloučená je aktivní
  const merged: { start: number; end: number; active: boolean }[] = [];
  for (const sp of sorted) {
    const last = merged[merged.length - 1];
    if (last && sp.start < last.end) {
      last.end = Math.max(last.end, sp.end);
      last.active = last.active || sp.active;
    } else merged.push({ ...sp });
  }
  const out: React.ReactNode[] = [];
  let pos = 0;
  merged.forEach((sp, i) => {
    out.push(text.slice(pos, sp.start));
    out.push(<mark key={i} className={sp.active ? "active" : ""} data-active={sp.active ? "1" : undefined}>{text.slice(sp.start, sp.end)}</mark>);
    pos = sp.end;
  });
  out.push(text.slice(pos));
  return out;
}

export default function DocViewer({ docs, evidence, active }: { docs: DocumentT[]; evidence: Evidence[]; active: Evidence | null }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!active || !ref.current) return;
    const el = ref.current.querySelector(`[data-doc="${active.doc_id}"] mark[data-active="1"]`) || ref.current.querySelector(`[data-doc="${active.doc_id}"]`);
    el?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [active]);

  const byDoc = new Map<string, Evidence[]>();
  evidence.forEach((e) => byDoc.set(e.doc_id, [...(byDoc.get(e.doc_id) || []), e]));

  return (
    <div className="docs" ref={ref}>
      {docs.filter((d) => d.text).map((d) => {
        const evs = byDoc.get(d.doc_id) || [];
        return (
          <article key={d.doc_id} className={`doc${active?.doc_id === d.doc_id ? " focus" : ""}`} data-doc={d.doc_id}>
            <div className="h">
              <strong style={{ color: "var(--text)" }}>{d.label}</strong>
              <span>{d.when}</span>
              {evs.length > 0 && <span className="tag warn">{evs.length}× důkaz</span>}
            </div>
            <pre>
              {highlight(d.text, evs.filter((e) => e.start != null).map((e) => ({
                start: e.start as number, end: e.end as number,
                active: !!active && active.doc_id === e.doc_id && active.start === e.start,
              })))}
            </pre>
          </article>
        );
      })}
    </div>
  );
}
