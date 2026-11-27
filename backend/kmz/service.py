"""Servisní vrstva: načte případy, spočítá predikce (cache), poskládá data pro web a FHIR.

Web (Vercel) volá API (Raspberry Pi) – formát odpovědí je kontrakt, viz web/lib/types.ts.
"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from . import cdc, fhir, signals, store
from .parser import Case, iter_cases, load_case
from .rules import classify as rules_classify
from .rules import get_rules, ladder
from .schemas import Prediction

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("KMZ_DATA", ROOT / "data" / "raw" / "synthetic"))
METHOD = os.getenv("KMZ_METHOD", "rules")  # rules | ensemble  (ensemble volá LLM – pomalé, předpočítej)
PRECOMPUTED = Path(os.getenv("KMZ_PRECOMPUTED", ROOT / "data" / "processed" / "predictions_ensemble.jsonl"))


class Service:
    def __init__(self, data_dir: str | Path = DATA_DIR):
        self.data_dir = Path(data_dir)
        self._lock = threading.Lock()
        self.reload()

    # ------------------------------------------------------------ lifecycle
    def reload(self, rules: bool = False) -> None:
        if rules:
            get_rules(reload=True)
            signals.get_cfg(reload=True)
        cases = {c.case_id: c for c in iter_cases(self.data_dir)}
        pre = self._load_precomputed() if METHOD != "rules" else {}
        preds = {cid: pre.get(cid) or rules_classify(c) for cid, c in cases.items()}
        sig = {}
        for cid, c in cases.items():
            sig[cid] = signals.compute(c, signals.documented_terms_for(preds[cid]))
        with self._lock:
            self.cases, self.preds, self.sig = cases, preds, sig

    def _load_precomputed(self) -> dict[str, Prediction]:
        if not PRECOMPUTED.exists():
            return {}
        out = {}
        for line in PRECOMPUTED.read_text(encoding="utf-8").splitlines():
            p = Prediction.model_validate_json(line)
            out[p.case_id] = p
        return out

    def add_case(self, path: Path) -> str:
        c = load_case(path)
        p = rules_classify(c)
        with self._lock:
            self.cases[c.case_id] = c
            self.preds[c.case_id] = p
            self.sig[c.case_id] = signals.compute(c, signals.documented_terms_for(p))
        return c.case_id

    # ------------------------------------------------------------ views
    def _row(self, cid: str, reviews: dict) -> dict:
        c, p = self.cases[cid], self.preds[cid]
        r = reviews.get(cid)
        alerts = self.sig[cid]["alerts"]
        lead = next((a.lead_hours for a in alerts if a.lead_hours is not None), None)
        return {
            **c.summary(),
            "grade": p.grade, "confidence": p.confidence, "needs_review": p.needs_review, "abstain": p.abstain,
            "alternatives": [a.grade for a in p.alternatives], "cci": p.cci,
            "n_complications": len([x for x in p.complications if x.grade != "0"]),
            "top_complication": max(p.complications, key=lambda x: cdc.rank(x.grade)).label if p.complications else None,
            "n_flags": len(p.flags), "critical_flags": sum(f.severity == "critical" for f in p.flags),
            "n_alerts": len(alerts), "first_alert_day": alerts[0].day if alerts else None, "lead_hours": lead,
            "review": {"action": r["action"], "grade": r["grade"], "reviewer": r["reviewer"], "ts": r["ts"]} if r else None,
            "final_grade": (r["grade"] if r and r["action"] == "correct" and r["grade"] else p.grade),
            "method": p.method,
        }

    def list_cases(self) -> list[dict]:
        reviews = store.latest_reviews()
        rows = [self._row(cid, reviews) for cid in self.cases]
        # fronta: nerevidované & nejisté první, pak kritické příznaky, pak vyšší stupeň
        rows.sort(key=lambda r: (r["review"] is not None, not r["abstain"], not r["needs_review"], -r["critical_flags"],
                                 r["confidence"], -cdc.rank(r["grade"]), r["case_id"]))
        return rows

    def case_detail(self, cid: str, until_hours: float | None = None) -> dict:
        c = self.cases[cid]
        if until_hours is not None:  # real-time replay: stav dokumentace k času t
            c = c.until(until_hours)
            p = rules_classify(c)
            sig = signals.compute(c, signals.documented_terms_for(self.preds[cid]))
        else:
            p, sig = self.preds[cid], self.sig[cid]
        risks, risk_score = signals.risk_factors(c)
        hist = store.history(cid)
        return {
            "case": c.summary(),
            "prediction": p.model_dump(),
            "documents": [{"doc_id": d.doc_id, "type": d.type, "label": d.label, "day": d.day, "hours": d.hours,
                           "when": d.when, "text": d.text, "meta": d.meta} for d in c.documents],
            "signals": {"enabled": sig["enabled"], "timeline": sig["timeline"], "alerts": [a.model_dump() for a in sig["alerts"]]},
            "risk": {"score": risk_score, "factors": [r.model_dump() for r in risks]},
            "audit": hist,
            "ladder": ladder(c, p),
            "grade_descriptions": cdc.GRADE_DESCRIPTIONS_CS,
            "replay_until_hours": until_hours,
            "max_hours": max((d.hours for d in self.cases[cid].documents), default=0),
        }

    def fhir_bundle(self, cid: str, patient_id: str | None = None, include_patient: bool = True) -> dict:
        c, p = self.cases[cid], self.preds[cid]
        risks, _ = signals.risk_factors(c)
        hist = [h for h in store.history(cid) if h["action"] in ("confirm", "correct", "unclear")]
        return fhir.to_bundle(c, p, self.sig[cid]["alerts"], risks, hist[-1] if hist else None,
                              patient_id=patient_id, include_patient=include_patient)

    def mdtcore_section(self, cid: str, patient_id: str | None = None) -> dict:
        from .interop import mdtcore_section

        return mdtcore_section(self.cases[cid], self.preds[cid], self.sig[cid]["alerts"], patient_id)

    def review(self, cid: str, action: str, grade: str | None, reason: str, reviewer: str) -> dict:
        p = self.preds[cid]
        return store.add(cid, action, grade if action == "correct" else p.grade, p.grade, p.method, reason, reviewer)

    def stats(self) -> dict:
        rows = self.list_cases()
        dist = {g: 0 for g in cdc.GRADES}
        for r in rows:
            dist[r["final_grade"]] += 1
        leads = [r["lead_hours"] for r in rows if r["lead_hours"] is not None]
        reviewed = [r for r in rows if r["review"]]
        corrected = [r for r in reviewed if r["review"]["action"] == "correct"]
        return {
            "n_cases": len(rows), "grade_distribution": dist,
            "needs_review": sum(r["needs_review"] for r in rows), "abstain": sum(r["abstain"] for r in rows),
            "with_alerts": sum(r["n_alerts"] > 0 for r in rows),
            "median_lead_hours": sorted(leads)[len(leads) // 2] if leads else None,
            "reviewed": len(reviewed), "corrected": len(corrected),
            "agreement_with_doctor": round(1 - len(corrected) / len(reviewed), 3) if reviewed else None,
            "mean_cci": round(sum(r["cci"] for r in rows) / len(rows), 1) if rows else 0,
        }

    def showcase_ids(self, n: int = 40) -> list[str]:
        """Pestrý výběr pro demo: každý stupeň + nejisté + s alerty."""
        rows = self.list_cases()
        pick: list[str] = []
        for g in cdc.GRADES:
            pick += [r["case_id"] for r in rows if r["grade"] == g][:4]
        pick += [r["case_id"] for r in rows if r["needs_review"]][:8]
        pick += [r["case_id"] for r in rows if r["n_alerts"]][:8]
        seen, out = set(), []
        for x in pick:
            if x not in seen:
                seen.add(x)
                out.append(x)
        return out[:n]

    def feedback_csv(self) -> str:
        lines = ["case_id,model_grade,doctor_action,doctor_grade,reason,reviewer,ts"]
        for r in store.all_rows():
            reason = (r["reason"] or "").replace('"', "'")
            lines.append(f'{r["case_id"]},{r["model_grade"]},{r["action"]},{r["grade"] or ""},"{reason}",{r["reviewer"]},{r["ts"]}')
        return "\n".join(lines)


def dump_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)
