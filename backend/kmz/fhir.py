"""Export do HL7 FHIR R4 (transaction Bundle) – interoperabilita (InterSystems IRIS for Health, HAPI, NIS).

Mapování (viz docs/06_FHIR.md):
  Patient            pseudonym (case_id), pohlaví
  Encounter          hospitalizace (inpatient)
  Procedure          indexová operace + reoperace
  DocumentReference  zdrojové dokumenty, na které odkazují důkazy
  Condition          každá komplikace (category = complication), evidence -> DocumentReference
  Observation        CDC stupeň komplikace (focus -> Condition) + celkový stupeň pacienta (+ CCI komponenta)
                     status: preliminary (AI) | final (potvrdil lékař) | amended (lékař opravil)
  DetectedIssue      alerty včasného varování (s důkazem)
  RiskAssessment     rizika při příjmu
  Device             AI model (verze) – autor návrhu
  Provenance         audit: kdo (AI / lékař), kdy, z čeho (human-in-the-loop)

Data jsou relativní (D+N). FHIR potřebuje dateTime => kotva KMZ_ANCHOR_DATE (default 2026-01-01 = D+0).
"""
from __future__ import annotations

import base64
import os
import uuid
from datetime import datetime, timedelta, timezone

from . import __version__, cdc
from .parser import Case, Document
from .schemas import Prediction

NS = uuid.UUID("6f1c7f4e-1b1a-4d0e-9c7d-6b3a3f0b2a11")
CDC_SYSTEM = "https://github.com/mlnamata/hjb_kmz_2026/fhir/CodeSystem/clavien-dindo"
KMZ_SYSTEM = "https://github.com/mlnamata/hjb_kmz_2026/fhir/CodeSystem/kmz"
SNOMED = "http://snomed.info/sct"
# SNOMED CT 789279006 – použito pro Clavien-Dindo grade v MII / Senologie FHIR IG (ověřit při integraci).
CDC_OBS_CODE = {"system": SNOMED, "code": "789279006", "display": "Clavien-Dindo classification grade"}


def _anchor() -> datetime:
    return datetime.fromisoformat(os.getenv("KMZ_ANCHOR_DATE", "2026-01-01")).replace(tzinfo=timezone.utc)


def _dt(hours: float | None) -> str | None:
    if hours is None:
        return None
    return (_anchor() + timedelta(hours=hours)).isoformat(timespec="seconds")


def _id(*parts) -> str:
    return str(uuid.uuid5(NS, "|".join(map(str, parts))))


def _ref(rid: str) -> dict:
    return {"reference": f"urn:uuid:{rid}"}


def _entry(resource: dict) -> dict:
    return {"fullUrl": f"urn:uuid:{resource['id']}", "resource": resource,
            "request": {"method": "PUT", "url": f"{resource['resourceType']}/{resource['id']}"}}


def _grade_cc(g: str) -> dict:
    return {"coding": [{"system": CDC_SYSTEM, "code": g, "display": f"Clavien-Dindo {g}"}], "text": cdc.GRADE_DESCRIPTIONS_CS.get(g, g)}


def _docref(case: Case, d: Document, pid: str, eid: str) -> dict:
    return {
        "resourceType": "DocumentReference", "id": _id(case.case_id, "doc", d.doc_id), "status": "current",
        "identifier": [{"system": KMZ_SYSTEM + "/doc", "value": d.doc_id}],
        "type": {"text": d.label, "coding": [{"system": KMZ_SYSTEM + "/doctype", "code": d.type}]},
        "subject": _ref(pid), "date": _dt(d.hours),
        "context": {"encounter": [_ref(eid)]},
        "content": [{"attachment": {"contentType": "text/plain; charset=utf-8", "language": "cs",
                                    "data": base64.b64encode(d.text.encode()).decode(), "title": f"{d.label} {d.when}"}}],
    }


def to_bundle(case: Case, pred: Prediction, alerts: list | None = None, risks: list | None = None,
              review: dict | None = None) -> dict:
    cid = case.case_id
    pid, eid, devid = _id(cid, "patient"), _id(cid, "encounter"), _id("device", pred.method, __version__)
    res: list[dict] = []
    res.append({"resourceType": "Patient", "id": pid,
                "identifier": [{"system": KMZ_SYSTEM + "/pseudonym", "value": cid}],
                "gender": {"F": "female", "M": "male"}.get(case.sex or "", "unknown"),
                "extension": [{"url": KMZ_SYSTEM + "/age-at-surgery", "valueInteger": case.age}] if case.age else []})
    res.append({"resourceType": "Device", "id": devid, "status": "active",
                "deviceName": [{"name": f"KMZ Clavien-Dindo assistant ({pred.method})", "type": "user-friendly-name"}],
                "version": [{"value": __version__}],
                "note": [{"text": "Podpůrný nástroj (clinical decision support), ne diagnostika. Návrh vyžaduje potvrzení lékařem."}]})
    res.append({"resourceType": "Encounter", "id": eid, "status": "finished",
                "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "IMP", "display": "inpatient encounter"},
                "subject": _ref(pid),
                "period": {"start": _dt((case.admission_day or 0) * 24), "end": _dt((case.discharge_day or 0) * 24)}})
    for i, d in enumerate(case.docs("OPE.Protokol")):
        res.append({"resourceType": "Procedure", "id": _id(cid, "proc", d.doc_id), "status": "completed",
                    "category": {"text": "index operation" if i == 0 else "reoperation"},
                    "code": {"text": d.meta.get("OperaceNazev") or "operace"},
                    "subject": _ref(pid), "encounter": _ref(eid), "performedDateTime": _dt(d.hours),
                    "note": [{"text": f"{d.meta.get('OperaceTyp', '')} / {d.meta.get('OperaceDruh', '')}"}]})

    # dokumenty, na které odkazují důkazy
    ev_docs = {e.doc_id for c in pred.complications for e in c.evidence}
    ev_docs |= {s.evidence.doc_id for a in (alerts or []) for s in a.signals}
    by_id = {d.doc_id: d for d in case.documents}
    for did in sorted(ev_docs):
        if did in by_id:
            res.append(_docref(case, by_id[did], pid, eid))

    status = "preliminary"
    final_grade = pred.grade
    if review:
        status = {"confirm": "final", "correct": "amended", "unclear": "preliminary"}[review["action"]]
        if review["action"] == "correct" and review.get("grade"):
            final_grade = review["grade"]

    obs_ids = []
    for c in pred.complications:
        cond_id = _id(cid, "cond", c.id)
        res.append({"resourceType": "Condition", "id": cond_id,
                    "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "resolved"}]},
                    "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                                                       "code": "confirmed" if status == "final" else "provisional"}]},
                    "category": [{"coding": [{"system": KMZ_SYSTEM, "code": "postoperative-complication"}], "text": c.category}],
                    "code": {"text": c.label}, "subject": _ref(pid), "encounter": _ref(eid),
                    "onsetDateTime": _dt((c.day or 0) * 24),
                    "evidence": [{"detail": [_ref(_id(cid, "doc", e.doc_id)) for e in c.evidence if e.doc_id in by_id]}],
                    "note": [{"text": f"„{e.quote}“ ({e.doc_type} {e.when})"} for e in c.evidence]})
        oid = _id(cid, "obs", c.id)
        obs_ids.append(oid)
        res.append({"resourceType": "Observation", "id": oid, "status": status,
                    "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "survey"}]}],
                    "code": {"coding": [CDC_OBS_CODE], "text": "Clavien-Dindo grade komplikace"},
                    "subject": _ref(pid), "encounter": _ref(eid), "focus": [_ref(cond_id)],
                    "effectiveDateTime": _dt((c.day or 0) * 24), "valueCodeableConcept": _grade_cc(c.grade),
                    "device": _ref(devid), "note": [{"text": c.rationale}],
                    "derivedFrom": [_ref(_id(cid, "doc", e.doc_id)) for e in c.evidence if e.doc_id in by_id]})
    overall = _id(cid, "obs", "overall")
    obs_ids.append(overall)
    res.append({"resourceType": "Observation", "id": overall, "status": status,
                "code": {"coding": [CDC_OBS_CODE], "text": "Nejvyšší Clavien-Dindo grade hospitalizace"},
                "subject": _ref(pid), "encounter": _ref(eid), "valueCodeableConcept": _grade_cc(final_grade),
                "device": _ref(devid),
                "component": [
                    {"code": {"text": "Comprehensive Complication Index"}, "valueQuantity": {"value": pred.cci, "unit": "CCI"}},
                    {"code": {"text": "AI confidence"}, "valueQuantity": {"value": pred.confidence}},
                    {"code": {"text": "AI proposed grade"}, "valueCodeableConcept": _grade_cc(pred.grade)},
                ],
                "note": [{"text": t} for t in pred.reasoning_trace[:20]]})

    for a in alerts or []:
        res.append({"resourceType": "DetectedIssue", "id": _id(cid, "alert", a.id), "status": "preliminary",
                    "code": {"text": a.suspected}, "severity": "high" if a.score >= 7 else "moderate",
                    "patient": _ref(pid), "identifiedDateTime": _dt(a.hours), "author": _ref(devid),
                    "detail": f"{a.title}: {a.suspected} (skóre {a.score}"
                              + (f", předstih {a.lead_hours} h)" if a.lead_hours is not None else ")"),
                    "evidence": [{"detail": [_ref(_id(cid, "doc", s.evidence.doc_id))], "code": [{"text": s.label}]}
                                 for s in a.signals if s.evidence.doc_id in by_id]})
    if risks:
        res.append({"resourceType": "RiskAssessment", "id": _id(cid, "risk"), "status": "preliminary",
                    "subject": _ref(pid), "encounter": _ref(eid), "performer": _ref(devid),
                    "basis": [{"display": f"{r.label}: {r.value}"} for r in risks],
                    "prediction": [{"outcome": {"text": "pooperační komplikace"},
                                    "qualitativeRisk": {"text": "zvýšené" if sum(r.weight for r in risks) >= 4 else "běžné"}}]})

    agents = [{"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type", "code": "author"}]},
               "who": _ref(devid)}]
    if review:
        agents.append({"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type", "code": "verifier"}]},
                       "who": {"display": review.get("reviewer", "lékař")}})
    res.append({"resourceType": "Provenance", "id": _id(cid, "prov", review.get("ts") if review else "ai"),
                "target": [_ref(o) for o in obs_ids], "recorded": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "activity": {"text": "AI návrh" + (f" + revize lékařem ({review['action']}): {review.get('reason', '')}" if review else "")},
                "agent": agents,
                "entity": [{"role": "source", "what": _ref(_id(cid, "doc", d))} for d in sorted(ev_docs) if d in by_id]})

    return {"resourceType": "Bundle", "id": _id(cid, "bundle"), "type": "transaction",
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "entry": [_entry(r) for r in res]}
