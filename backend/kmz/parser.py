"""Parser XML exportu hospitalizační dokumentace (formát FN Brno, `*_documents_content.xml`).

Výstup: `Case` s chronologicky seřazenými dokumenty. Čas je relativní k operaci:
`D+0 09:30:00` -> day=0, hours=9.5. Formát `D+7T10:42:00` (LAB) je podporován také.

Používej `load_case(path)` nebo `iter_cases(dir)`. Nic dalšího z XML nečti napřímo –
když přibude pole, přidej ho sem, ať ho mají všichni.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterator

_REL_TIME = re.compile(r"D([+-]\d+)(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?")

# Dokumenty, které nesou jen metadata (bez textu) a nemají pro klasifikaci cenu.
SKIP_EMPTY_TYPES = {"AMB.Karta", "RIS.Zadanka", "RIS.Vysetreni", "LAB.Zadanka"}

# Lidsky čitelné názvy typů dokumentů (pro UI i prompty).
DOC_TYPE_LABELS = {
    "AMB.Zaznam": "Ambulantní záznam",
    "AMB.Karta": "Ambulantní karta",
    "PAC.Anamneza": "Anamnéza",
    "PAC.Alergie": "Alergie",
    "INP.HospZprava": "Hospitalizace (metadata)",
    "INP.PrijmaciZprava": "Přijímací zpráva",
    "INP.Epikriza": "Denní epikríza / dekurz",
    "INP.ZaverecnaZprava": "Propouštěcí (závěrečná) zpráva",
    "OPE.Protokol": "Operační protokol",
    "RIS.Nalez": "Zobrazovací nález",
    "LAB.Metoda": "Laboratoř / mikrobiologie",
    "RCP.Lek": "Recept / lék",
    "RCP.Hlavicka": "Recept (hlavička)",
}


def parse_rel_time(value: str | None) -> tuple[int, float] | None:
    """'D+4 09:27:00' -> (4, 4*24 + 9.45). Vrací (den, hodiny od D+0 00:00)."""
    if not value:
        return None
    m = _REL_TIME.search(value)
    if not m:
        return None
    day = int(m.group(1))
    hh = int(m.group(2) or 0)
    mm = int(m.group(3) or 0)
    return day, day * 24 + hh + mm / 60


@dataclass
class Document:
    doc_id: str
    type: str
    label: str
    day: int
    hours: float  # hodiny relativně k D+0 00:00 (může být záporné)
    when: str  # původní řetězec, např. 'D+4 09:27:00'
    text: str
    meta: dict[str, str] = field(default_factory=dict)
    reason: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Case:
    case_id: str
    sex: str | None
    age: int | None
    diagnosis: str | None
    operation: str | None
    op_start_hours: float | None
    admission_day: int | None
    discharge_day: int | None
    documents: list[Document]

    # ---- pohodlné pohledy -------------------------------------------------
    def docs(self, *types: str) -> list[Document]:
        return [d for d in self.documents if d.type in types]

    @property
    def discharge_report(self) -> Document | None:
        reps = self.docs("INP.ZaverecnaZprava")
        return reps[-1] if reps else None

    def full_text(self, max_chars: int | None = None) -> str:
        """Celá dokumentace jako jeden text s hlavičkami – vstup pro LLM."""
        parts = [f"### [{d.doc_id}] {d.label} | {d.when}\n{d.text}" for d in self.documents if d.text]
        txt = "\n\n".join(parts)
        return txt[:max_chars] if max_chars else txt

    def until(self, hours: float) -> "Case":
        """Stav dokumentace k času `hours` (pro real-time replay)."""
        return Case(**{**self.__dict__, "documents": [d for d in self.documents if d.hours <= hours]})

    def summary(self) -> dict:
        return {
            "case_id": self.case_id,
            "sex": self.sex,
            "age": self.age,
            "diagnosis": self.diagnosis,
            "operation": self.operation,
            "admission_day": self.admission_day,
            "discharge_day": self.discharge_day,
            "n_documents": len(self.documents),
        }


def _doc_text(el: ET.Element, meta: dict[str, str]) -> str:
    text = (el.findtext("Content") or "").strip()
    if not text and meta.get("Text"):  # RIS nálezy mají text i v metadatech (oddělovač ~~)
        text = meta["Text"].replace("~~", "\n").strip()
    return text


# Zkratky typů pro čitelná ID ve stylu MDTcore (`P03-img03`): `SYN-0008-epi07`, citace `SYN-0008-epi07#2`.
DOC_ABBR = {
    "INP.Epikriza": "epi", "INP.ZaverecnaZprava": "zav", "OPE.Protokol": "ope", "INP.PrijmaciZprava": "prij",
    "RIS.Nalez": "ris", "LAB.Metoda": "labm", "AMB.Zaznam": "amb", "PAC.Anamneza": "anam", "PAC.Alergie": "alerg",
    # pozor na kolize s MDTcore ids.py: "lab\d+" = DiagnosticReport, "hosp\d+" = náš Encounter → jiné zkratky
    "INP.HospZprava": "hzp", "RCP.Lek": "rcp", "RCP.Hlavicka": "rcph", "AMB.Karta": "ambk",
    "RIS.Zadanka": "risz", "RIS.Vysetreni": "risv", "LAB.Zadanka": "labz",
}

_HEADER = re.compile(r"^[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][^\n:]{0,40}:(?:\s|$)")


def split_paragraphs(text: str) -> list[tuple[int, int, int]]:
    """[(index od 1, start, end)] – STEJNÝ algoritmus jako MDTcore `services/ai/text.py::split_paragraphs`.

    Odstavec končí prázdným řádkem nebo řádkem-hlavičkou („Epikríza:“). Díky tomu `#n` v Evidence ID
    znamená v KMZ i v MDTcore totéž. Měníš-li to, změň to v obou projektech (docs/14_INTEROP_MDTCORE.md).
    """
    out: list[tuple[int, int, int]] = []
    start = end = None
    pos = 0
    for line in text.splitlines(keepends=True):
        content = line.rstrip("\r\n")
        line_start, pos = pos, pos + len(line)
        if not content.strip():
            if start is not None:
                out.append((len(out) + 1, start, end))
                start = None
            continue
        if start is not None and _HEADER.match(content.strip()):
            out.append((len(out) + 1, start, end))
            start = None
        if start is None:
            start = line_start + (len(content) - len(content.lstrip()))
        end = line_start + len(content.rstrip())
    if start is not None:
        out.append((len(out) + 1, start, end))
    return out


def paragraph_of(text: str, offset: int | None) -> int | None:
    if offset is None:
        return None
    for idx, s, e in split_paragraphs(text):
        if s <= offset <= e:
            return idx
    return None


def evidence_id(doc: "Document", start: int | None = None) -> str:
    """Evidence ID ve formátu MDTcore: `<doc_id>` nebo `<doc_id>#<odstavec>`."""
    n = paragraph_of(doc.text, start)
    return f"{doc.doc_id}#{n}" if n else doc.doc_id


def assign_ids(case_id: str, docs: list[Document]) -> None:
    """`SYN-0008-epi01`, `SYN-0008-epi02`, … v chronologickém pořadí (FHIR id: [A-Za-z0-9-.]{1,64})."""
    counter: dict[str, int] = {}
    for d in docs:
        ab = DOC_ABBR.get(d.type) or re.sub(r"[^a-z0-9]", "", d.type.split(".")[-1].lower())[:5] or "doc"
        counter[ab] = counter.get(ab, 0) + 1
        d.doc_id = f"{case_id}-{ab}{counter[ab]:02d}"


def load_case(path: str | Path) -> Case:
    path = Path(path)
    root = ET.parse(path).getroot()
    op = root.find("Operation")
    if op is None:
        raise ValueError(f"{path}: chybí <Operation>")
    case_id = path.name.split("_")[0]

    docs: list[Document] = []
    seen_text: set[tuple[str, str]] = set()
    for i, el in enumerate(op.findall("Document")):
        typ = el.get("TypDokumentu", "?")
        when = el.get("DateStart") or ""
        md_el = el.find("Metadata")
        meta = {it.get("Key", ""): (it.text or "") for it in (list(md_el) if md_el is not None else [])}
        text = _doc_text(el, meta)
        if not text and typ in SKIP_EMPTY_TYPES:
            continue
        if text:
            key = (typ, text)
            if key in seen_text:  # duplicitní anamnézy apod.
                continue
            seen_text.add(key)
        t = parse_rel_time(meta.get("DateTimeofDocument") or when) or parse_rel_time(when) or (0, 0.0)
        docs.append(
            Document(
                doc_id="",  # přiřadí se po seřazení (čitelná, deterministická ID)
                type=typ,
                label=DOC_TYPE_LABELS.get(typ, typ),
                day=t[0],
                hours=t[1],
                when=when.replace("T", " "),
                text=text,
                meta={k: v for k, v in meta.items() if k not in ("MimeType", "Text")},
                reason=el.get("Reason", ""),
            )
        )
    docs.sort(key=lambda d: (d.hours, d.type))
    assign_ids(case_id, docs)

    # demografie – z operačního protokolu nebo závěrečné zprávy: "[žena, 66 let]"
    sex = age = None
    for d in docs:
        m = re.search(r"\[(žena|muž), (\d+) let\]", d.text)
        if m:
            sex, age = ("F" if m.group(1) == "žena" else "M"), int(m.group(2))
            break
    if age is None:
        for d in docs:
            m = re.search(r"(Pacientk?a?|Pacient)\s+(\d+)\s+let", d.text)
            if m:
                age = int(m.group(2))
                sex = sex or ("F" if m.group(1).startswith("Pacientk") else "M")
                break

    operation = next((d.meta.get("OperaceNazev") for d in docs if d.type == "OPE.Protokol"), None)
    redcap = op.find("REDCap")
    adm = parse_rel_time(op.get("DTPrijeti"))
    dis = parse_rel_time(op.get("DTPropusteni"))
    rep = next((d for d in reversed(docs) if d.type == "INP.ZaverecnaZprava"), None)
    if rep:  # skutečné propuštění/úmrtí z hlavičky závěrečné zprávy
        m = re.search(r"hospitalizován od:\s*(D[+-]\d+)\s*do:\s*(D[+-]\d+)", rep.text)
        if m:
            dis = parse_rel_time(m.group(2))
    return Case(
        case_id=case_id,
        sex=sex,
        age=age,
        diagnosis=redcap.get("dg") if redcap is not None else None,
        operation=operation,
        op_start_hours=(parse_rel_time(op.get("op_start")) or (None, None))[1],
        admission_day=adm[0] if adm else None,
        discharge_day=dis[0] if dis else None,
        documents=docs,
    )


def iter_cases(directory: str | Path) -> Iterator[Case]:
    for p in sorted(Path(directory).glob("*_documents_content.xml")):
        yield load_case(p)
