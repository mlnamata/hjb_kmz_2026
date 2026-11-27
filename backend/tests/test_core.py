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


# ---------------------------------------------------------------- interop MDTcore
@pytest.mark.skipif(not DATA.exists(), reason="dataset není k dispozici")
def test_fhir_bundle_mdtcore_conventions():
    import re as _re
    from kmz import fhir, signals
    from kmz.parser import split_paragraphs
    case = load_case(next(DATA.glob("SYN-0008_*.xml")))
    p = classify(case)
    alerts = signals.compute(case, signals.documented_terms_for(p))["alerts"]
    b = fhir.to_bundle(case, p, alerts, patient_id="P03", include_patient=False)
    ids = [e["resource"]["id"] for e in b["entry"]]
    assert all(_re.fullmatch(r"[A-Za-z0-9.\-]{1,64}", i) for i in ids)
    assert not any(e["resource"]["resourceType"] == "Patient" for e in b["entry"])
    assert all(e["request"] == {"method": "PUT", "url": f"{e['resource']['resourceType']}/{e['resource']['id']}"} for e in b["entry"])
    obs = next(e["resource"] for e in b["entry"] if e["resource"]["id"] == "P03-hosp01-cdc")
    assert obs["valueCodeableConcept"]["coding"][0]["code"] == "V"
    assert obs["meta"]["security"][0]["code"] == "AIAST" and obs["subject"]["reference"] == "Patient/P03"
    # všechny reference Typ/id ukazují do bundlu nebo na Patient/P03
    present = {f"{e['resource']['resourceType']}/{e['resource']['id']}" for e in b["entry"]} | {"Patient/P03"}
    refs = set(_re.findall(r'"reference": "([A-Za-z]+/[A-Za-z0-9.\-]+)"', __import__("json").dumps(b)))
    assert refs <= present, refs - present
    # odstavce: stejný algoritmus jako MDTcore
    assert [i for i, *_ in split_paragraphs("A\n\nEpikríza: x\nB: y\n")] == [1, 2, 3]


@pytest.mark.skipif(not DATA.exists(), reason="dataset není k dispozici")
def test_mdtcore_section_contract():
    from kmz import signals
    from kmz.interop import mdtcore_section
    case = load_case(next(DATA.glob("SYN-0008_*.xml")))
    p = classify(case)
    sec = mdtcore_section(case, p, signals.compute(case, signals.documented_terms_for(p))["alerts"], "P03")
    assert sec["contract"] == "kmz-mdtcore/1" and sec["grade"] == "V"
    for c in sec["claims"]:
        assert set(c) >= {"id", "kind", "text", "citations", "verification"}
        assert c["kind"] == "missing" or c["citations"]
    for f in sec["red_flags"]:
        assert f["severity"] in ("high", "moderate", "low") and f["citations"]
        assert all("#" in x or x.startswith("SYN-") for x in f["citations"])
