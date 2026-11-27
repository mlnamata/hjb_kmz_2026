# PULZ v bodech – co musíme mít a jak to musí fungovat

## Co musíme odevzdat (podle zadavatelky)
- **Dashboard pro lékaře** na veřejné URL (Vercel), funguje i bez backendu (demo data).
- **Kompletní aplikaci**: backend (pravidla CDC + LLM + alerty + FHIR + audit), web, testy, nasazení na RPi.
- **Technický popis on-premise nasazení s lokálním LLM** (`docs/12_ON_PREMISE.md` + 1 slide).
- **Prezentaci + živé demo** (+ záložní video), čísla jen z ověřených výsledků.

## Co musí umět aplikace (MUST)
- **Návrh stupně Clavien–Dindo** (0, I, II, IIIa, IIIb, IVa, IVb, V) za celou hospitalizaci + seznam všech komplikací + CCI.
- **Citace u každého stupně**: doslovná věta ze zdroje, ověřená, klik → zvýraznění v dokumentu (Evidence ID `SYN-0008-epi07#2`).
- **Nejistota**: jistota v %, alternativní stupeň, „neurčeno“ (abstence). Nejisté případy jsou ve frontě první.
- **Human-in-the-loop**: lékař 1 klikem potvrdí / opraví (povinně s důvodem) / označí „nejasné“ → audit → zpětná vazba.
- **„Proč tento stupeň“**: CDC žebřík (u každé příčky splněno/nesplněno + citace) a čitelný reasoning trace.
- **Vizualizace hospitalizace**: EKG křivka (špička = komplikace, výška a barva = stupeň), **replay den po dni**.
- **Včasné varování**: alert s důkazy dřív, než to lékař zapíše, s **předstihem v hodinách**; **alerty jdou vypnout**.
- **Rizika při příjmu**: věk, ASA, DM, BMI, měkký pankreas, Wirsung, krevní ztráta, katetry.
- **„Mezi řádky“**: upozornění, když je zásah v dekurzech/op. protokolu, ale chybí v propouštěcí zprávě.
- **Změna pravidla za 30 min**: pravidla v YAML (`config/cdc_rules.yaml`), změna přes API nebo git, přepočet celého datasetu.
- **FHIR R4 export** (Condition, Observation CDC, DetectedIssue, Provenance s lékařem jako verifier, AIAST).
- **Kompatibilita s MDTcore**: stejné Evidence ID a odstavce, FHIR konvence, endpoint `/interop/v1/mdtcore/{id}`.
- **On-prem**: pravidla bez GPU a bez cloudu (běží na RPi), LLM lokálně (Ollama/vLLM), Claude API jen pro vývoj.

## Jak to funguje (tok dat)
1. **Vstup**: XML export hospitalizace → `parser.py` → dokumenty seřazené podle času (D+N), ID `SYN-0008-epi07`.
2. **Pravidla rozhodují**: `rules.py` čte průběh hospitalizace z propouštěcí zprávy i dekurzů a hledá **zásah**
   (léky / drenáž v LA / reoperace v CA / orgánová podpora / úmrtí) → stupeň + citace + `why` z YAML.
3. **LLM čte (volitelně)**: `llm.py` vytáhne komplikace, zásah, anestezii a orgány jako JSON + citace. Citace se
   ověří proti zdroji a vymyšlená citace sníží jistotu. `ensemble.py` porovná LLM s pravidly a neshodu pošle do fronty.
4. **Signály**: `signals.py` projde dekurzy den po dni (horečka, CRP, drén, ATB, hypotenze, kolekce, kultivace…) →
   alert s důkazy a předstihem; rizika při příjmu.
5. **API** (`api.py`, RPi :8000): fronta, detail, replay (`until_hours`), revize + audit (SQLite), FHIR, interop, config, upload.
6. **Web** (Vercel): fronta → detail (stupeň, rozhodnutí lékaře, EKG + replay, alerty, citace, žebřík, dokumenty).
7. **Výstup**: potvrzený/opravený stupeň → audit → FHIR Bundle (Observation `final`/`amended`, Provenance verifier).

## Jak pracujeme (tým)
- **4 Claude + RPi + lidé**, role A–H v `zadani/`, úkoly = **GitHub Issues** (`gh issue list --label role:X`).
- **R.U.Ch.** povinně: oblasti souborů, zámky, requesty, review, sdílená paměť (`docs/13_RUCH.md`).
- **Všichni pushují na `main`** přes `./scripts/sync.sh` (rebase + retry + kontrola tajemství), zálohy `./scripts/backup.sh`.
- **Main je vždy demo-schopný**: zelený `pytest`, `npm run build`. RPi si stáhne jen verzi, která projde testy.

## Raspberry Pi (provoz)
- Člověk: OS + SSH + Claude Code + klon repa → vloží **prompt z `RASPBERRY_PI.md` §B**.
- Claude na RPi: `setup.sh --tunnel [--ruch-hub]` → `doctor.sh` (0 FAIL) → nahlásí URL → připojí se do R.U.Ch. jako `G-RPi`.
- Auto-update každé 2 min, testy před restartem, rollback při chybě, pauza při živé změně pravidel z API.
