"""LLM klasifikátor CDC (druhý názor k pravidlům) – Claude API se structured outputs.

Klíčové principy (proč to porazí zero-shot baseline 0,78/0,75):
  1. LLM NEHÁDÁ stupeň přímo – nejdřív extrahuje KOMPLIKACE + ZÁSAH + ANESTEZII + ORGÁNY,
     stupeň pak deterministicky dopočítáme (intervention_level -> grade) a porovnáme s jeho.
  2. Každá komplikace má DOSLOVNOU citaci + doc_id; citace ověřujeme proti zdroji (halucinace = flag).
  3. Smí říct "nevím" (abstain) a "váhám mezi X a Y" -> fronta k lékaři.
  4. Systémový prompt (pravidla CDC + sporné případy) je stabilní -> prompt caching.

Provider: KMZ_LLM_PROVIDER=anthropic (default) | ollama (lokálně, data neopustí nemocnici).
Model:    KMZ_LLM_MODEL (default claude-opus-5-5), KMZ_LLM_EFFORT (low|medium|high, default medium).
"""
from __future__ import annotations

import json
import os
import re

from . import cdc
from .parser import Case, evidence_id
from .schemas import Alternative, Complication, Evidence, Flag, Prediction
from .textutil import verify_quote

MODEL = os.getenv("KMZ_LLM_MODEL", "claude-opus-5-5")
EFFORT = os.getenv("KMZ_LLM_EFFORT", "medium")
PROVIDER = os.getenv("KMZ_LLM_PROVIDER", "anthropic")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
METHOD = f"llm-{PROVIDER}"

LEVELS = {
    "none": "0",
    "minor_allowed_treatment": "I",
    "drugs": "II",
    "procedure_without_general_anesthesia": "IIIa",
    "procedure_under_general_anesthesia": "IIIb",
    "single_organ_failure_icu": "IVa",
    "multi_organ_failure": "IVb",
    "death": "V",
}

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["complications", "excluded_events", "overall_grade", "confidence", "uncertain_between", "abstain", "reasoning"],
    "properties": {
        "complications": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["label", "day", "treatment", "intervention_level", "anesthesia", "organ_failures", "grade", "evidence"],
                "properties": {
                    "label": {"type": "string", "description": "Název komplikace česky"},
                    "day": {"type": "integer", "description": "Pooperační den vzniku (D+N)"},
                    "treatment": {"type": "string", "description": "Co se s tím udělalo (léčba/zásah)"},
                    "intervention_level": {"type": "string", "enum": list(LEVELS)},
                    "anesthesia": {"type": "string", "enum": ["none", "local", "general", "unknown"]},
                    "organ_failures": {"type": "array", "items": {"type": "string"}},
                    "grade": {"type": "string", "enum": cdc.GRADES},
                    "evidence": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["doc_id", "quote"],
                            "properties": {"doc_id": {"type": "string"}, "quote": {"type": "string", "description": "DOSLOVNÁ citace, max 200 znaků"}},
                        },
                    },
                },
            },
        },
        "excluded_events": {
            "type": "array",
            "items": {"type": "object", "additionalProperties": False, "required": ["text", "reason"],
                      "properties": {"text": {"type": "string"}, "reason": {"type": "string"}}},
        },
        "overall_grade": {"type": "string", "enum": cdc.GRADES},
        "confidence": {"type": "number", "description": "0-1, jak jistý si jsi celkovým stupněm"},
        "uncertain_between": {"type": "array", "items": {"type": "string", "enum": cdc.GRADES}},
        "abstain": {"type": "boolean", "description": "true = z textu nelze stupeň spolehlivě určit"},
        "reasoning": {"type": "string", "description": "Stručné zdůvodnění, max 5 vět"},
    },
}

SYSTEM_PROMPT = """Jsi zkušený chirurg a datový manažer chirurgického registru. Z hospitalizační dokumentace \
(česky, zkratky, dekurzy, operační protokoly, propouštěcí zpráva) určuješ pooperační komplikace a jejich stupeň \
podle Clavien–Dindo (Dindo 2004).

ZÁKLADNÍ PRAVIDLO: Nerozhoduje, CO se stalo, ale JAK RAZANTNĚ se to muselo ŘEŠIT. Stejná diagnóza může mít \
různý stupeň. Hledej sled: příznak -> reakce lékaře -> výsledek.

STUPNĚ:
{grades}

POSTUP:
1. Projdi dokumenty chronologicky (operace = D+0). Sleduj období od operace do propuštění (nebo úmrtí).
2. Vypiš KAŽDOU pooperační komplikaci: co, kdy (D+N), jak byla řešena, typ anestezie u zákroku, selhávající orgány.
3. U každé uveď 1–3 DOSLOVNÉ citace (zkopíruj přesně text, max 200 znaků) a doc_id dokumentu v hranatých závorkách.
4. Stupeň komplikace = nejvyšší zásah, který si vyžádala. Celkový stupeň = nejvyšší ze všech komplikací.
5. Když něco chybí (např. zda revize proběhla v celkové anestezii), NEVYMÝŠLEJ – sniž confidence a vyplň \
uncertain_between. Pokud nelze stupeň určit vůbec, abstain=true.

PASTI (časté chyby):
- Plánovaný pobyt na JIP/ORIM "k monitoraci" po velké operaci NENÍ komplikace (není IV).
- Profylaktická ATB při úvodu, preventivní somatostatin, standardní analgezie NEJSOU léčba komplikace.
- Biochemický únik z drénu bez klinického dopadu (ISGPS 2016) není komplikace (0).
- Elektrolyty (substituce K), antiemetika, analgetika, antipyretika, diuretika, převazy, rozpuštění rány u lůžka = I.
- ATB, transfuze (TU erymasy), parenterální výživa, antiarytmika (amiodaron), terapeutický somatostatin = II.
- Perkutánní/CT drenáž, PTD, hrudní drenáž, endoskopie, angioembolizace bez celkové anestezie = IIIa.
- Relaparotomie, revize na sále, resutura v CA = IIIb. "Převezen na sál" naznačuje CA, ověř v op. protokolu.
- IV vyžaduje SELHÁNÍ orgánu s orgánovou podporou (UPV, vazopresory, CVVHDF/dialýza). 1 orgán = IVa, \
≥2 orgány nebo MODS = IVb. Samotný pobyt na JIP není IV.
- Úmrtí pacienta = V (pozor: "otec zemřel" v rodinné anamnéze NENÍ úmrtí pacienta).
- Propouštěcí zpráva bývá vágní ("průběh komplikován infektem rány") – ověř reálný zásah v dekurzech a op. protokolech.

Odpověz POUZE JSON podle schématu."""


def system_prompt() -> str:
    grades = "\n".join(f"- {g}: {d}" for g, d in cdc.GRADE_DESCRIPTIONS_CS.items())
    return SYSTEM_PROMPT.format(grades=grades)


_BOILER = re.compile(r"Dg\. souhrn:.*?(?=\n\s*\nEpikríza:|\nEpikríza:)", re.S)


def case_to_prompt(case: Case, max_chars: int = 120_000) -> str:
    """Kompaktní chronologický přepis: [doc_id] typ | čas \n text. Odstraní opakovaný boilerplate."""
    parts = [f"PACIENT: {case.case_id}, {case.sex or '?'}, {case.age or '?'} let, operace: {case.operation or '?'}"]
    for d in case.documents:
        if not d.text or d.type in ("RCP.Hlavicka",):
            continue
        txt = _BOILER.sub("", d.text) if d.type == "INP.Epikriza" else d.text
        if d.type == "OPE.Protokol":
            txt = (f"Typ: {d.meta.get('OperaceTyp', '')}, druh: {d.meta.get('OperaceDruh', '')}\n") + txt
        parts.append(f"[{d.doc_id}] {d.label} | {d.when}\n{txt.strip()}")
    out = "\n\n".join(parts)
    return out[:max_chars]


# ------------------------------------------------------------------ providers
def _call_anthropic(user: str) -> dict:
    import anthropic

    client = anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # při odmítnutí bezpečnostním klasifikátorem přepne na záložní model
        system=[{"type": "text", "text": system_prompt(), "cache_control": {"type": "ephemeral", "ttl": "1h"}}],
        output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": user}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"LLM odmítl: {getattr(resp, 'stop_details', None)}")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("LLM: max_tokens – zvyš limit")
    text = next(b.text for b in resp.content if b.type == "text")
    return json.loads(text)


def _call_ollama(user: str) -> dict:
    import httpx

    r = httpx.post(f"{OLLAMA_URL}/api/chat", timeout=600, json={
        "model": OLLAMA_MODEL, "stream": False, "format": SCHEMA, "options": {"temperature": 0},
        "messages": [{"role": "system", "content": system_prompt()}, {"role": "user", "content": user}],
    })
    r.raise_for_status()
    return json.loads(r.json()["message"]["content"])


def raw_llm(case: Case) -> dict:
    user = "DOKUMENTACE HOSPITALIZACE:\n\n" + case_to_prompt(case)
    return _call_ollama(user) if PROVIDER == "ollama" else _call_anthropic(user)


def batch_request(case: Case) -> dict:
    """Jedna položka pro Message Batches API (50 % ceny). Batch nepodporuje `fallbacks`."""
    return {
        "custom_id": case.case_id,
        "params": {
            "model": MODEL, "max_tokens": 16000,
            "system": [{"type": "text", "text": system_prompt(), "cache_control": {"type": "ephemeral", "ttl": "1h"}}],
            "output_config": {"effort": EFFORT, "format": {"type": "json_schema", "schema": SCHEMA}},
            "messages": [{"role": "user", "content": "DOKUMENTACE HOSPITALIZACE:\n\n" + case_to_prompt(case)}],
        },
    }


# ------------------------------------------------------------------ to Prediction
def to_prediction(case: Case, out: dict) -> Prediction:
    by_id = {d.doc_id: d for d in case.documents}
    flags: list[Flag] = []
    comps: list[Complication] = []
    trace = [f"LLM ({MODEL if PROVIDER == 'anthropic' else OLLAMA_MODEL}): {out.get('reasoning', '')}"]
    for i, c in enumerate(out.get("complications", [])):
        evs = []
        for e in c.get("evidence", []):
            d = by_id.get(e.get("doc_id", "").strip("[] "))
            ok, s, en = verify_quote(d.text, e.get("quote", "")) if d else (False, None, None)
            if not ok:  # zkus najít citaci v jakémkoli dokumentu
                for dd in case.documents:
                    ok, s, en = verify_quote(dd.text, e.get("quote", ""))
                    if ok:
                        d = dd
                        break
            evs.append(Evidence(doc_id=d.doc_id if d else e.get("doc_id", "?"),
                                evidence_id=evidence_id(d, s) if d else None, doc_type=d.type if d else "?",
                                when=d.when if d else "?", day=d.day if d else (c.get("day") or 0),
                                quote=e.get("quote", ""), start=s, end=en, verified=bool(ok)))
        mapped = LEVELS.get(c.get("intervention_level"), c.get("grade"))
        g = cdc.normalize(c.get("grade")) or mapped
        if mapped != g:
            flags.append(Flag(code="llm_level_mismatch", severity="warn",
                              message=f"{c.get('label')}: LLM dal {g}, ale zásah '{c.get('intervention_level')}' odpovídá {mapped}."))
        if evs and not any(e.verified for e in evs):
            flags.append(Flag(code="unverified_quote", severity="critical",
                              message=f"{c.get('label')}: citace nenalezena ve zdroji (možná halucinace)."))
        if c.get("anesthesia") == "unknown" and g in ("IIIa", "IIIb"):
            flags.append(Flag(code="anesthesia_unknown", severity="warn",
                              message=f"{c.get('label')}: typ anestezie není v textu – IIIa vs IIIb nejisté."))
        comps.append(Complication(id=f"llm-{i}@D{c.get('day')}", label=c.get("label", "?"), day=c.get("day"), grade=g,
                                  interventions=[c.get("intervention_level", "")], organ_failures=c.get("organ_failures", []),
                                  rationale=c.get("treatment", ""), evidence=evs, source="llm"))
    for ex in out.get("excluded_events", []):
        trace.append(f"Vyloučeno: {ex.get('text')} – {ex.get('reason')}")
    grade = cdc.normalize(out.get("overall_grade")) or cdc.max_grade(c.grade for c in comps)
    conf = float(out.get("confidence", 0.5))
    if any(f.severity == "critical" for f in flags):
        conf = min(conf, 0.5)
    alts = [Alternative(grade=g, reason="LLM váhá") for g in out.get("uncertain_between", []) if g != grade]
    return Prediction(case_id=case.case_id, grade=grade, confidence=round(conf, 2), needs_review=conf < 0.8 or bool(alts),
                      abstain=bool(out.get("abstain")), alternatives=alts, cci=cdc.cci(c.grade for c in comps),
                      complications=comps, flags=flags, reasoning_trace=trace, method=METHOD)


def classify(case: Case) -> Prediction:
    return to_prediction(case, raw_llm(case))
