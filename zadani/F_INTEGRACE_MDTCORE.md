# Zadání F – Integrace s MDTcore (B + C, s týmem MDTcore)

## Startovní prompt
```
Řešíš integraci PULZ (https://github.com/mlnamata/hjb_kmz_2026) s MDTcore (https://github.com/Plokar/Rakhaton2026,
Rakathon 2026: Next.js + Django + InterSystems IRIS for Health FHIR R4). Přečti docs/14_INTEROP_MDTCORE.md (spec),
backend/kmz/fhir.py, backend/kmz/interop.py a v MDTcore ARCHITEKTURA.md §4.3–4.4, §5.2, §8 a
WEB_Template/backend/services/fhir/ids.py. Úkoly: gh issue list --label role:F. R.U.Ch.: pracuješ v oblasti B nebo C.
Do repa MDTcore nic nepushuj bez souhlasu jeho týmu – připrav patch/PR návrh.
```

## Proč
Výzva chce nástroj, který jde nasadit v nemocnici. Ukázat, že PULZ mluví **stejným jazykem jako jiný nemocniční
systém** (FHIR R4 v IRIS, stejné Evidence ID, Provenance, AIAST), je silný argument pro důvěryhodnost, použitelnost
i pro cenu InterSystems. Klinicky: po operaci se pacient vrací na **re-MDT** (adjuvantní léčba) a závažná pooperační
komplikace je pro komisi zásadní informace.

## Úkoly
- **KMZ-060** Domluva kontraktu `kmz-mdtcore/1` s týmem MDTcore (lidé KMZ-086 navážou kontakt). Výstup: potvrzení + případné změny v `docs/14`.
- **KMZ-061** IRIS for Health Community v Dockeru (`intersystems/irishealth-community`, FHIR `/fhir/r4`, viz MDTcore ARCH §4.2),
  nahrát MDTcore pacienta P03 (jejich ingest) a pak náš Bundle: `GET /cases/SYN-0391/fhir?patient_id=P03&include_patient=false`
  → `POST /fhir/r4` (transaction). Ověřit `GET Observation?patient=P03&code=789279006`. Postup do `docs/14` §6.
- **KMZ-062** Patch pro MDTcore `services/fhir/ids.py`: vzory `hosp\d+(-k\d+)?(-cdc)?` → Observation/Condition, `hosp\d+-al\d+` →
  DetectedIssue, `hosp\d+-risk` → RiskAssessment, `hosp\d+-prov(-r\d+)?` → Provenance, `hosp\d+` → Encounter, `kmz-cdc` → Device,
  a prefix pacienta i pro `SYN-\d{4}`. Návrh v `docs/14` §7 (diff), PR do jejich repa jen po domluvě.
- **KMZ-063** (tým MDTcore) sekce „Pooperační průběh“ v jejich podkladu: čte `GET /interop/v1/mdtcore/{id}` nebo přímo FHIR z IRIS.
- **KMZ-064** Demo scénář: P03 (resekce jaterních metastáz – jejich MDT otázka) → syntetický pooperační průběh → PULZ → re-MDT.

## Hotovo když
Bundle projde zápisem do IRIS bez chyby, MDTcore resolver rozpozná naše ID, a v pitchi je 1 slide „PULZ + MDTcore“.
