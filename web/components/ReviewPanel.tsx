"use client";
// Human-in-the-loop: potvrdit / opravit (jedním klikem + důvod) / nejasné. Vše jde do audit stopy.
import { useState } from "react";
import { postReview } from "@/lib/api";
import { GRADES, type AuditRow, type Grade } from "@/lib/types";
import { gradeColor } from "./Grade";

const QUICK_REASONS = [
  "Zákrok proběhl v celkové anestezii",
  "Zákrok bez celkové anestezie",
  "Pobyt na JIP jen k monitoraci",
  "Selhání více orgánů",
  "Jen profylaxe / běžná péče",
  "Komplikace mimo sledované období",
];

export default function ReviewPanel({ caseId, modelGrade, audit, onSaved }: {
  caseId: string; modelGrade: Grade; audit: AuditRow[]; onSaved: () => void;
}) {
  const [mode, setMode] = useState<"none" | "correct" | "unclear">("none");
  const [grade, setGrade] = useState<Grade | null>(null);
  const [reason, setReason] = useState("");
  const [reviewer, setReviewer] = useState(() => {
    try { return localStorage.getItem("kmz_reviewer") || "MUDr."; } catch { return "MUDr."; }
  });
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function send(action: "confirm" | "correct" | "unclear") {
    setBusy(true); setMsg(null);
    try {
      try { localStorage.setItem("kmz_reviewer", reviewer); } catch { /* ignore */ }
      await postReview(caseId, { action, grade: action === "correct" ? grade : null, reason, reviewer });
      setMsg(action === "confirm" ? "Potvrzeno a uloženo do audit stopy." : action === "correct" ? `Opraveno na ${grade}. Uloženo i s důvodem.` : "Označeno jako nejasné.");
      setMode("none"); setReason(""); onSaved();
    } catch (e) {
      setMsg(String((e as Error).message));
    } finally { setBusy(false); }
  }

  return (
    <section className="card pad" aria-labelledby="rev-h">
      <h2 id="rev-h">Rozhodnutí lékaře</h2>
      <div className="row">
        <button className="btn primary" disabled={busy} onClick={() => send("confirm")}>✓ Potvrdit {modelGrade}</button>
        <button className="btn danger" disabled={busy} onClick={() => setMode(mode === "correct" ? "none" : "correct")} aria-expanded={mode === "correct"}>✎ Opravit stupeň</button>
        <button className="btn" disabled={busy} onClick={() => setMode(mode === "unclear" ? "none" : "unclear")} aria-expanded={mode === "unclear"}>? Nejasné</button>
      </div>
      {mode !== "none" && (
        <div style={{ marginTop: 12 }} className="grid">
          {mode === "correct" && (
            <div>
              <div className="small muted" id="gsel">Správný stupeň</div>
              <div className="chips" role="group" aria-labelledby="gsel">
                {GRADES.filter((g) => g !== modelGrade).map((g) => (
                  <button key={g} className="chip" aria-pressed={grade === g} style={{ background: gradeColor(g) }} onClick={() => setGrade(g)}>{g}</button>
                ))}
              </div>
            </div>
          )}
          <div>
            <label className="small muted" htmlFor="reason">Důvod (povinný u opravy – učí model)</label>
            <div className="chips" style={{ margin: "4px 0 6px" }}>
              {QUICK_REASONS.map((r) => (
                <button key={r} className="btn" style={{ padding: "2px 8px", fontSize: 12 }} onClick={() => setReason(r)}>{r}</button>
              ))}
            </div>
            <textarea id="reason" rows={2} value={reason} onChange={(e) => setReason(e.target.value)} />
          </div>
          <div className="row">
            <div style={{ flex: 1, minWidth: 160 }}>
              <label className="small muted" htmlFor="reviewer">Kdo</label>
              <input id="reviewer" type="text" value={reviewer} onChange={(e) => setReviewer(e.target.value)} />
            </div>
            <button className="btn primary" disabled={busy || (mode === "correct" && (!grade || !reason.trim()))} onClick={() => send(mode)}>
              Uložit
            </button>
          </div>
        </div>
      )}
      {msg && <p className="small" role="status">{msg}</p>}
      {audit.length > 0 && (
        <details style={{ marginTop: 10 }}>
          <summary className="small">Audit stopa ({audit.length})</summary>
          <ul className="trace">
            {audit.map((a) => (
              <li key={a.id}>
                {new Date(a.ts).toLocaleString("cs-CZ")} · <strong>{a.reviewer}</strong> · {a.action} {a.grade ?? ""} (model {a.model_grade}, {a.model_version}) {a.reason && `– „${a.reason}“`}
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}
