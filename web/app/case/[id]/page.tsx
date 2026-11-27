"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import DocViewer from "@/components/DocViewer";
import EkgTimeline from "@/components/EkgTimeline";
import Ladder from "@/components/Ladder";
import { Confidence, GradeBadge } from "@/components/Grade";
import ReviewPanel from "@/components/ReviewPanel";
import { fetchCase, fhirUrl, type Source } from "@/lib/api";
import type { CaseDetail, Complication, Evidence } from "@/lib/types";

export default function CasePage() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<CaseDetail | null>(null);
  const [source, setSource] = useState<Source>("demo");
  const [err, setErr] = useState<string | null>(null);
  const [active, setActive] = useState<Evidence | null>(null);
  const [now, setNow] = useState<number | null>(null); // replay čas v hodinách; null = celá hospitalizace
  const [playing, setPlaying] = useState(false);

  const load = useCallback(() => {
    fetchCase(id).then((r) => { setD(r.data); setSource(r.source); }).catch((e) => setErr(String(e.message || e)));
  }, [id]);
  useEffect(load, [load]);

  // replay začíná příjmem (ne ambulantními záznamy měsíce předem)
  const minH = useMemo(() => (d ? Math.min((d.case.admission_day ?? -1) * 24, 0) : 0), [d]);
  const maxH = d?.max_hours ?? 0;

  useEffect(() => {
    if (!playing) return;
    const t = setInterval(() => {
      setNow((n) => {
        const next = (n ?? 0) + 12;
        if (next >= maxH) { setPlaying(false); return null; }
        return next;
      });
    }, 700);
    return () => clearInterval(t);
  }, [playing, maxH]);

  if (err) return <div className="card pad">Případ nelze načíst: {err}. <Link href="/">Zpět na frontu</Link></div>;
  if (!d) return <div className="card pad muted">Načítám {id}…</div>;

  const p = d.prediction;
  const t = now ?? Infinity;
  const docs = d.documents.filter((x) => x.hours <= t);
  const alerts = d.signals.alerts.filter((a) => a.hours <= t);
  const visibleComps = p.complications.filter((c) => {
    const first = Math.min(...c.evidence.map((e) => e.day));
    return now == null || first * 24 <= t;
  });
  const allEvidence: Evidence[] = [
    ...p.complications.flatMap((c) => c.evidence),
    ...d.signals.alerts.flatMap((a) => a.signals.map((s) => s.evidence)),
    ...d.risk.factors.flatMap((r) => (r.evidence ? [r.evidence] : [])),
    ...(d.ladder || []).flatMap((r) => (r.evidence ? [r.evidence] : [])),
  ];
  const fhir = fhirUrl(d.case.case_id);
  const RANK = ["0", "I", "II", "IIIa", "IIIb", "IVa", "IVb", "V"];
  const shownGrade = (now == null ? p.grade : visibleComps.reduce((g, c) => (RANK.indexOf(c.grade) > RANK.indexOf(g) ? c.grade : g), "0" as typeof p.grade));
  const dayLabel = (h: number) => `D${h >= 0 ? "+" : ""}${Math.floor(h / 24)}`;
  const pick = (c: Complication) => setActive(c.evidence[0] ?? null);

  return (
    <div className="grid">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div>
          <Link href="/" className="small">← fronta</Link>
          <h1 style={{ margin: "4px 0 0", fontSize: 22 }}>
            {d.case.case_id} <span className="muted small">· {d.case.sex === "F" ? "žena" : d.case.sex === "M" ? "muž" : ""} {d.case.age} let · {d.case.operation}</span>
          </h1>
        </div>
        <div className="row">
          {fhir ? <a className="btn" href={fhir} target="_blank" rel="noreferrer">FHIR R4 Bundle ↗</a> : <span className="small muted">FHIR export: připojte API (⚙)</span>}
        </div>
      </div>

      {/* 1) Odpověď do 5 sekund: stupeň, kdy, jistota */}
      <section className="card pad" aria-label="Návrh stupně">
        <div className="row" style={{ alignItems: "flex-start", gap: 20 }}>
          <div style={{ textAlign: "center" }}>
            <GradeBadge g={shownGrade} large />
            <div className="small muted">{now == null ? "Clavien–Dindo" : `průběžně k ${dayLabel(now)}`}</div>
          </div>
          <div style={{ flex: 1, minWidth: 240 }}>
            <div style={{ fontSize: 17, fontWeight: 600 }}>{d.grade_descriptions[shownGrade]}</div>
            <div className="row small" style={{ marginTop: 6 }}>
              <Confidence v={p.confidence} />
              {p.abstain && <span className="tag crit">Model stupeň nepřiděluje – rozhodne lékař</span>}
              {p.needs_review && !p.abstain && <span className="tag warn">doporučena revize</span>}
              {p.alternatives.map((a) => <span key={a.grade} className="tag" title={a.reason}>alternativa: {a.grade}</span>)}
              <span className="tag" title="Comprehensive Complication Index (0–100)">CCI {p.cci}</span>
              <span className="muted">metoda {p.method}</span>
            </div>
            {p.flags.length > 0 && (
              <ul className="trace" style={{ marginTop: 8 }}>
                {p.flags.map((f, i) => (
                  <li key={i}><span className={`tag ${f.severity === "critical" ? "crit" : f.severity === "warn" ? "warn" : ""}`}>{f.severity}</span> {f.message}</li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </section>

      <ReviewPanel caseId={d.case.case_id} modelGrade={p.grade} audit={d.audit} onSaved={load} />

      {/* 2) Hospitalizace bez čtení 30 stran */}
      <section className="card pad" aria-label="Průběh hospitalizace">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <h2>Průběh hospitalizace</h2>
          <div className="row small">
            <button className="btn" onClick={() => { setNow(now ?? minH); setPlaying(!playing); }}>{playing ? "❚❚ Pauza" : "▶ Přehrát den po dni"}</button>
            {now != null && <button className="btn ghost" onClick={() => { setNow(null); setPlaying(false); }}>Celá hospitalizace</button>}
          </div>
        </div>
        <EkgTimeline admission={d.case.admission_day ?? -2} discharge={d.case.discharge_day ?? Math.ceil(maxH / 24)}
          complications={visibleComps} alerts={alerts} nowHours={now} confidence={p.confidence} onPick={pick} />
        <label className="small muted" htmlFor="replay">Replay dokumentace: {now == null ? "celá hospitalizace" : `stav k ${dayLabel(now)} (${docs.length} dokumentů)`}</label>
        <input id="replay" type="range" min={minH} max={maxH} step={6} value={now ?? maxH}
          onChange={(e) => { setPlaying(false); const v = Number(e.target.value); setNow(v >= maxH ? null : v); }} />
        {alerts.length > 0 && (
          <div className="grid" style={{ marginTop: 10 }}>
            {alerts.map((a) => (
              <div key={a.id} className="card pad alert-box">
                <div className="row" style={{ justifyContent: "space-between" }}>
                  <strong>⚠ {a.title}: {a.suspected}</strong>
                  <span className="small">
                    skóre {a.score}
                    {a.lead_hours != null && a.lead_hours > 0 && <> · <strong>o {Math.round(a.lead_hours)} h dřív</strong> než první zápis lékaře</>}
                  </span>
                </div>
                <div className="chips" style={{ marginTop: 6 }}>
                  {a.signals.map((s, i) => (
                    <button key={i} className="btn" style={{ padding: "2px 8px", fontSize: 12 }} onClick={() => setActive(s.evidence)} title={s.evidence.quote}>{s.label}</button>
                  ))}
                </div>
              </div>
            ))}
            {!d.signals.enabled && <div className="small muted">Alerty jsou vypnuté (config/signals.yaml).</div>}
          </div>
        )}
      </section>

      <div className="detail">
        <div className="grid" style={{ alignContent: "start" }}>
          {/* 3) Kde je AI nejistá a proč */}
          <section className="card pad" aria-label="Komplikace a důkazy">
            <h2>Komplikace a důkazy ({visibleComps.filter((c) => c.grade !== "0").length})</h2>
            {visibleComps.length === 0 && <p className="muted small">Žádná komplikace{now != null ? " k tomuto času" : ""}.</p>}
            {visibleComps.map((c) => (
              <div key={c.id} className="comp">
                <div className="row" style={{ justifyContent: "space-between" }}>
                  <div className="row"><GradeBadge g={c.grade} /> <strong>D+{c.day} · {c.label}</strong></div>
                  <span className="small muted">{c.source === "catalog" ? "pravidlo" : c.source === "llm" ? "LLM" : c.source}</span>
                </div>
                <div className="small" style={{ margin: "4px 0" }}>{c.rationale}</div>
                {c.borderline.length > 0 && <div className="small"><span className="tag warn">sporné: {c.borderline.join(", ")}</span></div>}
                {c.evidence.map((e, i) => (
                  <div key={i} className={`quote${e.verified ? "" : " unverified"}`} role="button" tabIndex={0}
                    onClick={() => setActive(e)} onKeyDown={(k) => k.key === "Enter" && setActive(e)}>
                    „{e.quote}“ <span className="muted">— [{e.evidence_id ?? e.doc_id}] {e.doc_type.split(".")[1] ?? e.doc_type}, {e.when}{e.verified ? "" : " · CITACE NEOVĚŘENA"}</span>
                  </div>
                ))}
              </div>
            ))}
          </section>

          {d.ladder && <Ladder rungs={d.ladder} onPick={setActive} />}

          <section className="card pad" aria-label="Rizika při příjmu">
            <h2>Rizika při příjmu (skóre {d.risk.score})</h2>
            <div className="chips">
              {d.risk.factors.map((r) => (
                <button key={r.key} className="btn" style={{ padding: "2px 8px", fontSize: 12 }} onClick={() => r.evidence && setActive(r.evidence)}>
                  {r.label}{r.value !== "ano" ? `: ${r.value}` : ""}
                </button>
              ))}
              {d.risk.factors.length === 0 && <span className="small muted">bez zvláštních rizik</span>}
            </div>
          </section>

          <details className="card pad">
            <summary><strong>Jak model uvažoval</strong> (reasoning trace)</summary>
            <ol className="trace">{p.reasoning_trace.map((t, i) => <li key={i}>{t}</li>)}</ol>
          </details>
          <p className="disclaimer">Zdroj: {source === "live" ? "živé API" : "demo data"} · Podpůrný nástroj, ne diagnostika. Stupeň vždy potvrzuje lékař.</p>
        </div>

        <section className="card" aria-label="Dokumentace">
          <div className="pad" style={{ paddingBottom: 6 }}>
            <h2>Dokumentace ({docs.length})</h2>
            <div className="small muted">Žlutě = text, ze kterého model usuzuje. Klikněte na citaci vlevo.</div>
          </div>
          <DocViewer docs={docs} evidence={allEvidence} active={active} />
        </section>
      </div>
    </div>
  );
}
