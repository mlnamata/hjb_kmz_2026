# Clavien–Dindo: pravidla, hranice a jak je měnit

## Stupně (Dindo 2004)
| Stupeň | Definice | Typické zásahy (CZ zkratky) |
|---|---|---|
| **0** | běžný průběh | – (plánovaná JIP/ORIM k monitoraci, profylaxe, standardní analgezie) |
| **I** | odchylka bez farmakologické/chirurgické/endoskopické/radiologické intervence | antiemetika, antipyretika, analgetika, diuretika, **elektrolyty**, fyzioterapie, **otevření rány u lůžka**, převazy, NGS |
| **II** | farmakoterapie nad rámec I | **ATB**, **transfuze (TU erymasy)**, **PN/TPN**, amiodaron, terapeutický somatostatin, vankomycin |
| **IIIa** | zákrok **bez** celkové anestezie | CT/UZ drenáž v LA, **PTD**, hrudní drenáž, endoskopie, ERCP, angioembolizace |
| **IIIb** | zákrok **v celkové anestezii** | relaparotomie, revize na sále, resutura v CA, adheziolýza |
| **IVa** | selhání **1 orgánu** (JIP/ORIM) | UPV (plíce), CVVHDF/dialýza (ledviny), vazopresory (oběh) |
| **IVb** | selhání **≥ 2 orgánů** / MODS | kombinace výše |
| **V** | úmrtí | „exitus letalis“, „Nemocný ZEMŘEL“ |

Stupeň komplikace = nejvyšší zásah, který si vyžádala. **Stupeň pacienta = nejvyšší ze všech komplikací.**
**CCI** = √(Σ wᵢ)/2, váhy I 300, II 1750, IIIa 2750, IIIb 4550, IVa 7200, IVb 8550, V = 100.

## Hranice, kde chybují LLM i lidé (a jak je řešíme)
| Hranice | Problém | Řešení v systému |
|---|---|---|
| 0 / I | „mírná nauzea odezněla“, biochemický únik, subfebrilie | katalog + `borderline` → nižší jistota, alternativa; expertka rozhodla nauzea = 0 |
| I / II | prokinetika, NGS vs PN | PN = II, prokinetika = I (label SYN-0009) |
| IIIa / IIIb | **typ anestezie často chybí** („převezen na sál“) | op. protokol (OperaceTyp, „v CA“) jako důkaz; když chybí → `anesthesia_unknown` → fronta |
| III / IV | pobyt na JIP ≠ IV | IV jen při orgánové podpoře; `icu_monitoring` exkluze |
| IVa / IVb | počet orgánů | detektor `organ_failure` (respirační, oběhové, renální, jaterní, neuro, koagulace) + MODS |
| IV / V | úmrtí po IVb | úmrtí vždy V; RA/rodinná anamnéza vyloučena |

## Kde jsou pravidla
`config/cdc_rules.yaml`:
- `negations` + `negation_window_chars`: co ruší shodu („bez nutnosti…“).
- `exclusions`: co z události udělá „nic“ (monitorace, profylaxe, návrat na JIP).
- `interventions`: **obecné detektory zásahů** (doménově nezávislé, robustnost na jiné obory).
- `organ_failure`, `mods_patterns`: IVa vs IVb.
- `catalog`: známé komplikace (pattern → stupeň + `why` + volitelně `borderline`).

Regexy běží na textu **lowercase bez diakritiky** (délka zachována → citace sedí). Pořadí v katalogu = priorita (první shoda vyhrává).

## Jak změnit pravidlo (≤ 5 min)
1. Uprav `config/cdc_rules.yaml` (přidej `why`, ať to vidí lékař v UI).
2. `cd backend && python -m kmz.cli rules-check && pytest -q`
3. Přidej test do `backend/tests/test_core.py` (parametrize `test_grades`).
4. `python -m kmz.cli silver` a podívej se, kolik případů se změnilo: `git diff --stat data/processed/`.
5. `./scripts/sync.sh "[B] rules: …"`. RPi si to do 2 min stáhne a restartuje API. Nebo živě: `PUT /config/rules`.
