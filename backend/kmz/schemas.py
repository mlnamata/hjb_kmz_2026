"""Datové kontrakty (API <-> web). ZMĚNA = domluva v týmu + update `web/lib/types.ts`.

Pravidlo: každý stupeň musí mít důkaz (Evidence) – bez citace z textu žádný grade.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Grade = Literal["0", "I", "II", "IIIa", "IIIb", "IVa", "IVb", "V"]


class Evidence(BaseModel):
    doc_id: str
    evidence_id: str | None = None  # MDTcore formát: "SYN-0008-epi07#2" (doc_id#odstavec)
    doc_type: str
    when: str
    day: int
    quote: str = Field(description="Doslovná citace ze zdrojového textu")
    start: int | None = None  # offset v Document.text
    end: int | None = None
    verified: bool = True  # citace ověřena jako podřetězec zdroje


class Complication(BaseModel):
    id: str
    label: str
    category: str = "jine"
    day: int | None = None
    grade: Grade
    interventions: list[str] = []
    organ_failures: list[str] = []
    rationale: str
    evidence: list[Evidence] = []
    source: Literal["catalog", "generic", "llm", "manual"] = "catalog"
    borderline: list[Grade] = []


class Flag(BaseModel):
    code: str
    message: str
    severity: Literal["info", "warn", "critical"] = "info"
    evidence: list[Evidence] = []


class Alternative(BaseModel):
    grade: Grade
    reason: str


class Prediction(BaseModel):
    case_id: str
    grade: Grade
    confidence: float = Field(ge=0, le=1)
    needs_review: bool
    abstain: bool = False  # model přiznává, že stupeň neurčí
    alternatives: list[Alternative] = []
    cci: float = 0.0
    complications: list[Complication] = []
    flags: list[Flag] = []
    reasoning_trace: list[str] = []
    method: str = "rules-v1"


class Signal(BaseModel):
    kind: str  # fever, crp, drain, new_atb, hemodynamic, transfer, imaging, ...
    label: str
    weight: float
    value: float | None = None
    evidence: Evidence


class Alert(BaseModel):
    id: str
    hours: float
    day: int
    score: float
    title: str
    suspected: str
    signals: list[Signal]
    lead_hours: float | None = None  # o kolik hodin dřív než první explicitní zápis
    first_documented_hours: float | None = None


class RiskFactor(BaseModel):
    key: str
    label: str
    value: str
    weight: float
    evidence: Evidence | None = None


class ReviewIn(BaseModel):
    action: Literal["confirm", "correct", "unclear"]
    grade: Grade | None = None
    reason: str = ""
    reviewer: str = "lekar"


class ReviewOut(ReviewIn):
    case_id: str
    ts: str
    model_grade: Grade
    model_version: str
