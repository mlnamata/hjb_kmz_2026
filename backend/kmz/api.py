"""FastAPI backend (běží na Raspberry Pi, web na Vercelu ho volá přes Cloudflare Tunnel).

Spuštění:  uvicorn kmz.api:app --host 0.0.0.0 --port 8000
Docs:      http://<host>:8000/docs
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import yaml
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from . import __version__, cdc
from .parser import Case, Document
from .rules import DEFAULT_RULES, Rules
from .rules import classify as rules_classify
from .schemas import ReviewIn
from .service import Service
from .signals import CFG_PATH as SIGNALS_PATH

app = FastAPI(title="KMZ – Komplikace mezi řádky", version=__version__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("KMZ_CORS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
svc = Service()


def _case(cid: str):
    if cid not in svc.cases:
        raise HTTPException(404, f"Případ {cid} neexistuje")
    return cid


@app.get("/health")
def health():
    return {"ok": True, "version": __version__, "cases": len(svc.cases)}


@app.get("/cases")
def cases():
    return svc.list_cases()


@app.get("/stats")
def stats():
    return svc.stats()


@app.get("/cases/{cid}")
def case_detail(cid: str, until_hours: float | None = None):
    return svc.case_detail(_case(cid), until_hours)


@app.post("/cases/{cid}/review")
def review(cid: str, body: ReviewIn):
    _case(cid)
    if body.action == "correct" and not body.grade:
        raise HTTPException(422, "Oprava vyžaduje nový stupeň")
    if body.action == "correct" and not body.reason.strip():
        raise HTTPException(422, "Uveďte důvod opravy (jde do audit stopy)")
    return svc.review(cid, body.action, body.grade, body.reason, body.reviewer)


@app.get("/cases/{cid}/audit")
def audit(cid: str):
    from . import store

    return store.history(_case(cid))


@app.get("/cases/{cid}/fhir")
def fhir_bundle(cid: str, patient_id: str | None = None, include_patient: bool = True):
    """FHIR R4 transaction Bundle (PUT Typ/id). Pro zápis do MDTcore IRIS: ?patient_id=P03&include_patient=false"""
    return svc.fhir_bundle(_case(cid), patient_id, include_patient)


@app.get("/interop/v1/mdtcore/{cid}")
def interop_mdtcore(cid: str, patient_id: str | None = None):
    """Blok „Pooperační průběh“ v kontraktech MDTcore (Claim[], RedFlag[], TimelineEvent[]). docs/14_INTEROP_MDTCORE.md"""
    return svc.mdtcore_section(_case(cid), patient_id)


@app.get("/feedback.csv", response_class=PlainTextResponse)
def feedback():
    return svc.feedback_csv()


@app.post("/analyze/text")
def analyze_text(payload: dict):
    """Ad-hoc text (např. vložená propouštěcí zpráva) -> CDC návrh. Pro živé demo."""
    text = (payload or {}).get("text", "")
    if not text.strip():
        raise HTTPException(422, "Prázdný text")
    doc = Document(doc_id="ADHOC-001", type="INP.ZaverecnaZprava", label="Vložený text", day=0, hours=0, when="D+0", text=text)
    case = Case(case_id="ADHOC", sex=None, age=None, diagnosis=None, operation=None, op_start_hours=None,
                admission_day=None, discharge_day=None, documents=[doc])
    if "PRŮBĚH HOSPITALIZACE" not in text:  # volný text -> obal do sekce, ať fungují pravidla
        doc.text = "PRŮBĚH HOSPITALIZACE:\n" + text.replace("\n\n", "\n") + "\n\n"
    return rules_classify(case).model_dump()


@app.post("/cases/upload")
async def upload(file: UploadFile = File(...)):
    """Nahrání nového XML (např. data od zadavatele uprostřed hackathonu)."""
    with tempfile.TemporaryDirectory() as td:
        name = Path(file.filename or "UPLOAD_documents_content.xml").name
        if not name.endswith("_documents_content.xml"):
            name = name.rsplit(".", 1)[0] + "_documents_content.xml"
        p = Path(td) / name
        p.write_bytes(await file.read())
        try:
            cid = svc.add_case(p)
        except Exception as e:  # noqa: BLE001
            raise HTTPException(422, f"Nelze načíst XML: {e}") from e
    return {"case_id": cid}


# ---------------------------------------------------------------- config (30min změna od klinika)
@app.get("/config/{name}", response_class=PlainTextResponse)
def get_config(name: str):
    path = {"rules": DEFAULT_RULES, "signals": SIGNALS_PATH}.get(name)
    if not path:
        raise HTTPException(404)
    return Path(path).read_text(encoding="utf-8")


@app.put("/config/{name}")
def put_config(name: str, payload: dict):
    """Uloží nový YAML (validace před zápisem) a přepočítá predikce."""
    path = {"rules": DEFAULT_RULES, "signals": SIGNALS_PATH}.get(name)
    if not path:
        raise HTTPException(404)
    text = payload.get("yaml", "")
    try:
        raw = yaml.safe_load(text)
        if name == "rules":
            Rules(raw).validate()
    except Exception as e:  # noqa: BLE001
        raise HTTPException(422, f"Neplatná konfigurace: {e}") from e
    if os.getenv("KMZ_ALLOW_CONFIG_WRITE", "1") != "1":
        raise HTTPException(403, "Zápis konfigurace je vypnutý")
    Path(path).write_text(text, encoding="utf-8")
    svc.reload(rules=True)
    return {"ok": True, "stats": svc.stats()}


@app.post("/reload")
def reload():
    svc.reload(rules=True)
    return {"ok": True}


@app.get("/grades")
def grades():
    return cdc.GRADE_DESCRIPTIONS_CS
