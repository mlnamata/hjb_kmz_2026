"""Včasné varování: signály zhoršení den po dni, alerty s důkazem, předstih před lékařem, rizika při příjmu.

"Měříme předstih, ne F1." – alert musí přijít DŘÍV, než lékař komplikaci explicitně zapíše.
Konfigurace: config/signals.yaml (hot reload přes API).
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from . import cdc
from .parser import Case, Document, evidence_id
from .schemas import Alert, Evidence, RiskFactor, Signal
from .textutil import find_all, norm, rx, sentence_around

CFG_PATH = Path(__file__).resolve().parents[2] / "config" / "signals.yaml"
_CFG: dict | None = None

SIGNAL_DOC_TYPES = {"INP.Epikriza", "INP.PrijmaciZprava", "RIS.Nalez", "LAB.Metoda", "AMB.Zaznam"}


def get_cfg(reload: bool = False) -> dict:
    global _CFG
    if _CFG is None or reload:
        with open(CFG_PATH, encoding="utf-8") as f:
            _CFG = yaml.safe_load(f)
    return _CFG


def _ev(d: Document, s: int, e: int) -> Evidence:
    a, b = sentence_around(d.text, s, e, max_len=200)
    return Evidence(doc_id=d.doc_id, evidence_id=evidence_id(d, s), doc_type=d.type, when=d.when, day=d.day,
                    quote=d.text[a:b].strip(), start=a, end=b)


def doc_signals(d: Document, cfg: dict) -> list[Signal]:
    out: list[Signal] = []
    neg, win = cfg.get("negations", []), cfg.get("negation_window_chars", 25)
    nt = norm(d.text)
    for kind, sc in cfg["signals"].items():
        if sc.get("enabled") is False:
            continue
        if "value_regex" in sc:
            for m in rx(sc["value_regex"]).finditer(nt):
                v = float(m.group(1))
                if v >= sc.get("min_value", float("-inf")) and v <= sc.get("max_value", float("inf")):
                    out.append(Signal(kind=kind, label=f"{sc['label']} ({v:g})", weight=sc["weight"], value=v,
                                      evidence=_ev(d, m.start(), m.end())))
                    break
            continue
        hits = find_all(d.text, sc.get("patterns", []), neg, win)
        if hits:
            _, s, e = min(hits, key=lambda h: h[1])
            out.append(Signal(kind=kind, label=sc["label"], weight=sc["weight"], evidence=_ev(d, s, e)))
    return out


def _suspicion(kinds: set[str], cfg: dict) -> str:
    for s in cfg.get("suspicions", []):
        if set(s["when"]) <= kinds:
            return s["text"]
    return "Zhoršující se stav"


def first_documented_hours(case: Case, terms: list[str]) -> float | None:
    """Kdy lékař komplikaci poprvé EXPLICITNĚ zapsal (pojmenoval / zahájil zásah)."""
    if not terms:
        return None
    op = case.docs("OPE.Protokol")
    start = op[0].hours if op else 0
    for d in case.documents:
        if d.hours <= start or (op and d is op[0]) or d.type in ("PAC.Anamneza", "PAC.Alergie"):
            continue
        nt = norm(d.text)
        if any(rx(t).search(nt) for t in terms):
            return d.hours
    return None


def compute(case: Case, documented_terms: list[str] | None = None, cfg: dict | None = None) -> dict:
    """-> {"timeline": [{doc, hours, day, signals, score}], "alerts": [Alert], "enabled": bool}"""
    cfg = cfg or get_cfg()
    op = case.docs("OPE.Protokol")
    t0 = op[0].hours if op else 0
    timeline, alerts = [], []
    seen_first: set[str] = set()
    history: list[tuple[float, Signal]] = []
    last_alert = -1e9
    for d in case.documents:
        if d.type not in SIGNAL_DOC_TYPES or d.hours < t0:
            continue
        sigs = []
        for s in doc_signals(d, cfg):
            if cfg["signals"][s.kind].get("first_only"):
                if s.kind in seen_first:
                    continue
                seen_first.add(s.kind)
            sigs.append(s)
        for s in sigs:
            history.append((d.hours, s))
        window = [(h, s) for h, s in history if d.hours - h <= cfg["window_hours"]]
        # v okně počítej každý druh signálu jen jednou (nejvyšší váha)
        best: dict[str, Signal] = {}
        for _, s in window:
            if s.kind not in best or s.weight > best[s.kind].weight:
                best[s.kind] = s
        score = round(sum(s.weight for s in best.values()), 2)
        timeline.append({"doc_id": d.doc_id, "hours": d.hours, "day": d.day, "type": d.type,
                         "signals": [s.model_dump() for s in sigs], "score": score})
        if cfg.get("enabled", True) and score >= cfg["alert_threshold"] and d.hours - last_alert >= cfg["cooldown_hours"]:
            kinds = set(best)
            alerts.append(Alert(id=f"{case.case_id}-A{len(alerts) + 1}", hours=d.hours, day=d.day, score=score,
                                title=f"Varování D+{d.day}", suspected=_suspicion(kinds, cfg),
                                signals=sorted(best.values(), key=lambda s: -s.weight)))
            last_alert = d.hours
    doc_h = first_documented_hours(case, documented_terms or [])
    for a in alerts:
        a.first_documented_hours = doc_h
        if doc_h is not None:
            a.lead_hours = round(doc_h - a.hours, 1)
    return {"enabled": cfg.get("enabled", True), "timeline": timeline, "alerts": alerts}


def risk_factors(case: Case, cfg: dict | None = None) -> tuple[list[RiskFactor], float]:
    cfg = cfg or get_cfg()
    pre = [d for d in case.documents if d.day <= 0]
    out: list[RiskFactor] = []
    for rf in cfg.get("risk_factors", []):
        key = rf["key"]
        if key == "age":
            if case.age and case.age >= 70:
                out.append(RiskFactor(key=key, label=rf["label"], value=str(case.age), weight=rf["weight"]))
            continue
        if key == "bmi":
            for d in pre:
                m = re.search(r"BMI:?\s*(\d{2}[,.]\d)", d.text)
                if m:
                    v = float(m.group(1).replace(",", "."))
                    if v >= 30 or v < 18.5:
                        out.append(RiskFactor(key=key, label=rf["label"], value=f"{v:g}", weight=rf["weight"],
                                              evidence=_ev(d, m.start(), m.end())))
                    break
            continue
        found = None
        for d in pre:
            nt = norm(d.text + "\n" + " ".join(d.meta.values()) if d.type == "OPE.Protokol" else d.text)
            if "value_regex" in rf:
                m = rx(rf["value_regex"]).search(nt)
                if m:
                    v = float(m.group(1))
                    if v >= rf.get("min_value", float("-inf")) and v <= rf.get("max_value", float("inf")):
                        found = (d, m, f"{v:g}")
                    break
            else:
                for p in rf.get("patterns", []):
                    m = rx(p).search(nt)
                    if m and m.start() < len(d.text):
                        found = (d, m, "ano")
                        break
                if found:
                    break
        if found:
            d, m, val = found
            ev = _ev(d, m.start(), min(m.end(), len(d.text))) if m.end() <= len(d.text) else None
            out.append(RiskFactor(key=key, label=rf["label"], value=val, weight=rf["weight"], evidence=ev))
    score = round(sum(r.weight for r in out), 1)
    return out, score


def documented_terms_for(pred) -> list[str]:
    """Z predikce udělá výrazy, podle kterých poznáme první explicitní zápis komplikace lékařem."""
    from .rules import get_rules

    rules = get_rules()
    pats = []
    ids = {c.id.split("@")[0] for c in pred.complications}
    for item in rules.catalog:
        if item["id"] in ids and cdc.rank(str(item["grade"])) >= 1:
            pats.append(item["pattern"].split("[^.]")[0])
    # zásah >= II jako "explicitní reakce lékaře"
    for name in ("reoperation_ga", "intervention_no_ga"):
        pats += rules.interventions[name]["patterns"]
    return pats
