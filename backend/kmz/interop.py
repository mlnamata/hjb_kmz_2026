"""Interoperabilita s MDTcore (Rakathon 2026): výstup KMZ v datových kontraktech MDTcore (ARCHITEKTURA §8).

`mdtcore_section(...)` vrátí blok „Pooperační průběh“, který může MDTcore zobrazit v podkladu pro re-MDT
(fáze „po zasedání“: kontrola a opětovné posouzení po operaci) bez znalosti KMZ:
  claims: Claim[]          {id, kind, text, citations: EvidenceId[], verification, confidence}
  red_flags: RedFlag[]     {id, rule, severity, title, description, citations (≥ 2 kde to jde), verification}
  timeline: TimelineEvent[] {date, type, label, evidence_id}
Evidence ID = `<doc_id>#<odstavec>` – stejný formát a stejné dělení odstavců jako MDTcore (`services/ai/text.py`).
Spec: docs/14_INTEROP_MDTCORE.md
"""
from __future__ import annotations

from datetime import datetime, timezone

from . import __version__, cdc
from .fhir import _dt, _sev, sid
from .parser import Case
from .schemas import Prediction

CONTRACT_VERSION = "kmz-mdtcore/1"


def _eid(e) -> str:
    return e.evidence_id or e.doc_id


def mdtcore_section(case: Case, pred: Prediction, alerts: list, patient_id: str | None = None) -> dict:
    pid = sid(patient_id or case.case_id)
    hosp = f"{pid}-hosp01"
    claims, flags, timeline = [], [], []
    top = max(pred.complications, key=lambda c: cdc.rank(c.grade), default=None)
    claims.append({
        "id": f"{hosp}-c00", "kind": "claim",
        "text": f"Nejvyšší stupeň pooperační komplikace dle Clavien–Dindo: {pred.grade}"
                + (f" ({top.label}, D+{top.day})" if top and pred.grade != "0" else " (bez komplikace)")
                + f"; CCI {pred.cci}. Návrh AI, {'čeká na potvrzení lékařem' if pred.needs_review else 'vysoká jistota'}.",
        "citations": [_eid(e) for e in (top.evidence[:3] if top else [])],
        "verification": "verified" if top and all(e.verified for e in top.evidence) else ("verified" if not top else "unverified"),
        "confidence": pred.confidence,
    })
    for k, c in enumerate(pred.complications, start=1):
        cits = [_eid(e) for e in c.evidence[:3]]
        claims.append({"id": f"{hosp}-k{k:02d}", "kind": "claim",
                       "text": f"D+{c.day}: {c.label} → Clavien–Dindo {c.grade}. {c.rationale}",
                       "citations": cits, "verification": "verified" if all(e.verified for e in c.evidence) else "unverified",
                       "confidence": pred.confidence})
        timeline.append({"date": (_dt((c.day or 0) * 24) or "")[:10], "type": "procedure" if cdc.rank(c.grade) >= 3 else "document",
                         "label": f"Komplikace {c.grade}: {c.label}", "evidence_id": cits[0] if cits else None})
        if cdc.rank(c.grade) >= cdc.rank("II"):
            flags.append({"id": f"RF-CDC:{hosp}-k{k:02d}", "rule": "RF-KMZ-CDC", "severity": _sev(c.grade),
                          "title": f"Pooperační komplikace Clavien–Dindo {c.grade}",
                          "description": f"{c.label} (D+{c.day}). {c.rationale}",
                          "citations": cits[:2], "verification": "verified" if c.evidence else "unverified"})
    for f in pred.flags:
        if f.code == "underdocumented":
            flags.append({"id": f"RF-UNDERDOC:{hosp}", "rule": "RF-KMZ-UNDERDOC", "severity": "high",
                          "title": "Komplikace jen v průběžné dokumentaci", "description": f.message,
                          "citations": [_eid(e) for e in f.evidence[:2]], "verification": "verified"})
    for n, a in enumerate(alerts, start=1):
        cits = list(dict.fromkeys(_eid(s.evidence) for s in a.signals))[:3]
        flags.append({"id": f"RF-ALERT:{hosp}-al{n:02d}", "rule": "RF-KMZ-ALERT", "severity": "high" if a.score >= 7 else "moderate",
                      "title": f"Včasné varování D+{a.day}: {a.suspected}",
                      "description": ", ".join(s.label for s in a.signals)
                                     + (f"; o {a.lead_hours} h dřív než první explicitní zápis" if a.lead_hours and a.lead_hours > 0 else ""),
                      "citations": cits, "verification": "verified"})
    if pred.needs_review:
        claims.append({"id": f"{hosp}-missing", "kind": "missing",
                       "text": "Stupeň není jistý – " + "; ".join(a.reason for a in pred.alternatives[:2]) if pred.alternatives
                               else "Stupeň není jistý – nutná revize lékařem.",
                       "citations": [], "verification": "unverified", "expected_source": "revize lékařem v KMZ"})
    return {
        "contract": CONTRACT_VERSION, "producer": f"kmz {__version__} ({pred.method})",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "patient_id": pid, "encounter_id": hosp,
        "section": {"id": "postop", "title": "Pooperační průběh (Clavien–Dindo)"},
        "grade": pred.grade, "cci": pred.cci, "confidence": pred.confidence, "needs_review": pred.needs_review,
        "claims": claims, "red_flags": flags, "timeline": timeline,
        "fhir": {"bundle": f"/cases/{case.case_id}/fhir?patient_id={pid}&include_patient=false",
                 "overall_observation": f"Observation/{hosp}-cdc"},
        "deep_link": f"/case/{case.case_id}",
        "ai_disclaimer": "Obsah vytvořila AI (AIAST). Podpůrný nástroj, ne diagnostika – potvrzuje lékař.",
    }
