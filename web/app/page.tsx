"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Confidence, GradeBadge } from "@/components/Grade";
import { fetchCases, fetchStats, type Source } from "@/lib/api";
import { GRADES, type CaseRow, type Stats } from "@/lib/types";

type Filter = "queue" | "all" | "alerts" | "reviewed";

export default function QueuePage() {
  const [rows, setRows] = useState<CaseRow[] | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [source, setSource] = useState<Source>("demo");
  const [err, setErr] = useState<string | null>(null);
  const [filter, setFilter] = useState<Filter>("queue");
  const [q, setQ] = useState("");

  useEffect(() => {
    fetchCases().then((r) => { setRows(r.data); setSource(r.source); }).catch((e) => setErr(String(e.message || e)));
    fetchStats().then((r) => setStats(r.data)).catch(() => {});
  }, []);

  const shown = useMemo(() => {
    if (!rows) return [];
    let r = rows;
    if (filter === "queue") r = r.filter((x) => !x.review && (x.needs_review || x.abstain || x.critical_flags > 0));
    if (filter === "alerts") r = r.filter((x) => x.n_alerts > 0);
    if (filter === "reviewed") r = r.filter((x) => x.review);
    if (q.trim()) {
      const s = q.toLowerCase();
      r = r.filter((x) => x.case_id.toLowerCase().includes(s) || (x.top_complication || "").toLowerCase().includes(s) || x.grade.toLowerCase() === s);
    }
    return r;
  }, [rows, filter, q]);

  if (err) return <div className="card pad">Data se nepodařilo načíst: {err}. Zkontrolujte adresu API (⚙).</div>;
  if (!rows) return <div className="card pad muted">Načítám případy…</div>;

  const counts = {
    queue: rows.filter((x) => !x.review && (x.needs_review || x.abstain || x.critical_flags > 0)).length,
    all: rows.length,
    alerts: rows.filter((x) => x.n_alerts > 0).length,
    reviewed: rows.filter((x) => x.review).length,
  };

  return (
    <>
      {stats && (
        <section className="stats" aria-label="Přehled">
          <div className="card pad stat"><div className="v">{stats.n_cases}</div><div className="l">hospitalizací</div></div>
          <div className="card pad stat"><div className="v">{stats.needs_review}</div><div className="l">k revizi lékařem ({Math.round((stats.needs_review / stats.n_cases) * 100)} %)</div></div>
          <div className="card pad stat"><div className="v">{stats.with_alerts}</div><div className="l">s včasným varováním</div></div>
          <div className="card pad stat"><div className="v">{stats.median_lead_hours != null ? `${stats.median_lead_hours} h` : "–"}</div><div className="l">medián předstihu alertu</div></div>
          <div className="card pad stat"><div className="v">{stats.agreement_with_doctor != null ? `${Math.round(stats.agreement_with_doctor * 100)} %` : "–"}</div><div className="l">shoda s lékařem ({stats.reviewed} revizí)</div></div>
          <div className="card pad stat">
            <div className="row" style={{ gap: 4 }}>
              {GRADES.map((g) => (
                <span key={g} title={`${g}: ${stats.grade_distribution[g]}`} style={{ display: "inline-flex", flexDirection: "column", alignItems: "center" }}>
                  <GradeBadge g={g} />
                  <span className="small muted">{stats.grade_distribution[g]}</span>
                </span>
              ))}
            </div>
            <div className="l">rozložení stupňů</div>
          </div>
        </section>
      )}

      <section className="card">
        <div className="pad row" style={{ justifyContent: "space-between" }}>
          <div className="row" role="tablist" aria-label="Filtr">
            {(["queue", "all", "alerts", "reviewed"] as Filter[]).map((f) => (
              <button key={f} role="tab" aria-selected={filter === f} className={`btn ${filter === f ? "primary" : ""}`} onClick={() => setFilter(f)}>
                {{ queue: "K revizi", all: "Všechny", alerts: "S alertem", reviewed: "Zrevidované" }[f]} ({counts[f]})
              </button>
            ))}
          </div>
          <div style={{ minWidth: 220 }}>
            <label className="small muted" htmlFor="q">Hledat (ID, komplikace, stupeň)</label>
            <input id="q" type="text" value={q} onChange={(e) => setQ(e.target.value)} placeholder="např. píštěl, IIIb, SYN-0008" />
          </div>
        </div>
        <div className="tablewrap">
          <table className="queue">
            <thead>
              <tr>
                <th>Případ</th>
                <th>Návrh</th>
                <th>Jistota</th>
                <th className="hide-sm">Hlavní komplikace</th>
                <th className="hide-sm">Operace</th>
                <th>Alert</th>
                <th>Stav</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((r) => (
                <tr key={r.case_id}>
                  <td><Link href={`/case/${r.case_id}`}>{r.case_id}</Link><div className="small muted">{r.sex === "F" ? "žena" : r.sex === "M" ? "muž" : ""} {r.age ?? ""}</div></td>
                  <td>
                    <GradeBadge g={r.final_grade} />{" "}
                    {r.alternatives.length > 0 && <span className="small muted">nebo {r.alternatives.join(", ")}</span>}
                    {r.abstain && <span className="tag crit">neurčeno</span>}
                  </td>
                  <td><Confidence v={r.confidence} /></td>
                  <td className="hide-sm small">{r.top_complication ?? <span className="muted">bez komplikace</span>}</td>
                  <td className="hide-sm small muted">{r.operation}</td>
                  <td className="small">{r.n_alerts > 0 ? <span className="tag warn">D+{r.first_alert_day}{r.lead_hours != null && r.lead_hours > 0 ? ` · −${Math.round(r.lead_hours)} h` : ""}</span> : "–"}</td>
                  <td className="small">
                    {r.review ? (
                      <span className={`tag ${r.review.action === "correct" ? "warn" : r.review.action === "confirm" ? "ok" : ""}`}>
                        {{ confirm: "potvrzeno", correct: "opraveno", unclear: "nejasné" }[r.review.action]}
                      </span>
                    ) : r.critical_flags > 0 ? <span className="tag crit">zkontrolovat</span> : r.needs_review ? <span className="tag warn">k revizi</span> : <span className="muted">čeká</span>}
                  </td>
                </tr>
              ))}
              {shown.length === 0 && (
                <tr><td colSpan={7} className="muted pad">Nic k zobrazení. {filter === "queue" ? "Fronta je prázdná – všechny nejisté případy jsou zrevidované." : ""}</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
      <p className="disclaimer">
        Zdroj dat: {source === "live" ? "živé API" : `statická demo data (ukázkový výběr ${rows.length} případů; statistiky za celý dataset)`} · Podpůrný nástroj, ne diagnostika – návrh stupně vždy potvrzuje lékař.
        Fronta řadí nejisté případy jako první.
      </p>
    </>
  );
}
