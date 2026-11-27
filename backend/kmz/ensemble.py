"""Ensemble: pravidla (rychlá, deterministická) + LLM (porozumění textu) -> finální návrh + nejistota.

Logika:
  * shoda pravidel a LLM  -> vysoká jistota
  * neshoda               -> nižší jistota, oba stupně jako alternativy, needs_review
  * LLM nedostupné        -> fallback na pravidla (demo nikdy nespadne)
Váhy / politika jsou záměrně jednoduché a čitelné – porota chce důvěryhodnost, ne black box.
"""
from __future__ import annotations

import logging

from . import cdc
from .parser import Case
from .rules import classify as rules_classify
from .schemas import Alternative, Flag, Prediction

log = logging.getLogger(__name__)


def ensemble_predict(case: Case, use_llm: bool = True, llm_only: bool = False) -> Prediction:
    rp = rules_classify(case)
    if not use_llm:
        return rp
    try:
        from .llm import classify as llm_classify

        lp = llm_classify(case)
    except Exception as e:  # noqa: BLE001 – demo musí přežít výpadek API
        log.warning("LLM selhalo (%s) – fallback na pravidla", e)
        rp.flags.append(Flag(code="llm_unavailable", severity="info", message=f"LLM nedostupné: {e}"))
        return rp
    if llm_only:
        return lp

    agree = rp.grade == lp.grade
    base = rp if rp.confidence >= lp.confidence else lp
    out = base.model_copy(deep=True)
    out.method = "ensemble-v1"
    # spoj komplikace: pravidla jako páteř, LLM doplní, co pravidla neznají
    known_days = {(c.day, c.grade) for c in out.complications}
    if base is rp:
        out.complications += [c for c in lp.complications if (c.day, c.grade) not in known_days]
    out.flags = rp.flags + lp.flags
    out.reasoning_trace = rp.reasoning_trace + ["---"] + lp.reasoning_trace
    if agree:
        out.confidence = round(min(0.99, max(rp.confidence, lp.confidence) + 0.05), 2)
        out.reasoning_trace.append(f"Pravidla i LLM shodně: {rp.grade}.")
    else:
        hi = rp if cdc.rank(rp.grade) > cdc.rank(lp.grade) else lp
        out.grade = base.grade
        other = lp if base is rp else rp
        out.alternatives = [Alternative(grade=other.grade, reason=f"{other.method} navrhuje {other.grade}")] + [
            a for a in out.alternatives if a.grade not in (out.grade, other.grade)]
        out.confidence = round(min(rp.confidence, lp.confidence) * 0.7, 2)
        out.flags.append(Flag(code="rules_llm_disagree", severity="warn",
                              message=f"Pravidla {rp.grade} vs LLM {lp.grade} – vyšší ({hi.grade}) navrhuje {hi.method}."))
        out.reasoning_trace.append(f"Neshoda pravidla {rp.grade} / LLM {lp.grade} → do fronty k lékaři.")
    out.needs_review = out.confidence < 0.8 or not agree
    out.abstain = out.confidence < 0.4
    out.cci = cdc.cci(c.grade for c in out.complications)
    return out
