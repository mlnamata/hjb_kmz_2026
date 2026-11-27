# Plán implementace, audit a best practices

> Navazuje na `CLAUDE.md` (pravidla), `docs/02_STRATEGIE.md` (proč), `docs/12_ON_PREMISE.md` (kam) a `docs/16_AUDIT_A_REVIEW.md` (hloubkový audit dat, kódu a WAU prvků).
> **Task board = `TASKS.md` + GitHub Issues (KMZ-0xx), postup v `AGENTS.md`.** ID `T01…T34` v tomto dokumentu odkazují na podklad `docs/17_UKOLY_PODKLAD.md` (mapování T → KMZ/#issue je tam nahoře).
> Stav k pátku 27. 11. večer po hloubkovém auditu kódu a 500 XML hospitalizací, **aktualizováno po review v sobotu 28. 11.**
> (měření a opravy v `docs/16_AUDIT_A_REVIEW.md` kap. 4, pořadí práce v `docs/17_UKOLY_PODKLAD.md` sekce B0).

---

## 1. Stav a zjištění z hloubkového auditu

**Funguje:**

| Oblast | Stav | Důkaz |
|---|---|---|
| Parser XML → `Case` | ✅ deduplikace, relativní čas, demografie, REDCap metadata | `backend/kmz/parser.py` |
| Pravidla CDC (YAML katalog + obecné detektory, reasoning trace, `abstain`) | ✅ **accuracy 0,958 · macro-F1 0,975** na 500 labelech | `kmz eval`, 22/22 testů |
| Ladder „proč ne vyšší/nižší“ | ✅ | `rules.py:354` |
| Signály (včasné varování) | 🟡 v1 funguje, ale má logické bugy v `lead_hours` a pooperačních alertech (viz níže) | `signals.py`, `STATUS.md` |
| LLM vrstva | 🟡 Anthropic + Ollama, citace se ověřují, **nikdy nespuštěno**; `reasoning` je ve schématu poslední | `llm.py` |
| Ensemble | 🟡 implementováno, netestováno; `predictions_ensemble.jsonl` chybí | `ensemble.py`, `service.py:21` |
| FHIR | 🟡 sestaví R4 Bundle, **nikam ho neposílá** | `fhir.py` |
| API (FastAPI) | ✅ fronta, detail (`until_hours`), review + audit, FHIR, upload, config, feedback | `api.py` |
| Web (Next.js 15) | ✅ fronta, detail, základní EKG linka + klientský replay, ladder, review, fallback demo JSON | `web/` |

**Chyby, logické rozpory a rizika z auditu (detail v `docs/16_AUDIT_A_REVIEW.md`):**

| # | Problém | Kde | Úkol |
|---|---|---|---|
| 1 | **Všech 21 chyb `I → 0` dělá jediná položka: `biochemical_leak`** (`grade: "0"` v YAML vs. `I` při prodloužené drenáži ve FNB). Ostatní mírné komplikace (serom, ileus, PONV+NGS, ionty, subfebrilie = 54 případů) pravidla už chytají! Navíc `llm.py:107` má v promptu natvrdo `BL = 0` → rozhádal by ensemble. | `cdc_rules.yaml:289`, `llm.py:107` | T02, T05 |
| 2 | **`between_lines()` ignoruje stupně I a II** (`rank >= IIIa`), takže **replay po dnech** (`until_hours`) i test bez propouštěcí zprávy mažou všechny komplikace I a II. Bez zprávy je to **0,73** (I 0/75, II 0/55). Navíc bez závěrečné zprávy dostane každá komplikace příznak `underdocumented` a pokutu, takže SYN-0010 ve 170 h vrací IIIb s jistotou 0,15 a `abstain`. | `rules.py:200,291-322` | T29 (P0) |
| 3 | **4 bugy ve včasném varování (`signals.py`):** (a) hlavní demo případ `SYN-0008` má **záporný předstih `-2,8 h`** (použít `SYN-0010` s `+26,7 h`); (b) `documented_terms_for` vynechává `organ_failure` a `drugs` → u `SYN-0002` hlásí falešný předstih **`+342,8 h`** pro opožděný alert; (c) „zombie alerty“ na JIP/ORIM po již proběhlé reoperaci; (d) v replayi uniká budoucí `first_documented_hours`. | `signals.py:111,171`, `service.py:94` | T26, T14 |
| 4 | **Plochý návrh stromu CDC shodí stupeň špatně při přepnutí anestezie:** přepnutí `intervention_ga: yes → no` nesmí shodit pacienta ze `IIIb` na `II`/`0`, ale na `IIIa` → uzly musí být **hierarchické** (`intervention` → `general_anesthesia`, `organ_failure` → `multi_organ`). Navíc vzor `"intubac"` v `organ_failure.respiratory` falešně přidává plicní selhání u operací v CA. | `rules.py`, `cdc_rules.yaml:103` | T08 |
| 5 | **Duplicita UI na detailu případu:** přidat `DecisionTree` vedle stávajících `Ladder` a `ReviewPanel` by zdvojilo 7 stupňů CDC. Nutno **sloučit `Ladder` + `DecisionTree`** do jednoho interaktivního stromu a přepočítávat i **CCI**. | `web/app/case/[id]/page.tsx` | T10 |
| 6 | **Conformal triáž je škrtnutá:** jen 3 hodnoty jistoty a přesnost ~100 % → samé jednoprvkové množiny a prázdná fronta; garance se nepřenáší na reálná data. Množina stupňů se počítá deterministicky z otevřených uzlů. | `rules.py` | T11 |
| 6b | **Ensemble nechává rozhodovat LLM** (`ensemble.py:37` bere stupeň od toho, kdo si víc věří). LLM má vracet jen fakta a stupeň počítá strom. | `ensemble.py:37`, `llm.py` | T07 |
| 6c | **Strom musí být na komplikaci**, ne na pacientovi (CCI, dva zákroky); přepnutí uzlu musí zapsat stejnou revizi jako `ReviewPanel` (`service.py:77`). | `rules.py`, `service.py:77` | T08, T09 |
| 7 | Chybí OpenAI-kompatibilní provider (vLLM / llama.cpp / Ollama `/v1`) + komprese promptu pro rychlý lokální běh. | `llm.py:26,128` | T05 |
| 8 | Offsety evidence u `OPE.Protokol` v `risk_factors` míří mimo `d.text`; mrtvá větev exkluzí v `between_lines` nesmí vyřadit celý dekurz (jen lokální okno!). | `signals.py:147`, `rules.py:195` | T12, T20 |
| 9 | Veřejné demo: CORS `*`, **zápis configu zapnutý defaultně**, bez autentizace; RPi `update.sh` (`git reset --hard`) přepíše necommitnuté změny z `PUT /config/rules`. | `api.py:28,140`, `deploy/rpi/update.sh` | T04 |
| 10 | On-prem Docker (`web/out` za nginx) spadne, protože Next.js nemá `output: 'export'` ani statické parametry pro `/case/[id]` → použít `output: 'standalone'`. `sync.sh` blokuje PR větve (`exit 1` mimo `main`). | `web/next.config.mjs`, `scripts/sync.sh` | T17 |
| 11 | `StopIteration` v `cli show` a v `llm.py`; chybí CI a testy pro signals, fhir, api, store, llm, ensemble; `data/labels.csv` chybí v repu; 0,958 bez dev/holdout splitu. | `cli.py:86`, `llm.py:160`, `data/` | T01, T03, T20 |

---

## 2. Cíl, diferenciace a „WAU momenty“

Zadavatelka hodnotí: **transparentní klasifikaci, vizualizaci hospitalizace, rozhodovací proces, HITL, originalitu („Be original“), funkční demo a on-prem popis s lokálním LLM**. Konečná otázka poroty zní: *„Chtěl bych to zítra na oddělení?“*

| Co přidáváme (jádro + WAU prvky) | Proč to vyhraje | Úkoly |
|---|---|---|
| **Hierarchický rozhodovací strom CDC + kontrafakty** (`zemřel?` → `selhání orgánu? [≥2?]` → `zákrok? [v CA?]` → `léky navíc?` → `odchylka?`) | Lékař **opraví fakt (uzel), ne číslo**, stupeň i **CCI** se okamžitě přepočítají a důvod opravy je strukturovaný. Sjednocuje `Ladder` + `DecisionTree`. | T08, T09, T10 |
| **WAU: Multi-track klinická osa pod EKG** (pruhy `Pobyt JIP/odd./ORIM`, sparkline `CRP` + body `TT ≥ 38 °C`, `drény` z regexů nad epikrízami) | Chirurg přečte **30 stran hospitalizace za 3 sekundy** na jedné obrazovce – funguje deterministicky bez GPU. | T26, T27 |
| **WAU: „Iatrogenní stopa“ – kauzální řetězec** (`riziko/katetr` → `horečka/drén` → `kultivace/CT` → `zásah → stupeň`) | Přímá realizace skrytého tipu zadavatelky z poznámek ke **Slide 8** (*„propojit zásah a následek: katetr, horečka, kultivace“*). | T26, T27 |
| **WAU: Náhled změny pravidla („1 rozhodnutí = 21 případů“)** | Upravený YAML ukáže před uložením, kterým případům se změní stupeň. 30min změna od klinika je jistá událost. Demo přechodu z `config/demo_before.yaml`. Přepočítávat jen dotčené případy (plná klasifikace trvá 10,2 s). | T31, T02 |
| **WAU: Přepínač „zakryj propouštěcí zprávu“** | Stupeň jen z dekurzů, doslova „mezi řádky“. Hlavní poctivé číslo prezentace (dnes 0,73, po T29 víc). | T29, T32 |
| **WAU: Dva čtenáři, jeden rozhodčí** | Pravidla a lokální LLM se porovnávají na úrovni faktu, každý se svou citací. Neshoda pošle případ do fronty. | T07 |
| **WAU: Křivka předstih vs. falešné alerty** s posuvníkem prahu | „Měříme předstih, ne F1“. Klinik si zvolí práh, alerty tak jdou ztlumit. | T26, T33 |
| **1-Click REDCap export** vedle FHIR Bundle | Registr FN Brno doslova v pondělí ráno. IRIS až po potvrzení bonusu. | T28 (T13 P2) |
| **Množina stupňů z otevřených uzlů** (místo conformal) | Poctivá nejistota (`{IIIa, IIIb}` při neznámé anestezii), IV/V vždy k revizi. Bez „garancí“, které by se nepřenesly. | T11 |
| ~~DRG & Epikríza Guard~~ | **Škrtnuto:** příznak `underdocumented` nesvítí u žádného z 500 případů, částky CZ-DRG nejsou podložené. | – |
| **OpenAI-kompatibilní lokální LLM + „Smart Clinical Digest“ + bake-off** | Ořez šumu/anamnéz zkrátí prompt z ~5 000 na ~1 000 tokenů → **offline běh na notebooku za 6–12 s** bez falešných úmrtí z rodinné anamnézy. | T05, T06, T07, T22 |
| **Opravený Replay přes API bez úniku budoucnosti** (showcase `SYN-0010` s předstihem `+26,7 h`) | Skutečné včasné varování dřív, než lékař komplikaci zapíše nebo reoperuje. | T14, T26 |
| **CI + regresní gate na dev/holdout** | `main` je vždy demo-schopný i při paralelní práci 4 agentů. | T01, T03 |

**Vědomě NEděláme:** fine-tuning na 500 šablonách, GraphRAG, volné agentní smyčky, JEPA (`komplikace-CDC.md`, kap. 3B).

---

## 3. Milníky

| Milník | Termín | Obsah | Kritérium |
|---|---|---|---|
| **M1 – jádro** | **so 12:00** | `data/labels.csv`, T01–T05, T08, T12, T20, T21, **T26, T29** (opravy) | CI zelené, BL opravené, `between_lines` I/II + replay bez pokut, předstih měřený proti zásahu, strom po komplikacích v API |
| **M2 – feature freeze** | **so 20:00** | **P0:** T09, T10, T31 · **P1:** T06 (1–2 modely), T07, T11, T14–T17, T19, T22, T27, T28, T30, T32–T34 | demo scénář jde projít end-to-end: replay SYN-0010, přepnutí uzlu, zakrytí zprávy, náhled změny pravidla |

**Škrtnuto do freeze:** T13 (IRIS, P2 do potvrzení bonusu), T23 (ATC), T24 (přehled oddělení), conformal, DRG Guard.
| **M3 – odevzdání** | **ne 09:30** | T18, T25 | slidy, nacvičený demo skript, záložní video, `docs/12_ON_PREMISE.md` finální s reálnými čísly |

Po M2 už jen bugfixy, texty a čísla.

---

## 4. Best practices (závazné pro všechny agenty)

### 4.1 Jednotná architektura a práce s úkoly (`docs/17_UKOLY_PODKLAD.md`)
- **Závazná struktura kódu je `backend/kmz/` (FastAPI) + `web/` (Next.js).** Soubor `komplikace-CDC.md` v rootu je pouze ideový návrh (ignoruj v něm zmínky o `cdc/` a Streamlitu).
- **Práce s úkoly podle `AGENTS.md` kap. 3** (R.U.Ch., `gh issue edit <N> --add-assignee @me --add-label status:doing`, commit `[X] KMZ-0xx: … (closes #N)` přes `sync.sh`).
- **Vertikální řezy:** raději malá věc hotová end-to-end (backend → API → web → `export-web`) než velká věc napůl.

### 4.2 Kontrakt a integrace
- **Contract-first:** `backend/kmz/schemas.py` ↔ `web/lib/types.ts`. Změnu kontraktu ohlas v issue **před** pushem a obě strany uprav v jednom commitu. Nová pole jsou **volitelná**, aby starý web ani uložené JSONy nespadly.
- **Fallback vždy funguje:** po každé změně kontraktu nebo pravidel spusť `python -m kmz.cli export-web`, aby `web/public/demo/*.json` odpovídala novému tvaru.
- **Feature flagy přes env** (`KMZ_LLM_PROVIDER`, `KMZ_ALLOW_CONFIG_WRITE`, …), ne přes větve.

### 4.3 Main je vždy demo-schopný
- Před pushem: `cd backend && pytest -q`. Pokud jsi měnil web: `cd web && npm run build`.
- **CI (T03)** spouští testy, `rules-check`, **regresní gate** (`kmz eval` nesmí klesnout pod práh) a build webu. Červené CI = oprava má absolutní přednost.
- Riziková změna (refaktor, parser) může jít přes PR větev `Txx-nazev` s `git push -u origin Txx-nazev` (pozor: `scripts/sync.sh` je určen jen pro `main`!). Drobnosti a rozšíření volitelných polí jdou přes `sync.sh` rovnou na `main`.
- Na RPi běží `git reset --hard origin/main` každé 2 min (`deploy/rpi/update.sh`) – jakoukoli živou změnu pravidel přes API (`PUT /config/rules`), která má přežít, **ihned commitni i do `config/*.yaml` v gitu**.

### 4.4 Pravidla, rozhodovací strom a klinická logika
- **Konfigurace místo kódu:** nové vzory a stupně patří do `config/*.yaml` a `python -m kmz.cli rules-check` musí projít.
- **Hierarchické uzly stromu:** přepnutí `general_anesthesia: yes → no` u existujícího zákroku musí dát `IIIa` (nikoli `II`/`0`); přepnutí `multi_organ: yes → no` u existující orgánové podpory musí dát `IVa`. Přepočet vždy aktualizuje i **CCI**.
- **Lokální exkluze, ne celodokumentové:** v `INP.Epikriza` vyhodnocuj exkluze (profylaxe, plánovaná monitorace) v okně kolem shody (`±120` znaků / věta), nikdy nevyřazuj celý dekurz jedním `continue`.
- **Proti overfitu:**
  - Labely rozdělit na **dev / holdout** (deterministicky podle hashe pseudonymu, 50/50), ale **nepovažovat to za nezávislý holdout**, protože obě půlky mají stejné šablony.
  - Hlavní poctivá **trojice čísel**: s propouštěcí zprávou · **bez ní** (T29/T32) · jiný obor (T19).
  - Detektory zásahů psát **obecně** (lékové skupiny / typy výkonů, ne šablonové věty).
  - Ověřit robustnost na 20 ručních textech z jiných chirurgických oborů (T19) a na testu bez propouštěcí zprávy (T29).

### 4.5 LLM
- **LLM čte, pravidla rozhodují, doslova.** LLM vrací jen fakta (zásah, anestezie, orgány, citace). Ze schématu se vyhodí `grade`, `overall_grade` a `confidence` a stupeň počítá stejný strom jako u pravidel (T07). Prompt v `llm.py` musí být klinicky konzistentní s `cdc_rules.yaml` (BL = I).
- **Volné pole `reasoning` jako PRVNÍ klíč** v JSON schématu (`properties` i `required`) – striktní formát bez úvahy na začátku zhoršuje přesnost malých modelů.
- **Smart Clinical Digest:** do LLM neposílat `PAC.Anamneza` (zdroj falešných úmrtí z RA) ani duplicitní anamnézu/tabulky na konci závěrečné zprávy; citace vždy ověřit přes `textutil.verify_quote` proti originálnímu `d.text`. Neověřená citace se nikdy nezobrazí jako platný důkaz.
- **Cache** podle `hash(provider, model, prompt_version, case_hash)` a **nikdy neblokovat UI na LLM** (web čte předpočet, při výpadku fallback na pravidla).

### 4.6 Bezpečnost, Docker a data
- Žádná tajemství v gitu (hlídá `sync.sh`). Klíče patří do `.env` nebo `/etc/kmz.env`.
- **Veřejné demo:** CORS jen na doménu webu + localhost, `KMZ_ALLOW_CONFIG_WRITE=0` (nebo `X-KMZ-Token`).
- **Next.js v on-prem Dockeru (T17):** použít `output: "standalone"` místo statického `web/out`, aby fungovaly dynamické routy `/case/[id]` i nově nahrané XML případy.
- Jen syntetická data. V UI i ve slidech je vždy viditelná věta: *„Podpůrný nástroj, ne diagnostika.“*

---

## 5. Definition of Done (každý úkol)
1. Splněná kritéria „Hotovo když“ z issue v `docs/17_UKOLY_PODKLAD.md`.
2. `pytest -q` prochází. Pokud se měnil web, prochází i `npm run build`. CI je zelené.
3. Pokud se měnil kontrakt nebo pravidla: upraveny obě strany kontraktu + spuštěn `python -m kmz.cli export-web`.
4. Dokumentace aktualizovaná (relevantní `docs/*.md`, případně čísla do `docs/STATUS.md`).
5. Issue má poslední komentář „hotovo + jak ověřit“ a je zavřené commitem `Closes #N`.

---

## 6. Rizika
| Riziko | Mitigace |
|---|---|
| Dva agenti na stejném úkolu nebo souboru | claim protokol + vlastnictví souborů (`docs/03_TYM_4_CLAUDE.md`) |
| Agent skončí uprostřed (limit, výpadek) | R.U.Ch. `end … --left` a `takeover` (AGENTS.md) |
| Kontrakt rozbije web | volitelná pole, změna v jednom commitu, `export-web`, CI build |
| Porota odhalí záporný/umělý předstih alertů | T26: předstih měřený proti času zásahu (dnes jen 14/79 = 18 % alertů přijde před zásahem ≥ IIIa); demo na SYN-0010 místo SYN-0008; poctivě ukázat křivku předstih vs. falešné alerty (T33) |
| Overfit pravidel na 30 šablon | poctivá trojice čísel (s zprávou / bez ní / jiný obor); samotné „100 %“ na pódiu neříkat |
| Lokální LLM na notebooku je pomalý | Smart Clinical Digest + předpočet a cache; live offline jen 1 případ. **Čas uvádět až po změření (T22).** |
| Riskantní tvrzení v pitchi | žádné „zaručené pokrytí“, žádné částky CZ-DRG, žádné „pod 0,5 s“ (naměřeno 10,2 s) |
| Demo „1 klik = 21 případů“ zmizí po opravě BL | `config/demo_before.yaml` se starým pravidlem + náhled změny (T31) |
| Tunel při pitchi spadne | statická demo data (`web/public/demo/`) + záložní video + lokální běh |
