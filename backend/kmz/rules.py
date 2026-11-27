"""Pravidlový (neuro-symbolický) klasifikátor CDC.

Princip: "Nerozhoduje, CO se stalo, ale JAK razantně se to řešilo."
1. Rozdělí závěrečnou zprávu (PRŮBĚH HOSPITALIZACE) na události `D+N ...`.
2. Každou událost namapuje přes katalog (config/cdc_rules.yaml) -> stupeň + důkaz.
   Bez shody v katalogu -> obecné detektory zásahů (doménově nezávislé).
3. Kontrola "mezi řádky": projde pooperační dokumenty (dekurzy, op. protokoly, ORIM)
   a hledá zásahy, které v závěrečné zprávě chybí -> příznak + nižší jistota.
4. Úmrtí -> V. IV: počítá selhávající orgány (1 = IVa, >=2 / MODS = IVb).
5. Jistota + alternativy + reasoning trace => human-in-the-loop fronta.

Rychlé, deterministické, offline (běží i na Raspberry Pi). LLM vrstva (llm.py) je druhý názor.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import cdc
from .parser import Case, Document, evidence_id
from .schemas import Alternative, Complication, Evidence, Flag, Prediction
from .textutil import find_all, norm, rx, sentence_around

DEFAULT_RULES = Path(__file__).resolve().parents[2] / "config" / "cdc_rules.yaml"
METHOD = "rules-v1"
REVIEW_THRESHOLD = 0.8  # pod touto jistotou jde případ do fronty k lékaři


@dataclass
class Rules:
    raw: dict

    @classmethod
    def load(cls, path: str | Path = DEFAULT_RULES) -> "Rules":
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f)
        rules = cls(raw)
        rules.validate()
        return rules

    def validate(self) -> None:
        for item in self.catalog:
            assert cdc.normalize(str(item["grade"])) is not None, f"neplatný grade v katalogu: {item}"
            rx(item["pattern"])
        for name, it in self.interventions.items():
            assert cdc.normalize(str(it["grade"])) is not None, name
            for p in it["patterns"]:
                rx(p)

    @property
    def catalog(self) -> list[dict]:
        return self.raw.get("catalog", [])

    @property
    def interventions(self) -> dict:
        return self.raw.get("interventions", {})

    @property
    def negations(self) -> list[str]:
        return self.raw.get("negations", [])

    @property
    def window(self) -> int:
        return int(self.raw.get("negation_window_chars", 30))


_RULES: Rules | None = None


def get_rules(reload: bool = False) -> Rules:
    global _RULES
    if _RULES is None or reload:
        _RULES = Rules.load()
    return _RULES


# --------------------------------------------------------------------------- utils
def _ev(doc: Document, start: int, end: int, expand: bool = True) -> Evidence:
    s, e = sentence_around(doc.text, start, end) if expand else (start, end)
    return Evidence(doc_id=doc.doc_id, evidence_id=evidence_id(doc, start), doc_type=doc.type, when=doc.when,
                    day=doc.day, quote=doc.text[s:e].strip(), start=s, end=e)


def _grade(g) -> str:
    return cdc.normalize(str(g)) or "0"


def detect_interventions(text: str, rules: Rules) -> list[tuple[str, str, int, int]]:
    """[(intervention_name, grade, start, end)] – obecné detektory zásahů."""
    out = []
    for name, it in rules.interventions.items():
        for _p, s, e in find_all(text, it["patterns"], rules.negations, rules.window):
            out.append((name, _grade(it["grade"]), s, e))
    return out


def organ_failures(text: str, rules: Rules) -> set[str]:
    organs = set()
    for organ, pats in rules.raw.get("organ_failure", {}).items():
        if find_all(text, pats, rules.negations, rules.window):
            organs.add(organ)
    if find_all(text, rules.raw.get("mods_patterns", []), rules.negations, rules.window):
        organs.add("MODS")
    return organs


def excluded(text: str, rules: Rules) -> list[dict]:
    nt = norm(text)
    return [ex for ex in rules.raw.get("exclusions", []) if rx(ex["pattern"]).search(nt)]


def grade_from_interventions(text: str, rules: Rules) -> tuple[str, list[str], set[str]]:
    hits = detect_interventions(text, rules)
    names = sorted({h[0] for h in hits})
    g = cdc.max_grade(h[1] for h in hits if h[0] != "death")
    organs = organ_failures(text, rules)
    real_organs = organs - {"MODS"}
    if "MODS" in organs or len(real_organs) >= 2:
        g = cdc.max_grade([g, "IVb"])
    elif len(real_organs) == 1:
        g = cdc.max_grade([g, "IVa"])
    return g, names, organs


# ------------------------------------------------------------------ final report
_SECTION = re.compile(r"PRŮBĚH HOSPITALIZACE:\s*(.*?)(?:\n\s*\n|\nOPERACE:)", re.S)
_EVENT_SPLIT = re.compile(r"(?=\bD\+\d+\s)")


def report_events(doc: Document) -> list[tuple[int, int, int | None]]:
    """Rozdělí PRŮBĚH HOSPITALIZACE na události: [(start, end, day)]."""
    m = _SECTION.search(doc.text)
    if not m:
        return []
    base = m.start(1)
    body = m.group(1)
    events = []
    positions = [mm.start() for mm in _EVENT_SPLIT.finditer(body)] + [len(body)]
    for a, b in zip(positions, positions[1:]):
        chunk = body[a:b]
        dm = re.match(r"D\+(\d+)", chunk)
        events.append((base + a, base + b, int(dm.group(1)) if dm else None))
    return events


def _death(case: Case, rules: Rules) -> Evidence | None:
    rep = case.discharge_report
    docs = [rep] if rep else []
    docs += [d for d in case.documents if d.type == "INP.Epikriza" and d.day >= 0]
    for d in docs:
        for line_m in re.finditer(r"[^\n]+", d.text):
            line = line_m.group(0)
            if re.match(r"\s*(RA|OA|FA|Abusus|PSA)\s*:", line):  # rodinná anamnéza "otec zemřel" != úmrtí pacienta
                continue
            hits = find_all(line, rules.interventions["death"]["patterns"], rules.negations, rules.window)
            if hits:
                _, s, e = hits[0]
                off = line_m.start()
                return _ev(d, off + s, off + e)
    return None


# --------------------------------------------------------------- "mezi řádky"
def _postop_docs(case: Case) -> list[Document]:
    """Dokumenty po skončení indexové operace (bez indexového op. protokolu)."""
    ope = case.docs("OPE.Protokol")
    index_op = ope[0] if ope else None
    start = index_op.hours if index_op else 0
    return [
        d for d in case.documents
        if d.hours >= start and d is not index_op and d.type not in ("INP.ZaverecnaZprava", "PAC.Anamneza", "PAC.Alergie")
    ]


def between_lines(case: Case, rules: Rules) -> tuple[str, list[Evidence], list[str]]:
    """Nejvyšší stupeň doložitelný z průběžné dokumentace (bez závěrečné zprávy)."""
    best, evs, why = "0", [], []
    for d in _postop_docs(case):
        if d.type == "OPE.Protokol":  # akutní reoperace = silný důkaz IIIb
            typ = norm(d.meta.get("OperaceTyp", ""))
            if "akut" in typ or d.day > 0:
                txt = d.meta.get("OperacniNalez", "") or d.text
                ga = "celkov" in norm(txt) or re.search(r"\bv ca\b", norm(txt))
                g = "IIIb" if ga else "IIIa"
                s = d.text.find("Název operace")
                evs.append(_ev(d, max(s, 0), max(s, 0) + 20))
                why.append(f"{d.when}: akutní operace '{d.meta.get('OperaceNazev', '?')}'" + (" v CA" if ga else ""))
                best = cdc.max_grade([best, g])
            continue
        if d.type not in ("INP.Epikriza", "INP.PrijmaciZprava", "RIS.Nalez", "AMB.Zaznam"):
            continue
        if excluded(d.text, rules):
            # např. "ORIM k monitoraci" – organ-support detektory by tu byly falešně pozitivní jen zřídka,
            # ale IV z takového textu nebereme
            pass
        hits = detect_interventions(d.text, rules)
        strong = [h for h in hits if cdc.rank(h[1]) >= cdc.rank("IIIa") and h[0] != "death"]
        organs = organ_failures(d.text, rules) - {"MODS"}
        mods = "MODS" in organ_failures(d.text, rules)
        g = cdc.max_grade([h[1] for h in strong])
        if mods or len(organs) >= 2:
            g = cdc.max_grade([g, "IVb"])
        elif len(organs) == 1:
            g = cdc.max_grade([g, "IVa"])
        if cdc.rank(g) > cdc.rank(best) or (g == best and g != "0" and len(evs) < 4):
            if strong:
                evs.append(_ev(d, strong[0][2], strong[0][3]))
            elif organs or mods:
                f = find_all(d.text, sum(rules.raw["organ_failure"].values(), []) + rules.raw.get("mods_patterns", []))
                if f:
                    evs.append(_ev(d, f[0][1], f[0][2]))
            if g != "0":
                why.append(f"{d.when} ({d.label}): doložen stupeň {g}")
            best = cdc.max_grade([best, g])
    return best, evs[-6:], why[-6:]


# ---------------------------------------------------------------- classify
def classify(case: Case, rules: Rules | None = None) -> Prediction:
    rules = rules or get_rules()
    trace: list[str] = []
    comps: list[Complication] = []
    flags: list[Flag] = []
    alternatives: list[Alternative] = []

    rep = case.discharge_report
    if rep is None:
        flags.append(Flag(code="no_discharge_report", message="Chybí závěrečná zpráva – klasifikace jen z průběžné dokumentace.", severity="warn"))
        trace.append("Závěrečná zpráva chybí → použita pouze průběžná dokumentace.")
    else:
        events = report_events(rep)
        trace.append(f"Závěrečná zpráva: nalezeno {len(events)} úseků v 'PRŮBĚH HOSPITALIZACE'.")
        for k, (s, e, day) in enumerate(events):
            chunk = rep.text[s:e]
            nchunk = norm(chunk)
            if nchunk.lstrip().startswith(("d+0 provedena", "d+0 provedeno")) or day is None:
                for ex in excluded(chunk, rules):
                    trace.append(f"Vyloučeno ({ex['id']}): {ex['why']}")
                continue
            # 1) katalog
            item = next((c for c in rules.catalog if rx(c["pattern"]).search(nchunk)), None)
            exl = excluded(chunk, rules)
            if exl and item is None:
                trace.append(f"D+{day}: vyloučeno ({exl[0]['id']}) – {exl[0]['why']}")
                continue
            g_generic, names, organs = grade_from_interventions(chunk, rules)
            m = rx(item["pattern"]).search(nchunk) if item else None
            first = (m.start(), m.end()) if m else (0, min(len(chunk), 40))
            ev = _ev(rep, s + first[0], s + first[1])
            ev.quote = chunk.strip().rstrip(".")[:300]
            ev.start, ev.end = s, s + len(chunk.rstrip())
            if item:
                g = _grade(item["grade"])
                comp = Complication(
                    id=f"{item['id']}@D{day}", label=item["label"], category=item.get("category", "jine"), day=day,
                    grade=g, interventions=names, organ_failures=sorted(organs), rationale=item["why"],
                    evidence=[ev], source="catalog", borderline=[_grade(b) for b in item.get("borderline", [])],
                )
                trace.append(f"D+{day}: '{item['label']}' → {g} ({item['why']})")
                if cdc.rank(g_generic) > cdc.rank(g) and cdc.rank(g_generic) >= cdc.rank("II"):
                    flags.append(Flag(code="catalog_vs_generic", severity="warn", evidence=[ev],
                                      message=f"D+{day}: katalog říká {g}, obecné detektory zásahů {g_generic} – ověřit."))
            else:
                g = g_generic
                label = re.sub(r"^D\+\d+\s*", "", chunk.strip()).split(",")[0][:80]
                comp = Complication(
                    id=f"generic-{k}@D{day}", label=label or "Nezařazená událost", day=day, grade=g,
                    interventions=names, organ_failures=sorted(organs), source="generic", evidence=[ev],
                    rationale=f"Neznámá komplikace; stupeň odvozen ze zásahů: {', '.join(names) or 'žádný'}.",
                )
                trace.append(f"D+{day}: nezařazená událost → {g} dle zásahů {names}")
                flags.append(Flag(code="unknown_complication", severity="info", evidence=[ev],
                                  message=f"D+{day}: komplikace mimo katalog, stupeň jen z detektorů zásahů."))
            comps.append(comp)

    # Úmrtí
    death = _death(case, rules)
    if death:
        comps.append(Complication(id="death", label="Úmrtí pacienta", category="umrti", day=death.day, grade="V",
                                  rationale=rules.interventions["death"]["why"], evidence=[death], source="catalog"))
        trace.append(f"Úmrtí doloženo ({death.when}) → V.")

    report_grade = cdc.max_grade(c.grade for c in comps)

    # Mezi řádky: průběžná dokumentace
    notes_grade, notes_ev, notes_why = between_lines(case, rules)
    trace.extend(f"Průběžná dokumentace: {w}" for w in notes_why)
    if cdc.rank(notes_grade) > cdc.rank(report_grade):
        flags.append(Flag(code="underdocumented", severity="critical", evidence=notes_ev,
                          message=f"Průběžná dokumentace dokládá {notes_grade}, závěrečná zpráva jen {report_grade}. "
                                  f"Komplikace je 'mezi řádky' – zkontrolujte."))
        alternatives.append(Alternative(grade=notes_grade, reason="Zásah doložený v dekurzech/op. protokolu."))
        if not comps or rep is None:
            comps.append(Complication(id="notes", label="Komplikace z průběžné dokumentace", day=notes_ev[0].day if notes_ev else None,
                                      grade=notes_grade, rationale="; ".join(notes_why), evidence=notes_ev, source="generic"))
    elif comps and cdc.rank(notes_grade) == cdc.rank(report_grade) and notes_ev:
        # potvrzující důkaz z průběžné dokumentace
        top = max(comps, key=lambda c: cdc.rank(c.grade))
        top.evidence.extend(notes_ev[:3])

    final = cdc.max_grade(c.grade for c in comps)
    if final == "0" and cdc.rank(notes_grade) > 0:
        final = notes_grade

    # Jistota
    conf = 0.95 if final == "0" else 0.9
    top = [c for c in comps if c.grade == final]
    if any(c.source == "generic" for c in top):
        conf -= 0.2
    for c in top:
        for b in c.borderline:
            alternatives.append(Alternative(grade=b, reason=f"Sporná interpretace: {c.label}. {c.rationale}"))
            conf -= 0.2
    if any(f.code == "underdocumented" for f in flags):
        conf -= 0.35
    if any(f.code == "catalog_vs_generic" for f in flags):
        conf -= 0.1
    if rep is None:
        conf -= 0.2
    conf = round(max(0.05, min(0.99, conf)), 2)
    abstain = conf < 0.5
    if abstain:
        trace.append("Jistota < 0,5 → model stupeň NEPŘIDĚLUJE, případ jde na začátek fronty.")

    # dedup alternativ
    seen, alts = set(), []
    for a in alternatives:
        if a.grade != final and a.grade not in seen:
            seen.add(a.grade)
            alts.append(a)

    return Prediction(
        case_id=case.case_id, grade=final, confidence=conf, needs_review=conf < REVIEW_THRESHOLD, abstain=abstain,
        alternatives=alts, cci=cdc.cci(c.grade for c in comps), complications=comps, flags=flags,
        reasoning_trace=trace, method=METHOD,
    )


# ---------------------------------------------------------------- CDC žebřík (kontrafaktuální vysvětlení)
LADDER = [
    ("I", "Odchylka od běžného průběhu (antiemetika, analgetika, elektrolyty, převazy)", ["minor"]),
    ("II", "Léky navíc: ATB, transfuze, parenterální výživa, antiarytmika", ["drugs"]),
    ("IIIa", "Zákrok BEZ celkové anestezie (drenáž, endoskopie, embolizace)", ["intervention_no_ga"]),
    ("IIIb", "Zákrok V celkové anestezii (reoperace)", ["reoperation_ga"]),
    ("IVa", "Selhání 1 orgánu s orgánovou podporou (UPV, dialýza, vazopresory)", ["organ1"]),
    ("IVb", "Selhání ≥ 2 orgánů / MODS", ["organ2"]),
    ("V", "Úmrtí pacienta", ["death"]),
]


def ladder(case: Case, pred: Prediction | None = None, rules: Rules | None = None) -> list[dict]:
    """Pro každý stupeň: je kritérium v pooperační dokumentaci doložené? + první citace.

    Odpovídá na "proč ne vyšší / proč ne nižší stupeň". Exkluze (monitorace na JIP, profylaxe) respektuje.
    """
    rules = rules or get_rules()
    pred = pred or classify(case, rules)
    found: dict[str, Evidence] = {}
    docs = _postop_docs(case)
    rep = case.discharge_report
    for d in ([rep] if rep else []) + docs:
        text = d.text
        if d is rep:  # jen sekce průběhu, ne anamnéza
            m = _SECTION.search(text)
            if not m:
                continue
            base, text = m.start(1), m.group(1)
        else:
            base = 0
        for name, _g, s, e in detect_interventions(text, rules):
            if name == "death" or (name == "minor" and d is not rep):  # běžná analgezie v dekurzech není komplikace
                continue
            seg = norm(text[max(0, s - 120): e + 40])
            if name == "drugs" and rx("profylax|preventivni davk").search(seg):
                continue
            key = name
            if key not in found:
                found[key] = _ev(d, base + s, base + e)
        organs = organ_failures(text, rules) - {"MODS"}
        mods = "MODS" in organ_failures(text, rules)
        if (organs or mods) and not excluded(text, rules):
            pats = sum(rules.raw["organ_failure"].values(), []) + rules.raw.get("mods_patterns", [])
            hits = find_all(text, pats, rules.negations, rules.window)
            if hits:
                ev = _ev(d, base + hits[0][1], base + hits[0][2])
                found.setdefault("organ1", ev)
                if mods or len(organs) >= 2:
                    found.setdefault("organ2", ev)
    death = _death(case, rules)
    if death:
        found["death"] = death
    out = []
    for g, desc, keys in LADDER:
        ev = next((found[k] for k in keys if k in found), None)
        rank_ok = cdc.rank(g) <= cdc.rank(pred.grade)
        out.append({
            "grade": g, "criterion": desc, "met": ev is not None, "evidence": ev.model_dump() if ev else None,
            "status": ("doloženo" if ev else ("není podmínkou" if rank_ok else "nenalezeno")),
            "is_proposed": g == pred.grade,
        })
    return out
