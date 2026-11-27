# Podklad: detailní zadání úkolů T01–T34 (NENÍ task board)

> ⚠️ **Task board je `TASKS.md` + GitHub Issues** a pracovní postup je v `AGENTS.md` (R.U.Ch., `status:doing`, `closes #N`).
> Tento soubor obsahuje jen podrobná kritéria „Hotovo když“ z plánu (`docs/15_PLAN_IMPLEMENTACE.md`) a review
> (`docs/16_AUDIT_A_REVIEW.md` kap. 4). Úkoly jsou přenesené do issues, mapování je v tabulce níže.
> Stav se tu **nevede**.

## Mapování T → KMZ / issue
| T | Kam to přešlo |
|---|---|
| T01 | KMZ-080 #49 + KMZ-010 #1 (komentář) |
| T02 | KMZ-020 #10 (komentář) |
| T03 | CI – zatím bez issue (navázat na #1) |
| T04 | KMZ-034 #22 |
| T05, T21 | KMZ-012 #3, KMZ-013 #4 |
| T06 | KMZ-012 #3 (1–2 modely) |
| T07 | **KMZ-019 #63** (nové) |
| T08, T11 | **KMZ-029 #59** (nové; množina stupňů z uzlů místo conformal) |
| T09 | **KMZ-037 #60** (nové) |
| T10 | **KMZ-049 #64** (nové) |
| T12, T26, T33 | KMZ-021 #11 (komentář), posuvník prahu KMZ-046 #31 |
| T13 | KMZ-061 #41 (odloženo do potvrzení bonusu) |
| T14 | KMZ-033 #21 / replay – závisí na #58 a #11 |
| T15 | KMZ-014 #5, KMZ-042 #27 |
| T16 | KMZ-041 #26 |
| T17, T25 | KMZ-036 #24, `docs/12_ON_PREMISE.md` |
| T18, T22 | KMZ-052 #36, KMZ-051 #35, KMZ-053 #37, KMZ-073 #48 (komentáře) |
| T19 | KMZ-015 #6 |
| T20 | součást KMZ-028 #58 (lokální exkluze) |
| T23, T24 | škrtnuto (KMZ-043 #28 odloženo) |
| T27, T30 | pruhy pod EKG – zatím bez issue (po #11) |
| T28 | KMZ-033 #21 (CSV export) |
| T29 | **KMZ-028 #58** (nové) |
| T31 | **KMZ-038 #61** (nové), souvisí #14, #15, #29 |
| T32 | **KMZ-039 #62** (nové) |
| T34 | KMZ-010 #1 (komentář) |

## B0. Review so 28. 11.: pořadí, škrty, opravené závislosti

> Výsledky měření nad 500 případy jsou v `docs/16_AUDIT_A_REVIEW.md` kap. 4. Níže je jen to, co mění práci.

**Pořadí na sobotu (platí přednostně):**
1. **Nahrát `data/labels.csv`.** Musí to dnes udělat ten, kdo soubor má. Blokuje T02, T03 a regresní gate.
2. **T29:** `between_lines` pro I/II + žádný příznak a žádná pokuta v replayi, když chybí závěrečná zpráva.
3. **T26:** výpočet předstihu měřit proti času zásahu.
4. **T08:** strom na úrovni komplikace s tabulkou kontrafaktů.
5. **T31:** náhled změny pravidla.
6. **T07:** LLM jako extraktor faktů.
7. **T30 + T27:** vizuální pruhy pod EKG.

**Škrtnuto do freeze:**
- T11 conformal: nahrazeno deterministickou množinou z otevřených uzlů
- T23 znalostní báze ATC
- T24 přehled oddělení
- DRG / Epikríza Guard (bývalá půlka T29)
- T13 IRIS: dokud InterSystems nepotvrdí bonus, stačí export Bundle

**Zmenšeno:** T06 (1–2 modely).

**Opravené závislosti:**
- T14 nově závisí na T26 i T29.
- T29 nezávisí na T08 a je P0 / M1.
- T26 a T29 jsou jen opravy. Nové funkce se oddělily do T30 (pruhy, iatrogenní stopa) a T31 (náhled změny pravidla).

**Do pitche NEříkat:**
- „zaručené pokrytí 90 %“
- „přepočet 500 případů pod 0,5 s“ (naměřeno 10,2 s)
- částky CZ-DRG
- „~8 s“ u lokálního LLM, dokud to nikdo nezměří

## B. Úkoly

> Formát je strojově čitelný (`### Txx · název` + řádek s metadaty). Při úpravě zachovej strukturu.

### T01 · Labely do data/ + eval report s dev/holdout splitem
- role: A · prio: P0 · milník: M1 · typ: feature · závisí na: —
- soubory: `data/labels.csv`, `backend/kmz/evaluate.py`, `results/`

**Cíl:** Expertní labely jsou v repu a každý vidí stejná čísla a matici záměn na dev i holdout části.

**Hotovo když:**
- [ ] `labels.csv` je v `data/labels.csv` (commit)
- [ ] deterministický split dev/holdout 50/50 podle hashe pseudonymu (`evaluate.py`, např. `--split dev|holdout|all`)
- [ ] `results/eval_rules.md`: accuracy, macro-F1, per-class tabulka a confusion matrix pro dev, holdout i vše
- [ ] čísla zapsaná v `docs/STATUS.md` (sekce Společné)
- [ ] **Pozor:** split podle hashe pseudonymu **není nezávislý holdout**, protože obě půlky obsahují stejných ~30 šablon a vyjde stejné číslo. Hlavní poctivá **trojice čísel** je:
  1. s propouštěcí zprávou
  2. bez propouštěcí zprávy (T29)
  3. jiný obor (T19)

  Samotných 100 % na syntetice vypadá na pódiu jako overfit.

**Ověření:** `cd backend && python -m kmz.cli eval --labels ../data/labels.csv --pred ../data/processed/predictions_rules.jsonl`

### T02 · Opravit chyby I→0 (21 případů biochemického úniku) bez overfitu + sladit s LLM
- role: B · prio: P0 · milník: M1 · typ: bug · závisí na: T01
- soubory: `config/cdc_rules.yaml`, `backend/kmz/rules.py`, `backend/tests/`

**Cíl:** Audit ukázal (`docs/16_AUDIT_A_REVIEW.md`, kap. 2.1), že ostatní mírné komplikace (serom, ileus, PONV+NGS, hypokalémie, subfebrilie = 54 případů) pravidla **už chytají** a **všech 21 chyb `I → 0` dělá jediná položka `biochemical_leak`** (`grade: "0"` v YAML vs. `I` v `labels.csv` při prodloužené drenáži, např. *„drén ponechán do D+9“*). Mentorka zároveň určila, že mírná nauzea odeznělá spontánně = **0**.

**Hotovo když:**
- [ ] `biochemical_leak` → `grade: I`, `borderline: ["0"]`. Rozlišení „prostý BL vs. BL s prodlouženou drenáží“ **nedělat**: na datech ho nejde ověřit, protože všech 21 izolovaných BL má label I. Zeptat se mentorky (`docs/11`, otázka 5 je bez odpovědi).
- [ ] **před opravou** uložit `config/demo_before.yaml` se starým pravidlem (`BL = 0`) pro demo přechodu „1 rozhodnutí = 21 případů“ (T31). Jinak už v sobotu dopoledne nebude co opravovat.
- [ ] předat handoff roli A (nebo upravit v rámci T05), aby `SYSTEM_PROMPT` v `backend/kmz/llm.py:107` netvrdil natvrdo, že každý biochemický únik je `0` (jinak se pravidla a LLM rozhádají na 31 případech!)
- [ ] úpravy ladit **jen podle dev části**; reportovat dev i holdout (recall I ≥ 0,9, ostatní třídy bez poklesu)
- [ ] testy pro BL s prodlouženou drenáží (`I`) i spontánně odeznělou nauzeu (`0`)
- [ ] `predictions_rules.jsonl`, `silver_labels.csv` a `export-web` přegenerované

**Ověření:** `cd backend && pytest -q && python -m kmz.cli predict --method rules && python -m kmz.cli eval --labels ../data/labels.csv --pred ../data/processed/predictions_rules.jsonl`

### T03 · CI na GitHub Actions + regresní gate
- role: C · prio: P0 · milník: M1 · typ: chore · závisí na: T01
- soubory: `.github/workflows/ci.yml`

**Cíl:** Každý push na main ověří, že demo funguje.

**Hotovo když:**
- [ ] job backend: Python 3.11, `pip install -e ".[dev]"`, `pytest -q`, `python -m kmz.cli rules-check`
- [ ] regresní gate: `predict --method rules` + eval proti `data/labels.csv`; selže, když accuracy nebo macro-F1 klesne pod práh (práh v souboru `results/eval_threshold.json`)
- [ ] job web: Node 20, `npm ci`, `npm run build` (bez `NEXT_PUBLIC_API_URL` → fallback demo data)
- [ ] badge v `README.md`, CI zelené na main

**Ověření:** záložka Actions; `gh run list --limit 3`

### T04 · Zabezpečit veřejné demo API + ošetřit RPi update vs. živá změna configu
- role: C · prio: P0 · milník: M1 · typ: bug · závisí na: —
- soubory: `backend/kmz/api.py`, `RASPBERRY_PI.md`, `deploy/rpi/`

**Cíl:** Tunel z RPi nesmí umožnit přepsat pravidla komukoli a `deploy/rpi/update.sh` (`git reset --hard`) nesmí tiše smazat živou změnu pravidel při „30min změně od klinika“.

**Hotovo když:**
- [ ] `KMZ_ALLOW_CONFIG_WRITE` má default `0`; zápis configu a upload jen s hlavičkou `X-KMZ-Token` (env `KMZ_ADMIN_TOKEN`)
- [ ] CORS z env `KMZ_CORS_ORIGINS` (doména Vercelu + localhost)
- [ ] `PUT /config/{name}` ukládá runtime override do `data/config_override_{name}.yaml` (v `.gitignore`), odkud ho `Service` čte přednostně, nebo je v `docs/09_ZMENA_30MIN.md` a `RASPBERRY_PI.md` jasně zdokumentováno okamžité commitnutí do gitu
- [ ] test přes `TestClient`: PUT /config bez tokenu → 403
- [ ] `/health` vrací git SHA, hash pravidel, provider, model a počet případů

**Ověření:** `cd backend && pytest -q`

### T05 · OpenAI-kompatibilní provider pro lokální LLM + Smart Clinical Digest
- role: A · prio: P0 · milník: M1 · typ: feature · závisí na: —
- soubory: `backend/kmz/llm.py`, `backend/tests/`, `.env.example`

**Cíl:** Jeden provider pro on-prem (`KMZ_LLM_PROVIDER=openai_compat`, `KMZ_LLM_BASE_URL` pro vLLM/Ollama `/v1`, `KMZ_LLM_MODEL`) + **Smart Clinical Digest** v `case_to_prompt()`, který zkrátí vstup z ~5 000 na ~1 000–1 400 tokenů pro 3–4× rychlejší a přesnější běh malého modelu offline.

**Hotovo když:**
- [ ] výstup omezený JSON schématem (`response_format` json_schema); ve `SCHEMA["properties"]` i `required` je volné pole **`reasoning` PRVNÍ** (teď je v `llm.py:45,82` poslední!)
- [ ] **Smart Clinical Digest** v `case_to_prompt()`: vynechat `PAC.Anamneza` (100% eliminace pasti *„otec zemřel“* v RA!), ze `ZaverecnaZprava` oříznout zopakovanou anamnézu a tabulku min/max biochemie na konci, u klidných `INP.Epikriza` nechat jen klinické tělo bez duplicitních hlaviček
- [ ] sladit `SYSTEM_PROMPT` (`llm.py:107`) s pravidly pro biochemický únik s prodlouženou drenáží (T02)
- [ ] citace vždy ověřit přes `verify_quote` proti původnímu `d.text`; timeout a retry; při chybě fallback na pravidla
- [ ] opravit `StopIteration` v `llm.py:160`; test s mockovaným HTTP (bez sítě) + smoke test na 3 případech proti lokální Ollamě

**Ověření:** `cd backend && pytest -q -k llm`

### T06 · Porovnání lokálních modelů (bake-off) pro on-prem
- role: A · prio: P1 · milník: M2 · typ: feature · závisí na: T05
- soubory: `results/bakeoff.md`, `docs/12_ON_PREMISE.md`

**Cíl:** Doporučit konkrétní lokální model s reálnými čísly.

**Hotovo když:**
- [ ] **1–2 modely** přes Ollamu (např. Qwen 7–14B, případně Mistral-Nemo 12B / Phi-4 14B) na **40 stratifikovaných** případech (dev). Rozsah je zmenšený podle review.
- [ ] metriky: validní JSON %, přesné citace %, shoda stupně s labely, latence na případ (se Smart Clinical Digestem), HW nároky
- [ ] tabulka v `results/bakeoff.md` + doporučení do `docs/12_ON_PREMISE.md`

**Ověření:** `results/bakeoff.md` existuje a čísla jdou reprodukovat příkazem uvedeným v souboru

### T07 · LLM jako extraktor faktů („dva čtenáři, jeden rozhodčí“) + předpočet
- role: A · prio: P1 · milník: M2 · typ: feature · závisí na: T05, T08
- soubory: `backend/kmz/llm.py`, `backend/kmz/ensemble.py`, `data/processed/predictions_ensemble.jsonl`, `backend/prompts/`

**Cíl:** Dnešní ensemble odporuje heslu „LLM čte, pravidla rozhodují“. `ensemble.py:37` bere stupeň od toho, kdo si víc věří, a LLM si jistotu hlásí sám, takže rozhoduje LLM. Oprava je zároveň zjednodušení: **LLM vrací jen fakta** (zásah, anestezie, orgány, citace) a **stupeň počítá stejná funkce jako u pravidel** (strom z T08). Pravidla a LLM se pak porovnávají **na úrovni faktu**, každý se svou citací (*„pravidla: anestezie neuvedena · LLM: ‚výkon v CA‘“*). Neshoda ve faktu pošle případ do fronty.

**Hotovo když:**
- [ ] ze schématu v `llm.py` vyhodit `grade`, `overall_grade` a `confidence`; zůstanou fakta + citace
- [ ] `ensemble.py`: stupeň z faktů spojených přes strom; neshoda ve faktu → `needs_review` s důvodem a oběma citacemi
- [ ] uzly stromu se zdrojem `llm` se plní z těchto faktů
- [ ] cache LLM odpovědí podle `hash(provider, model, PROMPT_VERSION, case)` v `data/cache/`
- [ ] křížová kontrola tvrdých faktů: 2. pooperační `OPE.Protokol` bez zákroku u LLM, „ZEMŘEL“ bez úmrtí, CVVHDF/UPV/noradrenalin na ORIM bez orgánové podpory → `needs_review` + flag s důvodem
- [ ] `predictions_ensemble.jsonl` pro všech 500 případů a `service.py` ho načte
- [ ] verze promptu a modelu jsou ve výstupu

**Ověření:** `curl localhost:8000/cases/SYN-0010` obsahuje LLM evidence a křížovou kontrolu

### T08 · Hierarchický rozhodovací strom CDC s uzly + kontrafakty (backend)
- role: B · prio: P0 · milník: M1 · typ: feature · závisí na: —
- soubory: `backend/kmz/rules.py`, `config/cdc_rules.yaml`, `backend/kmz/schemas.py`, `web/lib/types.ts`, `backend/tests/`

**Cíl:** Predikce obsahuje uzly s odpovědí `yes|no|unknown`, citací a zdrojem (`rules|llm|doctor`). **Pozor z auditu (`docs/16_AUDIT_A_REVIEW.md`, kap. 2.4):** uzly nesmí být naivně ploché – když lékař u pacienta se zákrokem přepne `general_anesthesia: yes → no`, stupeň musí klesnout ze `IIIb` na **`IIIa`** (ne na `II`/`0`!).

Hierarchické uzly shora:
1. `death` (*Zemřel pacient?*) → `yes = V`
2. `organ_failure` (*Selhání orgánu s podporou na JIP/ARO?*) → pokud `yes`, poduzel `multi_organ` (*≥ 2 orgány / MODS?*): `yes = IVb`, `no = IVa`, `unknown = IVa` (alt. `IVb`)
3. `intervention` (*Chirurgický, endoskopický nebo RDG zákrok?*) → pokud `yes`, poduzel `general_anesthesia` (*V celkové anestezii?*): `yes = IIIb`, `no = IIIa`, `unknown = IIIa` (alt. `IIIb`)
4. `extra_drugs` (*Farmakoterapie nad rámec st. I – ATB, transfuze, PN, antiarytmika?*) → `yes = II`
5. `deviation` (*Odchylka od běžného průběhu – převazy, NGS, ionty, prokinetika, prodloužený drén?*) → `yes = I`, jinak `0`.

**Strom je na KOMPLIKACI, ne na pacientovi.** Stupeň CDC je vlastnost komplikace a CCI se počítá ze všech komplikací. Pacientský strom neumí říct, které komplikaci se po přepnutí uzlu změnil stupeň, ani zachytit dva zákroky (jeden v LA, druhý v CA). Stupeň pacienta je maximum přes komplikace.

**Hotovo když:**
- [ ] `Complication.nodes` (strom pro každou komplikaci) a stupeň pacienta = max; `grade_from_nodes(nodes)` vrací stupeň komplikace, seznam nejistých uzlů s alternativou; CCI ze všech komplikací; přepnutí `general_anesthesia: yes → no` při `intervention=yes` vrací `IIIa`!
- [ ] backend posílá **hotovou tabulku kontrafaktů** pro každou komplikaci (uzel × hodnota → stupeň komplikace, stupeň pacienta, CCI), aby web nemusel logiku duplikovat v TypeScriptu
- [ ] v `config/cdc_rules.yaml:103` (`organ_failure.respiratory`) odstranit prosté `"intubac"` (nechat `upv`, `umel[a-z]* plicni ventilac`, `reintubac`, `respiracni selhan`), aby anestezie na sále u krvácejícího pacienta nedávala falešné `IVb`
- [ ] `counterfactuals(nodes)`: „kdyby <uzel>=<hodnota> → <stupeň>“ (v lidsky čitelné češtině pro UI)
- [ ] `Prediction.nodes` a `Prediction.counterfactuals` jsou **volitelná** pole; `types.ts` upraven ve stejném commitu; spuštěn `export-web`
- [ ] testy: konzistence uzly ↔ stávající stupeň na všech 500 případech + test přepnutí `IIIb → IIIa` a `IVb → IVa`; `kmz show SYN-0010` vypíše strom

**Ověření:** `cd backend && pytest -q && python -m kmz.cli show SYN-0010`

### T09 · API: lékař přepne uzel → přepočet stupně i CCI + audit
- role: C · prio: P0 · milník: M2 · typ: feature · závisí na: T08
- soubory: `backend/kmz/api.py`, `backend/kmz/service.py`, `backend/kmz/store.py`

**Cíl:** `POST /cases/{id}/nodes` s tělem `{node, value, reviewer, note?}` vrátí přepočtenou predikci (včetně přepočteného `grade`, `counterfactuals` a `cci`) a uloží strukturovaný audit (uzel, z čeho, na co, kdo, kdy, verze pravidel).

**Hotovo když:**
- [ ] endpoint + test přes `TestClient` (vč. ověření, že přepnutí `general_anesthesia` na `no` změní `IIIb → IIIa` a upraví `cci`); tělo obsahuje i `complication_id`
- [ ] **přepnutí uzlu zapíše stejný záznam revize jako `ReviewPanel`**, jinak ho `final_grade` v `service.py:77` neuvidí
- [ ] `/feedback.csv` obsahuje opravy uzlů (strukturovaný důvod = změněný uzel)
- [ ] `GET /cases/{id}/audit` ukazuje historii uzlů a FHIR `Observation`/`Provenance` reflektuje opravu

**Ověření:** `cd backend && pytest -q -k nodes`

### T10 · UI: sjednocený interaktivní Rozhodovací strom (nahrazuje duplicitní Ladder)
- role: D · prio: P0 · milník: M2 · typ: feature · závisí na: T08
- soubory: `web/components/DecisionTree.tsx`, `web/app/case/[id]/page.tsx`

**Cíl:** **Pozor z auditu:** nepřidávat třetí box vedle stávajících `Ladder.tsx` a `ReviewPanel.tsx` (zdvojilo by se 7 stupňů CDC!). Sjednotit `Ladder` a `DecisionTree` do **jednoho interaktivního panelu rozhodovacího stromu**, kde má každý uzel ANO/NE/NEVÍM, klikací citaci do `DocViewer`, kontrafakt (*„Kdyby bez CA → IIIa“*) a 1-klikové přepnutí s okamžitým přepočtem stupně i **CCI**.

**Hotovo když:**
- [ ] **žádná druhá implementace logiky v TypeScriptu:** web jen vybírá z tabulky kontrafaktů z backendu (T08). Funguje tak s demo JSON i s živým API (T09).
- [ ] strom zobrazený po komplikacích (u pacienta se dvěma zákroky dva stromy)
- [ ] nejisté uzly (`unknown`) jsou vizuálně zvýrazněné (přerušovaně), u stupně svítí alternativa i rozpad CCI po komplikacích
- [ ] nahrazuje statický `Ladder` bez ztráty informace „proč ne vyšší / nižší stupeň“
- [ ] text „Podpůrný nástroj, ne diagnostika.“ je viditelný; `npm run build` OK

**Ověření:** `cd web && npm run build && npm run dev` → `/case/SYN-0010`

### T11 · Množina možných stupňů z otevřených uzlů (místo conformal)
- role: B · prio: P1 · milník: M2 · typ: feature · závisí na: T08
- soubory: `backend/kmz/rules.py`, `backend/kmz/schemas.py`, `web/lib/types.ts`

**Cíl:** Conformal triáž je **škrtnutá**. Jistota má jen tři hodnoty (0,95 / 0,9 / 0,7) a přesnost je ~100 %, takže by vyšly samé jednoprvkové množiny a `needs_review = len(grade_set) > 1` by frontu vyprázdnil. Garance pokrytí se navíc nepřenáší na reálná data. Množinu stupňů proto odvodíme **deterministicky z otevřených uzlů stromu** (neznámá anestezie dá `{IIIa, IIIb}`).

**Hotovo když:**
- [ ] `grade_set` = stupně dosažitelné přes uzly s `unknown`; je to **volitelné** pole v kontraktu
- [ ] `needs_review = len(grade_set) > 1 or rank(grade) >= rank("IVa")` (IV/V vždy k revizi, jeden řádek)
- [ ] frontu tvoří reálně sporné případy (dnes 46: 43× I, 3× IIIa, všechny ze sporných položek katalogu); test ověří, že není prázdná

**Ověření:** `cd backend && pytest -q`; `/cases` vrací neprázdnou frontu

### T12 · Oprava offsetů evidence v signals.py + testy signálů
- role: B · prio: P0 · milník: M1 · typ: bug · závisí na: —
- soubory: `backend/kmz/signals.py`, `backend/tests/`

**Cíl:** Offsety citací u `OPE.Protokol` v `risk_factors` musí ukazovat do zobrazovaného `d.text` (`signals.py:147-166`). Hranice regexu pro číselné hodnoty musí být ošetřené.

**Hotovo když:**
- [ ] test: každá `Evidence` u signálu, alertu i rizikového faktoru má platné offsety a `d.text[start:end]` sedí na всех 500 případech
- [ ] jednotkové testy hranic číselných regexů (CRP, Wirsung, BMI, krevní ztráta)

**Ověření:** `cd backend && pytest -q -k signal`

### T13 · FHIR Bundle → InterSystems IRIS for Health (Docker)
- role: B · prio: P2 · milník: M2 · typ: feature · závisí na: —

> Škrtnuto do freeze, **dokud InterSystems nepotvrdí bonus**. Do té doby stačí export Bundle (`GET /cases/{id}/fhir`).
- soubory: `backend/kmz/fhir.py`, `docs/06_FHIR.md`

**Cíl:** Bundle z `GET /cases/{id}/fhir` (včetně uzlů stromu v `Observation.component` a `Provenance`) se nahraje do IRIS FHIR serveru a dá se dotázat.

**Hotovo když:**
- [ ] IRIS běží lokálně (`intersystems-community/iris-fhir-template`, `docker-compose up -d`, base `http://localhost:32783/fhir/r4`)
- [ ] `python -m kmz.cli fhir-push SYN-0010 --base …` (POST transaction Bundle); Observation `status=preliminary`, po review `final`/`amended` + `Provenance`
- [ ] ověřit SNOMED kód CDC (789279006 vs 789278003)
- [ ] výstup dotazu do `docs/06_FHIR.md`; ověřit u mentorů InterSystems podmínky bonusu

**Ověření:** `curl http://localhost:32783/fhir/r4/Observation?subject=Patient/SYN-0010`

### T14 · Replay přes API bez úniku budoucnosti (showcase SYN-0010)
- role: C · prio: P1 · milník: M2 · typ: feature · závisí na: T26, T29
- soubory: `backend/kmz/service.py`, `backend/kmz/cli.py`, `web/lib/api.ts`, `web/app/case/[id]/page.tsx`

> Kritérium „ve 130 h vrací II“ vyžaduje opravu `between_lines` (T29), proto závislost na T29. Naměřeno: SYN-0010 vrací ve 120 h i 150 h stupeň 0. Ve 170 h vrací IIIb, ale s jistotou 0,15 a `abstain=True` kvůli pokutě za chybějící zprávu (opravuje T29).

**Cíl:** Slider v EKG volá `GET /cases/{id}?until_hours=…` (nebo čte předpočítané denní snapshoty v demo režimu) a AI skutečně vidí jen dokumenty do dané hodiny. **Pozor z auditu:** `SYN-0008` má záporný předstih `-2,8 h` – hlavním showcase případem pro včasné varování a replay je **`SYN-0010`** (reálný předstih **`+26,7 h`** před zápisem v dekurzu a **`+38,9 h`** před relaparotomií!).

**Hotovo když:**
- [ ] v `service.py:94` při `until_hours != null` neprozrazovat budoucí `first_documented_hours > until_hours` jako živou hodnotu (nebo oddělit pole `retrospective_lead_hours`)
- [ ] `export-web` generuje denní snapshoty pro hlavní showcase případy (`SYN-0010`, `SYN-0008`, `SYN-0014`, `SYN-0004`)
- [ ] `web/app/case/[id]/page.tsx` napojené na `fetchCase(id, untilHours)` s plynulým fallbackem
- [ ] ověřeno na `SYN-0010`: v D+2 naskočí FiS (`II`), v D+5 ráno alert a v D+6 večer relaparotomie (`IIIb`)

**Ověření:** `curl "localhost:8000/cases/SYN-0010?until_hours=130"` vrací stupeň `II` (z D+2 FiS) a varovný alert z D+5 bez znalosti relaparotomie z D+6

### T15 · Shrnutí hospitalizace v 5 větách s citacemi
- role: A · prio: P1 · milník: M2 · typ: feature · závisí na: T05
- soubory: `backend/kmz/llm.py`, `backend/prompts/`, `web/public/demo/`

**Cíl:** Odpověď na „nemám čas číst 30 stran“: 5 vět a ke každé ověřená citace.

**Hotovo když:**
- [ ] funkce + endpoint `GET /cases/{id}/summary` (ve spolupráci s C)
- [ ] předpočet pro showcase případy do demo dat; D ho zobrazí nahoře v detailu
- [ ] věta bez ověřené citace se nikdy nezobrazí

**Ověření:** `curl localhost:8000/cases/SYN-0010/summary`

### T16 · Dashboard polish: stupeň + kdy vznikl do 5 s, projektor
- role: D · prio: P1 · milník: M2 · typ: feature · závisí na: —
- soubory: `web/**`

**Hotovo když:**
- [ ] fronta řazená podle nejistoty (`grade_set` / otevřené uzly), barevně zvýrazněné IV/V a případy `underdocumented`
- [ ] detail: velký stupeň, den vzniku komplikace, conformal množina / alternativa, CCI rozpad, disclaimer
- [ ] vysoký kontrast pro projektor (a11y kontrola), klávesové zkratky pro rychlé review (`c` potvrdit, `n` další případ)
- [ ] screenshoty do komentáře issue

**Ověření:** `cd web && npm run build`

### T17 · Docker Compose pro on-prem (core + LLM + IRIS + Next.js standalone)
- role: C · prio: P1 · milník: M2 · typ: feature · závisí na: T05
- soubory: `deploy/onprem/docker-compose.yml`, `backend/Dockerfile`, `web/Dockerfile`, `web/next.config.mjs`, `docs/12_ON_PREMISE.md`

**Cíl:** `docker compose up` spustí celou on-prem architekturu lokálně. **Pozor z auditu:** nepoužívat statický export `./web/out` za nginx (spadl by na dynamické routě `/case/[id]`), ale nastavit v `web/next.config.mjs` `output: "standalone"` a lehký Node kontejner!

**Hotovo když:**
- [ ] `web/next.config.mjs` s `output: "standalone"` (ověřit, že neovlivní Vercel deploy) a `web/Dockerfile`
- [ ] compose (core + Ollama/vLLM + IRIS FHIR + web) běží a `/health` ukazuje provider `openai_compat`
- [ ] README a `docs/12_ON_PREMISE.md` mají sekci „on-prem za 5 minut“

**Ověření:** `docker compose -f deploy/onprem/docker-compose.yml up -d && curl localhost:8000/health`

### T18 · Prezentace, demo skript (s WAU momenty), záložní video
- role: D · prio: P0 · milník: M3 · typ: docs · závisí na: —
- soubory: `presentation/`, `docs/07_PREZENTACE.md`

**Hotovo když:**
- [ ] slidy podle kritérií: klinický přínos · originalita · důvěryhodnost · použitelnost · funkční demo · on-prem
- [ ] slide s pastmi z dat: ve 288 případech bez komplikace je 288× JIP i ATB a 190× „zemřel“ (rodinná anamnéza)
- [ ] opravený 3min demo skript:
  1. fronta
  2. `SYN-0010`: multi-track EKG, replay s předstihem, přepnutí uzlu stromu `IIIb ↔ IIIa`
  3. **přepínač „zakryj propouštěcí zprávu“** (T32)
  4. náhled změny pravidla „1 rozhodnutí = 21 případů“ (T31, z `config/demo_before.yaml`)
  5. REDCap/FHIR export
  6. offline běh
- [ ] **z `docs/07_PREZENTACE.md` odstranit:**
  - krok 2:05 „DRG Guard“ (příznak `underdocumented` nesvítí u žádného z 500 případů; částky CZ-DRG nejsou ničím podložené)
  - větu 0:00 o „zaručeném pokrytí 90 %“
  - „~8 s“ u lokálního LLM, dokud to T22 nezměří
- [ ] čísla jen naměřená, z `results/`:
  - poctivá trojice: s propouštěcí zprávou / bez ní / jiný obor
  - předstih měřený proti času zásahu (T26)
  - křivka předstih vs. falešné alerty (T33)
- [ ] záložní video natočené po feature freeze

**Ověření:** generálka 2× nanečisto se stopkami

### T19 · Robustnost: 20 textů z jiných oborů
- role: B · prio: P1 · milník: M2 · typ: feature · závisí na: T02
- soubory: `data/robustness/`, `results/robustness.md`

**Cíl:** Ověřit, že obecné detektory zásahů i strom fungují mimo pankreas a mimo šablony FN Brno.

**Hotovo když:**
- [ ] 20 ručně napsaných hospitalizací (cholecystektomie, kolorektum, kýla, hrudní chirurgie, ortopedie…) s určeným stupněm, jiným stylem zápisu a zkratkami
- [ ] pravidla vs. LLM vs. ensemble: tabulka do `results/robustness.md`; případné chyby → nová issues

**Ověření:** `python -m kmz.cli eval --labels ../data/robustness/labels.csv --pred …`

### T20 · Drobné bugy z auditu (CLI + lokální exkluze v between_lines)
- role: C · prio: P2 · milník: M1 · typ: bug · závisí na: —
- soubory: `backend/kmz/cli.py`, `backend/kmz/rules.py`, `backend/tests/`

**Hotovo když:**
- [ ] `cli show` s neexistujícím ID vypíše srozumitelnou chybu a skončí s nenulovým kódem místo `StopIteration` (`cli.py:86`)
- [ ] mrtvá větev v `between_lines` (`rules.py:195-198`) nahrazena **lokální kontrolou exkluze v okně `±120` znaků kolem shody** (**nikoli** `continue` na celý dokument, aby věta o profylaxi nezahodila CVVHDF na jiném řádku dekurzu!) + jednotkový test na kombinovaný dekurz

**Ověření:** `cd backend && pytest -q && python -m kmz.cli show NEEXISTUJE`

### T21 · Ověřit volání Claude API v llm.py (vývojová cesta)
- role: A · prio: P1 · milník: M1 · typ: bug · závisí na: —
- soubory: `backend/kmz/llm.py`

**Cíl:** Volání Anthropic SDK (structured output, caching, model ID) odpovídá aktuální dokumentaci.

**Hotovo když:**
- [ ] smoke test na 2 syntetických případech projde (s `ANTHROPIC_API_KEY` lokálně, nikdy v gitu)
- [ ] neplatné nebo neověřené beta parametry a model ID opravené

**Ověření:** `python -m kmz.cli predict --method ensemble --limit 2`

### T22 · Živá on-prem ukázka: notebook bez internetu za < 12 sekund
- role: D · prio: P1 · milník: M2 · typ: docs · závisí na: T05
- soubory: `docs/07_PREZENTACE.md`

**Cíl:** Při pitchi vypnout Wi-Fi a pustit jeden případ přes lokální model (Ollama + Smart Clinical Digest z T05) až do dashboardu.

**Hotovo když:**
- [ ] postup krok za krokem v `docs/07_PREZENTACE.md` (model předem stažený a zahřátý v RAM `keep_alive=-1`)
- [ ] generálka s vypnutou Wi-Fi: čas běhu jednoho případu změřený a zapsaný (cíl ~6–12 s). **Dokud není změřeno, v demo skriptu žádné číslo nebude.**

**Ověření:** generálka s vypnutou Wi-Fi

### T23 · Znalostní báze léků (ATC) a výkonů → třída CDC
- role: B · prio: P2 · milník: M2 · typ: feature · závisí na: T02
- soubory: `config/cdc_rules.yaml`, `backend/kmz/parser.py`

> ⛔ Škrtnuto do feature freeze (review so 28. 11.). Vrátit se k tomu až po M2, pokud zbyde čas.

**Cíl:** Propouštěcí medikace (`RCP.Lek`, ATC) a výkony jako podpůrný důkaz vč. rozlišení preventivního a terapeutického somatostatinu.

**Hotovo když:**
- [ ] mapa ATC prefixů: J01, A07AA09, C01BD01 a terapeutický H01CB → II; A04, A03F, N02, C03, A12 → I (povolené)
- [ ] parser čte ATC a název léku z metadat `RCP.Lek`; pravidla to použijí jako podpůrný důkaz
- [ ] testy (profylaxe LMWH/ATB ≠ terapie komplikace)

**Ověření:** `cd backend && pytest -q`

### T24 · Přehled oddělení: kvalita péče a dohled nad AI
- role: D · prio: P2 · milník: M2 · typ: feature · závisí na: T09
- soubory: `web/app/stats/page.tsx`

> ⛔ Škrtnuto do feature freeze (review so 28. 11.). Vrátit se k tomu až po M2, pokud zbyde čas.

**Cíl:** Rozložení stupňů podle typu operace, podíl ≥ IIIb, průměrné CCI, **shoda AI s lékařem** a **nejčastěji přepínané uzly stromu** (monitoring AI v provozu).

**Hotovo když:**
- [ ] stránka `/stats` s přehlednými grafy (data z `/stats` + audit, fallback demo)
- [ ] `npm run build` OK

**Ověření:** `/stats` v prohlížeči

### T25 · Finální technický popis on-prem (povinný výstup)
- role: C · prio: P0 · milník: M3 · typ: docs · závisí na: T06, T17
- soubory: `docs/12_ON_PREMISE.md`

**Cíl:** Dokument, který zadavatelka vyžaduje k odevzdání: architektura ve FNB, komponenty a HW, výběr lokálního modelu s reálnými čísly (T06), FHIR/IRIS + REDCap integrace, bezpečnost, audit, MDR/AI Act a 4týdenní pilotní plán.

**Hotovo když:**
- [ ] doplněná reálná čísla z T06 a ověřený `docker-compose` z T17
- [ ] poctivá sekce „co jsme experimentálně ověřili“ vs. „co vyžaduje kalibraci na reálných datech při pilotu“
- [ ] přečte a schválí D (srozumitelnost) a B (klinická správnost)

**Ověření:** review v komentáři issue od dvou rolí

### T26 · Opravit výpočet předstihu alertů (jen opravy)
- role: B · prio: P0 · milník: M1 · typ: bug · závisí na: T12
- soubory: `backend/kmz/signals.py`, `config/signals.yaml`, `backend/kmz/service.py`, `backend/tests/`

**Cíl:** Opravit chyby v `signals.py` (`docs/16_AUDIT_A_REVIEW.md`, kap. 2.3). Nové funkce (pruhy, iatrogenní stopa) jsou odděleně v T30.

Naměřeno:
- alert přijde před prvním doloženým zásahem ≥ IIIa jen ve **14 ze 79 případů (18 %)** při prahu 4,0
- SYN-0010 je jedna z mála výjimek
- medián ve `/stats` je nepoužitelný, protože chyba ze SYN-0002 postihuje **všech 15 případů IVa** (medián „+388 h“)

**Hotovo když:**
- [ ] **předstih měřit proti času zásahu** (první doložený zásah ≥ IIIa / zahájení orgánové podpory / reoperace z `OPE.Protokol`), ne proti prvnímu výskytu slova v textu
- [ ] opravit `documented_terms_for()` (`signals.py:171`): přidat `organ_failure` (`cvvhdf`, `upv`, `noradrenalin`), akutní `OPE.Protokol`, překlad na ORIM a terapeutické `drugs` (SYN-0002 ani žádný IVa nesmí mít falešný předstih stovek hodin)
- [ ] utlumit „zombie alerty“ na JIP/ORIM po proběhlé reoperaci nebo zahájené orgánové podpoře, pokud nejde o novou komplikaci
- [ ] `/stats` vrací opravený medián a podíl „alert před zásahem“
- [ ] testy: SYN-0010 (`lead_hours > 20`), SYN-0002 a všech 15 IVa bez falešného předstihu

**Ověření:** `cd backend && pytest -q -k signal`

### T27 · WAU UI: Multi-track klinická osa pod EKG + karta „Iatrogenní stopa“
- role: D · prio: P1 · milník: M2 · typ: feature · závisí na: T30
- soubory: `web/components/EkgTimeline.tsx`, `web/components/CausalChain.tsx`, `web/app/case/[id]/page.tsx`

**Cíl:** Proměnit detail případu ve vizuální „30 stran za 3 sekundy“: pod EKG linkou vykreslit synchronizované klinické pruhy a u komplikace zobrazit klikací příběh příčiny a následku.

**Hotovo když:**
- [ ] pod EKG křivkou v `EkgTimeline.tsx` jsou přehledné pruhy: **Pobyt** (`JIP` / `Oddělení` / `ORIM`), **CRP sparkline + body horečky**, **Drény** (zčervenání při kalné sekreci / vysoké amyláze), plně respektující slider replaye `nowHours`
- [ ] komponenta `CausalChain.tsx` zobrazuje 3–4 kroky **Iatrogenní stopy** (např. *katetr → horečka → kultivace → ATB* nebo *měkký pankreas → horečka → kalná sekrece s amylázou → relaparotomie*), klik na každý krok zvýrazní větu v `DocViewer`
- [ ] funguje na živém API i statických demo datech (`npm run build` OK)

**Ověření:** `cd web && npm run build` → vizuální kontrola `/case/SYN-0010`

### T28 · 1-Click export do REDCap
- role: C · prio: P1 · milník: M2 · typ: feature · závisí na: —
- soubory: `backend/kmz/api.py`, `backend/kmz/service.py`, `web/app/page.tsx`

**Cíl:** Export potvrzených případů do **REDCap** registru FN Brno. Náhled „1 rozhodnutí = 21 případů“ se přesunul do T31 (P0, nezávislé na T09).

**Hotovo když:**
- [ ] endpoint `GET /export/redcap.csv` (tlačítko ve frontě „Export do REDCap“): CSV kompatibilní s registrem FN Brno (`pseudonym;operation;dindo_clavien;grade;cci;dindo_clavien_raw;verified_by;verified_at;evidence_doc`)
- [ ] test přes `TestClient`

**Ověření:** `cd backend && pytest -q && curl localhost:8000/export/redcap.csv`

### T29 · Opravit between_lines pro stupně I–II + pokuty v replayi (jen opravy)
- role: B · prio: P0 · milník: M1 · typ: bug · závisí na: —
- soubory: `backend/kmz/rules.py`, `backend/tests/`, `results/`

**Cíl:**
1. **Slepá skvrna v `between_lines()`** (`rules.py:200`) ignoruje stupně I a II v dekurzech. Naměřeno bez propouštěcí zprávy: **365/500 = 0,73**, stupeň I 0/75, II 0/55, V 0/2, IIIa 27/30.
2. **Replay se zdrží stupně.** Bez závěrečné zprávy se každá nalezená komplikace označí jako `underdocumented` (kritický příznak, −0,35) a přičte se pokuta za chybějící zprávu (`rules.py:291-322`). Vrchol dema tak ukáže „model stupeň nepřiděluje“.

„DRG & Epikríza Guard“ je **škrtnutý**: příznak `underdocumented` v plném režimu nesvítí u žádného z 500 případů a částky CZ-DRG nejsou podložené.

**Hotovo když:**
- [ ] při `rep is None` (závěrečná zpráva zatím neexistuje) nedávat příznak `underdocumented` ani pokutu (dva řádky)
- [ ] `between_lines()` detekuje i zásahy stupně II (nová ATB mimo profylaxi, amiodaron, pooperační transfuze, terapeutický somatostatin, PN) a jednoznačné zásahy stupně I (rozpuštění rány, re-NGS, substituce K, prokinetika/antiemetika při potížích) s **lokální** exkluzí profylaxe a běžné analgezie
- [ ] `results/no_discharge_eval.md`: přesnost bez propouštěcí zprávy před a po opravě. Je to **hlavní poctivé číslo prezentace.**
- [ ] SYN-0010: `until_hours=120` vrací `II` (FiS z D+2) a `until_hours=170` vrací `IIIb` bez `abstain`

**Ověření:** `cd backend && pytest -q`

### T30 · Data pro pruhy pod EKG + Iatrogenní stopa (backend)
- role: B · prio: P1 · milník: M2 · typ: feature · závisí na: T26
- soubory: `backend/kmz/signals.py`, `backend/kmz/schemas.py`, `web/lib/types.ts`, `backend/tests/`

**Cíl:** Deterministická data (bez LLM) pro WAU 1 (kauzální řetězec ze Slide 8) a WAU 2 (klinické pruhy pod EKG). Oddělené od oprav v T26.

**Hotovo když:**
- [ ] `timeline_tracks` (volitelné pole): denní `ward` (`JIP` | `standard` | `ORIM`), `crp`, `temp_status` (+ °C), `drain` (`serous` | `pathologic` + ml/amyláza) z `INP.Epikriza` a `OPE.Protokol`
- [ ] `causal_chains`: `[riziko / katetr]` ➔ `[časný signál]` ➔ `[průkaz]` ➔ `[zásah → stupeň]` s citacemi
- [ ] `export-web` přegenerovaný; test na SYN-0010

**Ověření:** `cd backend && pytest -q -k tracks`

### T31 · Náhled změny pravidla („1 rozhodnutí = 21 případů“)
- role: C · prio: P0 · milník: M2 · typ: feature · závisí na: —
- soubory: `backend/kmz/api.py`, `backend/kmz/service.py`, `backend/tests/`, `config/demo_before.yaml`

**Cíl:** „Klinik přijde se změnou, máte 30 minut“ je jistá událost. Endpoint pro upravený YAML vrátí **seznam případů, u kterých se změní stupeň** (před → po, s citací), ještě před uložením. Pokrývá i demo „1 rozhodnutí = 21 případů“ (přechod z `config/demo_before.yaml`, viz T02). Nezávisí na T09.

**Hotovo když:**
- [ ] `POST /config/rules/preview` (tělo = YAML) → `[{case_id, before, after, evidence}]`, bez zápisu
- [ ] **výkon:** přepočítávat jen případy, ve kterých se změněný vzor vyskytuje (plná klasifikace 500 případů trvá 10,2 s na notebooku a na RPi déle). `PUT /config` dnes navíc přepočítává i signály.
- [ ] test: přechod `demo_before.yaml` → aktuální pravidla vrátí 21 případů BL `0 → I`

**Ověření:** `cd backend && pytest -q -k preview`

### T32 · Přepínač „zakryj propouštěcí zprávu“ (WAU)
- role: C · prio: P1 · milník: M2 · typ: feature · závisí na: T29
- soubory: `backend/kmz/service.py`, `backend/kmz/api.py`, `web/app/case/[id]/page.tsx` (koordinace s D)

**Cíl:** Doslovné předvedení názvu výzvy: systém určí stupeň **jen z dekurzů**. Cesta v kódu už existuje, stačí parametr.

**Hotovo když:**
- [ ] `GET /cases/{id}?hide_discharge=1` a přepínač v detailu (handoff na D)
- [ ] demo data pro showcase případy v obou režimech
- [ ] číslo „bez zprávy“ z `results/no_discharge_eval.md` zobrazené u přepínače

**Ověření:** `curl "localhost:8000/cases/SYN-0010?hide_discharge=1"`

### T33 · Křivka předstih vs. falešné alerty s posuvníkem prahu (WAU)
- role: B · prio: P1 · milník: M2 · typ: feature · závisí na: T26
- soubory: `backend/kmz/signals.py`, `backend/kmz/api.py`, `results/alerts_sweep.md` (UI s D)

**Cíl:** Zadání chce „měříme předstih, ne F1“. Klinik si práh zvolí sám, což zároveň splňuje požadavek, aby alerty šly ztlumit. Naměřeno před opravou T26 (skupina „stupeň 0“ zatím obsahuje i 21 případů BL):

| Práh | Falešné alerty u st. 0 | Alert před zásahem ≥ IIIa |
|---|---|---|
| 4,0 (dnes) | 3,6 % | 18 % |
| 3,0 | 9,1 % | 25 % |
| 2,5 | 16,8 % | 43 % |

**Hotovo když:**
- [ ] `GET /alerts/sweep` vrací křivku pro rozsah prahů (po opravě T26 a T02)
- [ ] `results/alerts_sweep.md` s tabulkou a grafem; posuvník prahu v UI (handoff na D)

**Ověření:** `curl localhost:8000/alerts/sweep`

### T34 · Měřicí skripty z review jako regresní testy
- role: A · prio: P1 · milník: M2 · typ: chore · závisí na: T01
- soubory: `backend/tests/`, `scripts/`

**Cíl:** Měření z review přesunout do repa, aby šla opakovat a hlídala regresi. Původní skripty `audit_check.py` a `lead_sweep.py` leží v dočasné složce jiné session (`…\0d81979c-c7e7-4bbf-96e5-8b074534c84d\scratchpad\`). Berou jako argument cestu k repu.

**Hotovo když:**
- [ ] `scripts/audit_check.py`: plná dokumentace / prázdný katalog / bez zprávy / replay SYN-0010 / počet `underdocumented` / velikost fronty / rozložení jistot
- [ ] `scripts/lead_sweep.py` (podklad pro T33)
- [ ] klíčové asserty jako test v `backend/tests/` (fronta neprázdná, bez zprávy ≥ dohodnutý práh)

**Ověření:** `python scripts/audit_check.py .`
