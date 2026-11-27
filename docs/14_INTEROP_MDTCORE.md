# Interoperabilita PULZ ↔ MDTcore (kontrakt `kmz-mdtcore/1`)

**MDTcore** ([github.com/Plokar/Rakhaton2026](https://github.com/Plokar/Rakhaton2026)) je copilot pro onkologickou
multidisciplinární komisi (Rakathon 2026, zadání Asseco CE + InterSystems): Next.js 16 (Vercel) + Django 5.2 (VPS) +
**InterSystems IRIS for Health jako FHIR R4 „nemocniční DB“**, citace `Evidence ID`, red flags, human-in-the-loop,
`Provenance`. **PULZ** klasifikuje pooperační komplikace (Clavien–Dindo). Cíl: aby šly oba systémy kdykoli propojit
**bez úprav architektury** – sdílíme FHIR, konvence ID, formát citací a tvar JSON kontraktů.

## 1. Proč spolu (klinický scénář)
Pacient s nádorem → **MDT** rozhodne o operaci (MDTcore) → operace + hospitalizace → **PULZ** hlídá pooperační průběh
(alerty, stupeň CDC, CCI) → **re-MDT** (fáze „po zasedání: kontrola a opětovné posouzení“ v MDTcore) dostane blok
**„Pooperační průběh“** s citacemi: např. „IIIb – insuficience anastomózy, relaparotomie D+5“. Závažnost komplikací
ovlivňuje další léčbu (načasování adjuvance, kondice). Demo kandidát: **P03** (MDT otázka: resekce jaterních metastáz).

## 2. Tři úrovně propojení
| Úroveň | Jak | Vazba | Stav |
|---|---|---|---|
| **1. FHIR (doporučeno)** | PULZ zapíše transaction Bundle do **stejného IRIS FHIR serveru**; MDTcore čte `Observation`/`Condition`/`DetectedIssue` pacienta jako jakákoli jiná data | volná, jen standard | ✅ PULZ export hotový, ověření v IRIS = KMZ-061 |
| **2. REST kontrakt** | MDTcore backend zavolá `GET {PULZ}/interop/v1/mdtcore/{case}?patient_id=P03` → JSON v typech MDTcore §8 | API | ✅ PULZ endpoint hotový |
| 3. UI | deep link z MDTcore na `PULZ/case/{id}`; EKG timeline jako widget (iframe/komponenta) | UI | ⬜ (COULD) |
| (agenti) | oba týmy používají R.U.Ch.; společná místnost pro integraci | proces | ⬜ |

## 3. Sdílené konvence (MUSÍ platit v obou projektech)
| Věc | MDTcore | PULZ | Stav |
|---|---|---|---|
| FHIR verze | R4 4.0.1 | R4 | ✅ |
| ID resource | `[A-Za-z0-9-.]{1,64}`, `_`→`-` (`sanitize_id`) | stejné (`fhir.sid`) | ✅ |
| Zápis | transaction, `PUT Typ/id` (idempotentní) | stejné | ✅ |
| Reference | `Typ/id` | `Typ/id` | ✅ |
| ID pacientských výstupů | `Pxx-mdtNN-…` | `<pid>-hospNN-…` (`-kNN`, `-kNN-cdc`, `-cdc`, `-alNN`, `-risk`, `-prov`) | ✅ (MDTcore musí přidat vzory, §7) |
| Dokumenty | `DocumentReference`, text base64 v `attachment.data` | stejné, id = `doc_id` (`SYN-0008-epi07`) | ✅ |
| **Evidence ID** | `P03-img03`, `P03-img03#2` (odstavec) | `SYN-0008-epi07`, `SYN-0008-epi07#2` | ✅ formát |
| **Dělení odstavců** | `services/ai/text.py::split_paragraphs` (prázdný řádek nebo řádek-hlavička `^[A-ZÁ…][^\n:]{0,40}:`) | `parser.split_paragraphs` – **port 1:1** | ✅ (test v `test_core.py`) |
| AI obsah | `meta.security` AIAST (v3-ObservationValue) | stejné | ✅ |
| Původ | `Provenance`: `Device/mdt-copilot` (assembler) + Practitioner (verifier/attester) | `Device/kmz-cdc` (assembler) + lékař (verifier) | ✅ |
| Red flags | `DetectedIssue` (severity, implicated = zdroje) | alerty → `DetectedIssue` (`implicated` = dokumenty) | ✅ |
| Pacient | `Patient/P03` existuje v IRIS | `include_patient=false` → PULZ Patienta nepřepíše | ✅ |
| Code systems | `https://rakathon.example.org/fhir/…` | `https://kmz.example.org/fhir/…` (env `KMZ_FHIR_BASE`) | ✅ odděleně, bez kolizí |
| CDC stupeň | – | `Observation.code` SNOMED 789279006 + CodeSystem `…/clavien-dindo` (0…V) | ✅ |

## 4. REST kontrakt `GET /interop/v1/mdtcore/{case_id}?patient_id=P03`
Odpověď (typy z MDTcore ARCHITEKTURA §8.1/§8.2):
```jsonc
{
  "contract": "kmz-mdtcore/1",
  "producer": "kmz 0.1.0 (rules-v1)",
  "patient_id": "P03", "encounter_id": "P03-hosp01",
  "section": { "id": "postop", "title": "Pooperační průběh (Clavien–Dindo)" },
  "grade": "IIIa", "cci": 26.2, "confidence": 0.9, "needs_review": false,
  "claims": [   // MDTcore Claim
    { "id": "P03-hosp01-c00", "kind": "claim", "text": "Nejvyšší stupeň … IIIa (Absces – CT drenáž, D+7); CCI 26.2 …",
      "citations": ["SYN-0391-zav01#5", "SYN-0391-epi08#4"], "verification": "verified", "confidence": 0.9 }
  ],
  "red_flags": [ // MDTcore RedFlag
    { "id": "RF-CDC:P03-hosp01-k01", "rule": "RF-KMZ-CDC", "severity": "moderate", "title": "Pooperační komplikace Clavien–Dindo IIIa",
      "description": "…", "citations": ["SYN-0391-zav01#5", "SYN-0391-epi08#4"], "verification": "verified" }
  ],
  "timeline": [ { "date": "2026-01-08", "type": "procedure", "label": "Komplikace IIIa: Absces – CT drenáž", "evidence_id": "SYN-0391-zav01#5" } ],
  "fhir": { "bundle": "/cases/SYN-0391/fhir?patient_id=P03&include_patient=false", "overall_observation": "Observation/P03-hosp01-cdc" },
  "deep_link": "/case/SYN-0391",
  "ai_disclaimer": "Obsah vytvořila AI (AIAST). Podpůrný nástroj, ne diagnostika – potvrzuje lékař."
}
```
Pravidla: `rule` prefix `RF-KMZ-*` (`RF-KMZ-CDC`, `RF-KMZ-ALERT`, `RF-KMZ-UNDERDOC`); severity: ≥ IIIb → high, II–IIIa →
moderate, I → low; `kind:"missing"` když PULZ potřebuje revizi lékařem. Změna kontraktu = nová verze (`kmz-mdtcore/2`).

## 5. Opačný směr: MDTcore pacient jako vstup do PULZ (KMZ-026, COULD)
`fhir_input.py`: Bundle (collection/transaction nebo search výsledky z IRIS) → `Case`:
`DocumentReference.content.attachment.data` a `DiagnosticReport.presentedForm.data`/`conclusion` (base64) → dokumenty;
`Procedure` (chirurgická, poslední) → `OPE.Protokol` a **kotva D+0**; `Composition` (MDT) → kontext; `Observation`
(lab) → signály (CRP, Hb). ID dokumentů zůstanou původní (`P03-doc02`) → citace sedí v obou systémech.

## 6. Ověření v IRIS (KMZ-061)
```bash
docker run -d --name iris -p 52773:52773 intersystems/irishealth-community:latest-cd   # + iris_init dle MDTcore ARCH §4.2
# MDTcore: python manage.py ingest_dataset --patients P03 --skip-vectors
curl -s "localhost:8000/cases/SYN-0391/fhir?patient_id=P03&include_patient=false" > /tmp/kmz.json
curl -u SuperUser:SYS -H 'content-type: application/fhir+json' -d @/tmp/kmz.json http://localhost:52773/fhir/r4
curl -u SuperUser:SYS "http://localhost:52773/fhir/r4/Observation?patient=P03&code=789279006"
```
Pozor (z MDTcore): neznámé search parametry IRIS tiše ignoruje → filtry ověřit; `Observation.derivedFrom` smí jen na
povolené typy (my odkazujeme na DocumentReference ✅).

## 7. Patch pro MDTcore `services/fhir/ids.py` (KMZ-062, návrh – PR jen po domluvě)
```python
# _GLOBAL_RULES += 
    (r'kmz-cdc', 'Device'),
# _PATIENT_PREFIX: přijmout i pseudonymy PULZ
_PATIENT_PREFIX = re.compile(r'(P\d{2,3}|SYN-\d{4})-(.+)')
# _PATIENT_RULES += (výstupy PULZ)
    (r'hosp\d+', 'Encounter'),
    (r'hosp\d+-k\d+', 'Condition'),
    (r'hosp\d+-k\d+-cdc', 'Observation'),
    (r'hosp\d+-cdc', 'Observation'),
    (r'hosp\d+-al\d+', 'DetectedIssue'),
    (r'hosp\d+-risk', 'RiskAssessment'),
    (r'hosp\d+-prov(-r\d+)?', 'Provenance'),
    (r'hosp\d+-proc\d+', 'Procedure'),
    (r'(epi|zav|ope|prij|ris|labm|amb|anam|alerg|hzp|rcp|rcph)\d+', 'DocumentReference'),
```
**Ověřeno jejich kódem (pá 27. 11.):** s tímto patchem jejich `parse_evidence_id` rozpozná 1 132/1 132 Evidence ID (komplikace + alerty, všech 500 případů;
bez patche 0) a `resource_type_for_id` určí správně typ všech 5 078 resource ID z našich bundlů. Zkratky dokumentů PULZ jsou
zvolené tak, aby nekolidovaly s jejich vzory (`lab\d+` = DiagnosticReport → my `labm`; `hosp\d+` = náš Encounter → dokument
hospitalizace `hzp`). Odstavce: jejich `split_paragraphs` na všech 12 625 našich dokumentech = náš výsledek (91 545 odstavců).

## 8. Co se nesmí změnit bez obou týmů
Formát Evidence ID, algoritmus odstavců, konvence ID, `contract` verze, význam severity. Změna = nová verze + záznam
do tohoto dokumentu + R.U.Ch. `save decision`.
