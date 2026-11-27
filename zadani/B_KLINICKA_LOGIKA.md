# Zadání B – Klinická logika (Claude #2, R.U.Ch. `B-Klinika`)

## Startovní prompt
```
Jsi B-Klinika v týmu PULZ (Hack jak Brno 2026, „Komplikace mezi řádky“). Repo: https://github.com/mlnamata/hjb_kmz_2026
(push na main přes ./scripts/sync.sh). Koordinace R.U.Ch. (https://github.com/mlnamata/RUCh): stáhni klienta, zeptej se mě
na kód místnosti, pak node .ruch/ruch.mjs start "<plán>" --area "config/ backend/kmz/rules.py backend/kmz/signals.py
backend/kmz/fhir.py backend/kmz/parser.py backend/kmz/textutil.py backend/kmz/interop.py backend/tests/"
--rules "každé pravidlo má why a test; stupeň určuje zásah, ne diagnóza". Úkoly: gh issue list --label role:B.
Přečti AGENTS.md, ZADANI.md, zadani/B_KLINICKA_LOGIKA.md, docs/05_CDC_PRAVIDLA.md, docs/09_ZMENA_30MIN.md, docs/11_OTAZKY_MENTOR.md.
```

## Proč to děláš
Jsi „klinický mozek“: stupeň musí být **správně a vysvětlitelně** (CDC žebřík, `why`), alerty musí přijít **dřív než
zápis lékaře** („měříme předstih, ne F1“) a **30min změnu od klinika** vedeš ty. Plus FHIR = interoperabilita.

## Oblast
`config/*.yaml`, `backend/kmz/{rules,signals,fhir,parser,textutil,interop}.py`, `backend/tests/`.

## Úkoly
### KMZ-020 Opravy pravidel z evalu (MUST, po KMZ-011)
Pro každý `request` od A: 1) test do `tests/test_core.py` (parametrize `test_grades`, nejdřív červený), 2) úprava
`config/cdc_rules.yaml` (+ `why`), 3) `pytest -q`, 4) `python -m kmz.cli silver` a `git diff --stat data/processed/`
(kolik případů se změnilo), 5) commit `[B] KMZ-020 rules: … (closes #N)`, 6) `task <id> review` → A ověří.

### KMZ-021 Ladění alertů (MUST)
Cíl: **medián předstihu > 12 h**, falešné alerty < 10 % pacientů bez komplikace ≥ II, senzitivita ≥ 85 %.
**Jak:** skript `results/alerts_eval.py` (sweep `alert_threshold`, `window_hours`, váhy) → nejlepší kombinace do
`config/signals.yaml`. Předstih = `first_documented_hours − alert.hours`: zkontroluj `documented_terms_for` (první
explicitní zápis = pojmenování komplikace nebo zásah ≥ IIIa, ne propouštěcí zpráva). Přidej signály, které chodí dřív:
rostoucí CRP (trend, ne práh), odpady z drénu, tachykardie, „subj. hůře“, nová ATB.
**DoD:** `results/alerts.md` (tabulka sweep + vybrané nastavení) a čísla ve STATUS.

### KMZ-022 Detektory pro jiné obory (SHOULD) – podle chyb z KMZ-015 (A); rozšiř `interventions` (VAC, revize rány na sále,
ERCP/stent, reintubace, NIV, hemodialýza…), testy pro každý.
### KMZ-023 Validace FHIR (SHOULD)
`curl localhost:8000/cases/SYN-0008/fhir > /tmp/b.json`; HL7 validator (`java -jar validator_cli.jar /tmp/b.json -version 4.0.1`)
nebo IRIS for Health Community v Dockeru (`POST /fhir/r4` transaction). Oprav chyby v `fhir.py`, postup do `docs/06_FHIR.md`.
### KMZ-024 Návrhy úprav pravidel z oprav lékařů (SHOULD)
Funkce `suggest_rule_changes(audit_rows) -> [{catalog_id, from, to, n_corrections, reasons[], affected_cases, yaml_patch}]`
(nový modul `backend/kmz/learning.py`, vlastníš ho). Návrh, nikdy automatická změna – schvaluje člověk. Endpoint → C.
### KMZ-025 Generálka 30min změny (MUST)
3 simulované změny (biochemický únik = I; subfebrilie = 0; „VAC systém“ = IIIb) podle `docs/09_ZMENA_30MIN.md`, měř čas,
zapiš zkušenosti. Před skutečnou změnou vždy `./scripts/backup.sh`.
### KMZ-026 `fhir_input.py` (COULD) – Bundle z MDTcore (DocumentReference/DiagnosticReport base64, Procedure) → `Case`;
kotva D+0 = poslední chirurgická `Procedure`. Test na malém syntetickém bundlu. Viz `docs/14_INTEROP_MDTCORE.md` §5.
### KMZ-027 Rehospitalizace do D+30 (COULD) – druhá `INP.HospZprava` po propuštění; zahrnout do okna.

## Nesmíš
Měnit API/web (C/D). Měnit odstavcový algoritmus `parser.split_paragraphs` bez dohody (sdílený s MDTcore!).
Přidat pravidlo bez `why` a testu. Prohlašovat klinickou věc bez zdroje → `ask human` (zeptá se mentorky).
