"""Clavien–Dindo: stupně, uspořádání, CCI (Comprehensive Complication Index).

Stupeň pacienta = NEJVYŠŠÍ stupeň ze všech komplikací za sledované období.
"0" = žádná komplikace (soutěžní třídy jsou I–V, ale 0 potřebujeme pro triage a UI).
"""
from __future__ import annotations

import math

GRADES: list[str] = ["0", "I", "II", "IIIa", "IIIb", "IVa", "IVb", "V"]
CHALLENGE_CLASSES: list[str] = ["I", "II", "IIIa", "IIIb", "IVa", "IVb", "V"]
_RANK = {g: i for i, g in enumerate(GRADES)}

# Váhy CCI (Slankamenac et al., Ann Surg 2013). CCI = sqrt(sum(w)) / 2, max 100.
# Ověřeno na více zdrojích (assessurgery.com). Grade V => CCI 100.
CCI_WEIGHTS = {"I": 300, "II": 1750, "IIIa": 2750, "IIIb": 4550, "IVa": 7200, "IVb": 8550, "V": 10000}

GRADE_DESCRIPTIONS_CS = {
    "0": "Bez komplikace (běžný pooperační průběh).",
    "I": "Odchylka od běžného průběhu bez nutnosti farmakologické/chirurgické/endoskopické/radiologické intervence. "
    "Povoleno: antiemetika, antipyretika, analgetika, diuretika, elektrolyty, fyzioterapie, otevření rány u lůžka.",
    "II": "Nutná farmakologická léčba nad rámec stupně I (např. antibiotika, transfuze, parenterální výživa, "
    "antiarytmika, terapeutický somatostatin).",
    "IIIa": "Chirurgický, endoskopický nebo radiologický zákrok BEZ celkové anestezie (např. CT drenáž v LA, "
    "PTD, hrudní drenáž, endoskopická hemostáza, angioembolizace).",
    "IIIb": "Zákrok V CELKOVÉ anestezii (typicky reoperace/relaparotomie, resutura v CA).",
    "IVa": "Život ohrožující komplikace se selháním JEDNOHO orgánu vyžadující JIP/ARO (např. UPV, dialýza).",
    "IVb": "Multiorgánové selhání (≥ 2 orgány, MODS).",
    "V": "Úmrtí pacienta.",
}


def rank(grade: str | None) -> int:
    return _RANK.get(grade or "0", 0)


def max_grade(grades) -> str:
    gs = [g for g in grades if g]
    return max(gs, key=rank) if gs else "0"


def normalize(grade: str | None) -> str | None:
    """Toleruje 'IIIA', '3b', 'grade IVb', 'IV-a' apod."""
    if grade is None:
        return None
    g = str(grade).strip().upper().replace("GRADE", "").replace("STUPEŇ", "").replace("-", "").replace(" ", "")
    arabic = {"0": "0", "1": "I", "2": "II", "3A": "IIIA", "3B": "IIIB", "4A": "IVA", "4B": "IVB", "5": "V"}
    g = arabic.get(g, g)
    table = {"0": "0", "I": "I", "II": "II", "IIIA": "IIIa", "IIIB": "IIIb", "IVA": "IVa", "IVB": "IVb", "V": "V"}
    return table.get(g)


def cci(grades) -> float:
    """Comprehensive Complication Index ze seznamu stupňů jednotlivých komplikací."""
    gs = [g for g in grades if g and g != "0"]
    if not gs:
        return 0.0
    if "V" in gs:
        return 100.0
    return round(min(100.0, math.sqrt(sum(CCI_WEIGHTS[g] for g in gs)) / 2), 1)
