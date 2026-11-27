"""Rychlé testy klinických pastí. Spuštění: cd backend && pytest -q"""
from pathlib import Path

import pytest

from kmz import cdc
from kmz.parser import Case, Document, load_case, parse_rel_time
from kmz.rules import classify
from kmz.textutil import norm, verify_quote

DATA = Path(__file__).resolve().parents[2] / "data" / "raw" / "synthetic"


def _case(text: str, extra: list[Document] | None = None) -> Case:
    rep = Document(doc_id="Z", type="INP.ZaverecnaZprava", label="Z", day=10, hours=240, when="D+10",
                   text=f"PRŮBĚH HOSPITALIZACE:\n {text}\n\nOPERACE:\n")
    return Case("T", None, None, None, None, None, None, None, (extra or []) + [rep])


def test_rel_time():
    assert parse_rel_time("D+4 09:30:00") == (4, 4 * 24 + 9.5)
    assert parse_rel_time("D-2 08:00:00")[0] == -2
    assert parse_rel_time("D+7T10:42:00")[0] == 7


def test_norm_keeps_length():
    s = "Příliš žluťoučký kůň úpěl ďábelské ódy"
    assert len(norm(s)) == len(s)


@pytest.mark.parametrize("g,exp", [("IIIA", "IIIa"), ("3b", "IIIb"), ("grade IVa", "IVa"), ("5", "V"), ("x", None)])
def test_normalize(g, exp):
    assert cdc.normalize(g) == exp


def test_cci():
    assert cdc.cci([]) == 0
    assert cdc.cci(["V"]) == 100
    assert cdc.cci(["II"]) == pytest.approx(20.9, abs=0.1)


@pytest.mark.parametrize("text,grade", [
    ("Dne D+0 provedena PPPD. Časné pooperační období na ORIM k monitoraci, bez komplikací, D+2 zpět na JIP. Pooperační průběh bez komplikací.", "0"),
    ("Dne D+0 provedena PPPD. Pooperačně: D+3 hypokalémie, substituce iontů.", "I"),
    ("Dne D+0 provedena PPPD. Pooperačně: D+4 pneumonie vpravo bazálně, ATB s efektem.", "II"),
    ("Dne D+0 provedena PPPD. Pooperačně: D+7 absces v subhepatiu, CT navigovaná perkutánní drenáž v LA, ATB.", "IIIa"),
    ("Dne D+0 provedena PPPD. Pooperačně: D+6 pooperační krvácení, relaparotomie v CA, hemostáza, transfuze.", "IIIb"),
    ("Dne D+0 provedena PPPD. Pooperačně: D+5 akutní renální selhání, překlad na ORIM, CVVHDF.", "IVa"),
    ("Dne D+0 provedena PPPD. Pooperačně: D+9 masivní krvácení, hemoragický šok, embolizace a relaparotomie, ORIM - UPV, CVVHDF.", "IVb"),
    # neznámá komplikace -> obecné detektory zásahů
    ("Dne D+0 provedena PPPD. Pooperačně: D+5 empyém žlučníku, PTD, zhojení.", "IIIa"),
    ("Dne D+0 provedena PPPD. Pooperačně: D+5 nová komplikace, reintubace, noradrenalin, CVVHDF.", "IVb"),
])
def test_grades(text, grade):
    assert classify(_case(text)).grade == grade


def test_family_history_death_is_not_grade_v():
    anam = Document(doc_id="A", type="INP.Epikriza", label="A", day=1, hours=30, when="D+1", text="RA: otec zemřel na IM\nStav stabilní.")
    p = classify(_case("Dne D+0 provedena PPPD. Pooperační průběh bez komplikací.", [anam]))
    assert p.grade == "0"


def test_death():
    p = classify(_case("Dne D+0 provedena PPPD. Pooperačně: D+4 pankreatická píštěl grade C, septický šok, relaparotomie.\nNemocný ZEMŘEL"))
    assert p.grade == "V"


def test_negation():
    p = classify(_case("Dne D+0 provedena PPPD. Pooperačně: D+3 subfebrilie bez nutnosti ATB, bez nutnosti reoperace."))
    assert p.grade == "I"


def test_verify_quote():
    src = "Relaparotomie v CA.  Purulentní peritonitida"
    assert verify_quote(src, "Relaparotomie v CA. Purulentní peritonitida")[0]
    assert not verify_quote(src, "vymyšlená citace")[0]


@pytest.mark.skipif(not DATA.exists(), reason="dataset není k dispozici")
def test_real_case_v():
    p = classify(load_case(next(DATA.glob("SYN-0008_*.xml"))))
    assert p.grade == "V" and all(e.verified for c in p.complications for e in c.evidence)
