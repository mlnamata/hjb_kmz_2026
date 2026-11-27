"""Export do HL7 FHIR R4 – kompatibilní s konvencemi MDTcore (Rakathon 2026, IRIS for Health).

Konvence (viz docs/14_INTEROP_MDTCORE.md):
  * čitelná ID `<patient>-<…>` (FHIR id: [A-Za-z0-9-.]{1,64}, žádné podtržítko), reference `Typ/id`,
    transaction Bundle s `PUT Typ/id` (idempotentní, jde nahrát opakovaně – stejně jako ingest MDTcore),
  * výstupy hospitalizace `<pid>-hospNN-…` (analogie `Pxx-mdtNN-…` v MDTcore),
  * obsah od AI má `meta.security` AIAST (HL7 v3 ObservationValue), autorem je `Device/kmz-cdc`,
    potvrzení lékařem = `Provenance` s agentem `verifier` (stejný vzor jako `Device/mdt-copilot`),
  * zdrojové dokumenty = `DocumentReference/<doc_id>` (text base64), citace = Evidence ID `<doc_id>#<odstavec>`.

Režim `include_patient=False` + `patient_id="P03"`: zápis do cizího FHIR serveru (MDTcore IRIS), kde Patient už
existuje – nepřepíšeme ho minimální verzí (PUT by ho nahradil!).

Mapování:
  Patient · Encounter (<pid>-hosp01) · Procedure (<pid>-proc01…) · DocumentReference (<doc_id>) ·
  Condition (<pid>-hosp01-k01…) · Observation CDC komplikace (<pid>-hosp01-k01-cdc) + celkový (<pid>-hosp01-cdc) ·
  DetectedIssue alerty (<pid>-hosp01-al01…) · RiskAssessment (<pid>-hosp01-risk) · Device (kmz-cdc) ·
  Provenance (<pid>-hosp01-prov, po revizi <pid>-hosp01-prov-r<N>)
Datum: relativní D+N → kotva KMZ_ANCHOR_DATE (default 2026-01-01 = D+0).
"""
from __future__ import annotations

import base64
import os
import re
from datetime import datetime, timedelta, timezone

from . import __version__, cdc
from .parser import Case, Document
from .schemas import Prediction

BASE = os.getenv("KMZ_FHIR_BASE", "https://kmz.example.org/fhir")
CS = f"{BASE}/CodeSystem"
SD = f"{BASE}/StructureDefinition"
CDC_SYSTEM = f"{CS}/clavien-dindo"
SNOMED = "http://snomed.info/sct"
# SNOMED CT 789279006 – Clavien-Dindo grade (MII / Senologie IG; ověřit při integraci).
CDC_OBS_CODE = {"system": SNOMED, "code": "789279006", "display": "Clavien-Dindo classification grade"}
AI_LABEL = {"system": "http://terminology.hl7.org/CodeSystem/v3-ObservationValue", "code": "AIAST",
            "display": "artificial intelligence asserted"}  # stejné jako MDTcore writeback.AI_LABEL
SOURCE_TAG = {"system": f"{CS}/source-system", "code": "kmz", "display": "KMZ – Komplikace mezi řádky"}
DEVICE_ID = "kmz-cdc"
_BAD = re.compile(r"[^A-Za-z0-9.\-]")


def sid(x: str) -> str:
    """FHIR-safe ID (stejná sanitizace jako MDTcore `sanitize_id`)."""
    return _BAD.sub("-", x)[:64]


def _anchor() -> datetime:
    return datetime.fromisoformat(os.getenv("KMZ_ANCHOR_DATE", "2026-01-01")).replace(tzinfo=timezone.utc)


def _dt(hours: float | None) -> str | None:
    if hours is None:
        return None
    return (_anchor() + timedelta(hours=hours)).isoformat(timespec="seconds")


def _ref(rtype: str, rid: str) -> dict:
    return {"reference": f"{rtype}/{rid}"}


def _meta(ai: bool) -> dict:
    m: dict = {"tag": [SOURCE_TAG]}
    if ai:
        m["security"] = [AI_LABEL]
    return m


def _entry(r: dict) -> dict:
    return {"fullUrl": f"{BASE}/{r['resourceType']}/{r['id']}", "resource": r,
            "request": {"method": "PUT", "url": f"{r['resourceType']}/{r['id']}"}}


def _grade_cc(g: str) -> dict:
    return {"coding": [{"system": CDC_SYSTEM, "code": g, "display": f"Clavien-Dindo {g}"}],
            "text": cdc.GRADE_DESCRIPTIONS_CS.get(g, g)}


def _docref(d: Document, pid: str, eid: str) -> dict:
    return {
        "resourceType": "DocumentReference", "id": sid(d.doc_id), "meta": _meta(False), "status": "current",
        "type": {"text": d.label, "coding": [{"system": f"{CS}/typ-dokumentu", "code": d.type}]},
        "subject": _ref("Patient", pid), "date": _dt(d.hours), "description": f"{d.label} {d.when}",
        "context": {"encounter": [_ref("Encounter", eid)]},
        "content": [{"attachment": {"contentType": "text/plain; charset=utf-8", "language": "cs",
                                    "data": base64.b64encode(d.text.encode()).decode(), "title": f"{d.label} {d.when}"}}],
    }


def _sev(grade: str) -> str:
    r = cdc.rank(grade)
    return "high" if r >= cdc.rank("IIIb") else "moderate" if r >= cdc.rank("II") else "low"


def to_bundle(case: Case, pred: Prediction, alerts: list | None = None, risks: list | None = None,
              review: dict | None = None, patient_id: str | None = None, include_patient: bool = True,
              episode: int = 1) -> dict:
    pid = sid(patient_id or case.case_id)
    hosp = f"{pid}-hosp{episode:02d}"
    res: list[dict] = []
    if include_patient:
        res.append({"resourceType": "Patient", "id": pid, "meta": _meta(False),
                    "identifier": [{"system": f"{BASE}/sid/pacient", "value": case.case_id}],
                    "gender": {"F": "female", "M": "male"}.get(case.sex or "", "unknown"),
                    "extension": [{"url": f"{SD}/vek-pri-operaci", "valueInteger": case.age}] if case.age else []})
    res.append({"resourceType": "Device", "id": DEVICE_ID, "meta": _meta(False), "status": "active",
                "deviceName": [{"name": "KMZ – Komplikace mezi řádky (Clavien–Dindo)", "type": "user-friendly-name"}],
                "version": [{"value": f"{__version__} / {pred.method}"}],
                "note": [{"text": "Podpůrný nástroj, ne diagnostika. Návrh stupně vyžaduje potvrzení lékařem."}]})
    res.append({"resourceType": "Encounter", "id": hosp, "meta": _meta(False), "status": "finished",
                "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "IMP", "display": "inpatient encounter"},
                "subject": _ref("Patient", pid),
                "period": {"start": _dt((case.admission_day or 0) * 24), "end": _dt((case.discharge_day or 0) * 24)}})
    for i, d in enumerate(case.docs("OPE.Protokol"), start=1):
        res.append({"resourceType": "Procedure", "id": f"{pid}-proc{i:02d}" if not patient_id else f"{hosp}-proc{i:02d}",
                    "meta": _meta(False), "status": "completed",
                    "category": {"text": "indexová operace" if i == 1 else "reoperace"},
                    "code": {"text": d.meta.get("OperaceNazev") or "operace"},
                    "subject": _ref("Patient", pid), "encounter": _ref("Encounter", hosp), "performedDateTime": _dt(d.hours),
                    "note": [{"text": f"{d.meta.get('OperaceTyp', '')} / {d.meta.get('OperaceDruh', '')}"}],
                    "report": [_ref("DocumentReference", sid(d.doc_id))]})

    by_id = {d.doc_id: d for d in case.documents}
    ev_docs = {e.doc_id for c in pred.complications for e in c.evidence}
    ev_docs |= {s.evidence.doc_id for a in (alerts or []) for s in a.signals}
    ev_docs |= {d.doc_id for d in case.docs("OPE.Protokol")}
    for did in sorted(ev_docs):
        if did in by_id:
            res.append(_docref(by_id[did], pid, hosp))

    status, final_grade = "preliminary", pred.grade
    if review:
        status = {"confirm": "final", "correct": "amended", "unclear": "preliminary"}[review["action"]]
        if review["action"] == "correct" and review.get("grade"):
            final_grade = review["grade"]

    targets: list[dict] = []
    for k, c in enumerate(pred.complications, start=1):
        cond_id, obs_id = f"{hosp}-k{k:02d}", f"{hosp}-k{k:02d}-cdc"
        docs = [_ref("DocumentReference", sid(e.doc_id)) for e in c.evidence if e.doc_id in by_id]
        res.append({"resourceType": "Condition", "id": cond_id, "meta": _meta(True),
                    "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "resolved"}]},
                    "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                                                       "code": "confirmed" if status == "final" else "provisional"}]},
                    "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-category", "code": "encounter-diagnosis"},
                                             {"system": f"{CS}/kategorie", "code": "pooperacni-komplikace"}], "text": c.category}],
                    "code": {"text": c.label}, "subject": _ref("Patient", pid), "encounter": _ref("Encounter", hosp),
                    "onsetDateTime": _dt((c.day or 0) * 24), "evidence": [{"detail": docs}] if docs else [],
                    "note": [{"text": f"[{e.evidence_id or e.doc_id}] „{e.quote}“"} for e in c.evidence]})
        res.append({"resourceType": "Observation", "id": obs_id, "meta": _meta(True), "status": status,
                    "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "survey"}]}],
                    "code": {"coding": [CDC_OBS_CODE], "text": "Clavien–Dindo stupeň komplikace"},
                    "subject": _ref("Patient", pid), "encounter": _ref("Encounter", hosp), "focus": [_ref("Condition", cond_id)],
                    "effectiveDateTime": _dt((c.day or 0) * 24), "valueCodeableConcept": _grade_cc(c.grade),
                    "device": _ref("Device", DEVICE_ID), "derivedFrom": docs, "note": [{"text": c.rationale}]})
        targets += [_ref("Condition", cond_id), _ref("Observation", obs_id)]

    overall = f"{hosp}-cdc"
    res.append({"resourceType": "Observation", "id": overall, "meta": _meta(True), "status": status,
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "survey"}]}],
                "code": {"coding": [CDC_OBS_CODE], "text": "Nejvyšší Clavien–Dindo stupeň hospitalizace"},
                "subject": _ref("Patient", pid), "encounter": _ref("Encounter", hosp),
                "effectiveDateTime": _dt((case.discharge_day or 0) * 24),
                "valueCodeableConcept": _grade_cc(final_grade), "device": _ref("Device", DEVICE_ID),
                "hasMember": [t for t in targets if t["reference"].startswith("Observation/")],
                "component": [
                    {"code": {"text": "Comprehensive Complication Index"}, "valueQuantity": {"value": pred.cci, "unit": "CCI"}},
                    {"code": {"text": "Jistota AI"}, "valueQuantity": {"value": pred.confidence}},
                    {"code": {"text": "Návrh AI"}, "valueCodeableConcept": _grade_cc(pred.grade)},
                ],
                "note": [{"text": t} for t in pred.reasoning_trace[:20]]})
    targets.append(_ref("Observation", overall))

    for n, a in enumerate(alerts or [], start=1):
        implicated = [_ref("DocumentReference", sid(s.evidence.doc_id)) for s in a.signals if s.evidence.doc_id in by_id]
        res.append({"resourceType": "DetectedIssue", "id": f"{hosp}-al{n:02d}", "meta": _meta(True), "status": "preliminary",
                    "code": {"text": a.suspected}, "severity": "high" if a.score >= 7 else "moderate",
                    "patient": _ref("Patient", pid), "identifiedDateTime": _dt(a.hours), "author": _ref("Device", DEVICE_ID),
                    "implicated": implicated[:10],
                    "detail": f"{a.title}: {a.suspected} (skóre {a.score}"
                              + (f", předstih {a.lead_hours} h)" if a.lead_hours is not None else ")"),
                    "evidence": [{"detail": [_ref("DocumentReference", sid(s.evidence.doc_id))], "code": [{"text": s.label}]}
                                 for s in a.signals if s.evidence.doc_id in by_id]})
    if risks:
        res.append({"resourceType": "RiskAssessment", "id": f"{hosp}-risk", "meta": _meta(True), "status": "preliminary",
                    "subject": _ref("Patient", pid), "encounter": _ref("Encounter", hosp), "performer": _ref("Device", DEVICE_ID),
                    "basis": [{"display": f"{r.label}: {r.value}"} for r in risks],
                    "prediction": [{"outcome": {"text": "pooperační komplikace"},
                                    "qualitativeRisk": {"text": "zvýšené" if sum(r.weight for r in risks) >= 4 else "běžné"}}]})

    agents = [{"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type", "code": "assembler"}]},
               "who": _ref("Device", DEVICE_ID)}]
    if review:
        who = _ref("Practitioner", sid(review["practitioner_id"])) if review.get("practitioner_id") else {"display": review.get("reviewer", "lékař")}
        agents.append({"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type", "code": "verifier"}]},
                       "who": who})
    prov_id = f"{hosp}-prov" + (f"-r{review['id']}" if review and review.get("id") else "")
    res.append({"resourceType": "Provenance", "id": prov_id, "meta": _meta(False), "target": targets,
                "recorded": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "activity": {"text": ("Návrh AI" + (f" + revize lékařem ({review['action']}): {review.get('reason') or ''}" if review else "")).strip(" :")},
                "agent": agents,
                "entity": [{"role": "source", "what": _ref("DocumentReference", sid(d))} for d in sorted(ev_docs) if d in by_id]})

    return {"resourceType": "Bundle", "type": "transaction", "meta": {"tag": [SOURCE_TAG]},
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "entry": [_entry(r) for r in res]}
