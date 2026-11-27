# ZADÁNÍ ŘEŠENÍ – „Komplikace mezi řádky“ (Hack jak Brno 2026, výzva č. 4, FN Brno)

> **Master dokument.** Co stavíme, proč to vyhraje a jak splníme každý bod zadání. Dílčí zadání pro jednotlivé
> části práce jsou v [`zadani/`](zadani/README.md), úkoly v [`TASKS.md`](TASKS.md), pravidla práce v [`AGENTS.md`](AGENTS.md).
> Při rozporu platí pořadí: **odpovědi zadavatelky** ([docs/11](docs/11_OTAZKY_MENTOR.md)) > tento dokument > ostatní docs.

---

## 0. TL;DR (30 sekund)

**Pracovní název produktu: PULZ** – *„pooperační průběh na jeden pohled“* (EKG metafora z vizuálu výzvy).

PULZ přečte celou hospitalizační dokumentaci za lékaře, navrhne **stupeň komplikace podle Clavien–Dindo** s **citací
důkazu v textu**, **sám řekne, kde si není jistý**, a lékař jedním klikem potvrdí nebo opraví (s důvodem → audit →
zpětná vazba). Během hospitalizace **varuje dřív, než komplikaci někdo zapíše**. Běží **on-premise** (pravidla offline,
lokální LLM), výsledek exportuje jako **HL7 FHIR R4** a je **kompatibilní s MDTcore** (Rakathon 2026), takže
pooperační průběh může jít rovnou do podkladu pro re-MDT onkologické komise.

**Proč vyhrajeme:** porota („chtěl bych to zítra na oddělení?“) uvidí (1) důkaz u každého stupně, (2) nejistotu
přiznanou a seřazenou do fronty, (3) human-in-the-loop, který se viditelně učí, (4) originální vizualizaci
hospitalizace jako EKG s přehráváním den po dni, (5) živé demo z Raspberry Pi na stole, (6) realistickou cestu
k nasazení ve FNB.

---

## 1. Příběh, kterým otevřeme (problém)
Paní, 66 let, pylorus šetřící pankreatoduodenektomie. 25 dokumentů, ~30 stran. Den 4: horečka, kalná sekrece
z drénu, hypotenze. Relaparotomie, ORIM, MODS. Den 20: exitus. V propouštěcí zprávě je to shrnuté v jedné větě.
**Kde je v dokumentaci komplikace? „Ve všech. A v žádném přímo.“** Ruční určení stupně CDC = čtení desítek stran
× stovky pacientů ročně do registru kvality. A ještě během hospitalizace signály zhoršení (CRP, drén, nová ATB)
často leží v dekurzech hodiny až dny, než je někdo pojmenuje.

## 2. Co odevzdáváme (deliverables) – checklist
| # | Deliverable | Kde | Vlastník | Stav |
|---|---|---|---|---|
| D1 | **Dashboard pro lékaře** (veřejná URL) | `web/` → Vercel | D | 🟨 kostra hotová |
| D2 | **Kompletní aplikace** (backend, pravidla, LLM, FHIR, testy) | `backend/`, `config/` → RPi | A, B, C | 🟨 jádro hotové |
| D3 | **Technický popis on-premise nasazení s lokálním LLM** | [`docs/12_ON_PREMISE.md`](docs/12_ON_PREMISE.md) + slide | C (+A model) | 🟨 v1 |
| D4 | **Prezentace** (pitch) + demo skript + Q&A | `presentation/`, [`docs/07`](docs/07_PREZENTACE.md) | D (+všichni čísla) | ⬜ |
| D5 | **Záložní video demo** (2–3 min) | `presentation/` (nebo odkaz) | D + člověk | ⬜ |
| D6 | **README + technická dokumentace** (architektura, API, FHIR, interop) | `README.md`, `docs/` | všichni | 🟨 |
| D7 | **Výsledky na expertních labelech** (accuracy, macro-F1, matice) – důkaz důvěryhodnosti, ne cíl | `results/` | A | 🟨 9/9 na ukázce |
| D8 | **FHIR R4 export + interop s MDTcore** | `backend/kmz/fhir.py`, `interop.py`, [`docs/14`](docs/14_INTEROP_MDTCORE.md) | B, C | 🟨 v1 |
| D9 | (volitelně) přihláška do **InterSystems** soutěže (FHIR/IRIS) | ověřit pravidla na místě | člověk + B | ⬜ |

## 3. Uživatelé a scénáře (pro koho to je)
| Uživatel | Kdy | Co potřebuje | Co mu dáme |
|---|---|---|---|
| **Chirurg / lékař oddělení** | vizita, průběžně | vědět, u koho se něco děje, dřív než to vybouchne | včasné varování s důkazem a podezřením, vypínatelné |
| **Lékař při propouštění** | D propuštění | správný stupeň CDC bez čtení 30 stran | návrh stupně + citace + CDC žebřík, potvrzení 1 klikem |
| **Datový manažer / registr kvality** (REDCap) | retrospektivně | klasifikovat stovky případů konzistentně | fronta jen nejistých (~9 %), export FHIR/CSV, audit |
| **Přednosta / kvalita péče** | měsíčně | trend komplikací, srovnání | CCI, podíl ≥ IIIa v čase (SHOULD) |
| **Onkologická komise (MDT)** | re-MDT po operaci | jak dopadla operace, smí jít pacient na adjuvanci | blok „Pooperační průběh“ v kontraktech MDTcore |
| **Výzkumný tým** | změna pravidel | konzistentní, auditovatelná pravidla | YAML pravidla s `why`, verzování, návrhy z oprav |

## 4. Funkční rozsah
**MUST** = bez toho neobstojíme v demu · **SHOULD** = výrazně zvedá šanci · **COULD** = jen když zbude čas.

| ID | Funkce | Prio | Vlastník | Stav |
|---|---|---|---|---|
| F01 | Načtení dokumentace (XML FN Brno), chronologická osa D+N | MUST | B | ✅ |
| F02 | Návrh nejvyššího stupně CDC (0–V) + seznam všech komplikací + CCI | MUST | B | ✅ |
| F03 | **Citace u každé komplikace** (doslovná, ověřená proti zdroji, klik → zvýraznění v dokumentu) | MUST | B, D | ✅ |
| F04 | **Jistota + alternativy + abstence** („neurčeno“) | MUST | A, B | ✅ |
| F05 | **Fronta podle nejistoty** (nejisté a kritické první) | MUST | C, D | ✅ |
| F06 | **Potvrdit / opravit (s důvodem) / nejasné** jedním klikem → audit log | MUST | C, D | ✅ |
| F07 | **EKG hospitalizace** (špička = komplikace, výška/barva = stupeň, čárkovaně = nejisté) | MUST | D | ✅ v1 |
| F08 | **Replay den po dni** (dokumentace přibývá, průběžný stupeň, alerty) | MUST | D | ✅ v1 |
| F09 | **Včasné varování** s důkazem, podezřením, **předstihem v hodinách**, vypínatelné | MUST | B | 🟨 ladit předstih |
| F10 | **Rizika při příjmu** (věk, ASA, DM, BMI, měkký pankreas, Wirsung, ztráta krve, katetry) | MUST | B | ✅ |
| F11 | **CDC žebřík** – proč tento stupeň, proč ne vyšší/nižší (kontrafaktuální vysvětlení) | MUST | B, D | ✅ |
| F12 | **„Mezi řádky“** – nesoulad propouštěcí zprávy a dekurzů/op. protokolů (`underdocumented`) | MUST | B | ✅ |
| F13 | **Změna pravidel za 30 min** (YAML, hot reload, přepočet, před/po) | MUST | B, C | ✅ mechanismus |
| F14 | **FHIR R4 export** (Condition, Observation CDC, DetectedIssue, Provenance, AIAST) | MUST | B | ✅ |
| F15 | **Lokální LLM** (Ollama/vLLM) jako druhý názor + strukturovaná extrakce, ověřené citace | MUST (popis) / SHOULD (živě) | A | 🟨 kód, neověřeno |
| F16 | Reasoning trace (čitelné kroky) | MUST | B | ✅ |
| F17 | Shrnutí hospitalizace v 5 větách s citacemi („když nemáte čas číst 30 stran“) | SHOULD | A, D | ⬜ |
| F18 | Návrhy úprav pravidel z oprav lékařů (HITL, který se učí; schvaluje člověk) | SHOULD | B, C, D | ⬜ |
| F19 | Přehled oddělení: rozložení stupňů, CCI, podíl ≥ IIIa v čase | SHOULD | D | 🟨 statistiky |
| F20 | Interop s MDTcore (`/interop/v1/mdtcore/{id}`, FHIR do IRIS) | SHOULD | B, C | ✅ v1 |
| F21 | Robustnost na jiný obor / styl zápisu (test + čísla) | SHOULD | A, B | ⬜ |
| F22 | Nahrání nového XML za běhu (data od zadavatele) | SHOULD | C, D | 🟨 API hotové |
| F23 | Klávesové zkratky revize (J/K, C, 0–7) | COULD | D | ⬜ |
| F24 | Export pro registr (CSV/REDCap) | COULD | C | ⬜ |
| F25 | „Zeptej se případu“ (Q&A s citacemi) | COULD | A | ⬜ |
| F26 | Načtení FHIR Bundle z MDTcore jako vstup (`fhir_input.py`) | COULD | B | ⬜ |

## 5. Matice splnění zadání (každý požadavek → řešení → důkaz v demu)
| Zdroj | Požadavek | Naše řešení | Kde | Důkaz v demu |
|---|---|---|---|---|
| PDF zadání | text → CDC grade (I–V, IIIa/b, IVa/b) | F02 (+ stupeň 0) | `rules.py`, `config/cdc_rules.yaml` | detail případu |
| PDF | „ne co se stalo, ale jak razantně se to řešilo“ | stupeň z **zásahu** (detektory zásahů, `why`) | `cdc_rules.yaml: interventions` | CDC žebřík |
| PDF | pochopit sled událostí, ne klíčová slova | události D+N, negace, exkluze, dekurzy vs zpráva | `rules.py` | trace, `underdocumented` |
| PDF | prompting / few-shot / CoT / ensembling | LLM strukturovaná extrakce + pravidla + ensemble | `llm.py`, `ensemble.py` | slide „jak to funguje“ |
| PDF | accuracy + confusion matrix | eval na expertních labelech | `evaluate.py`, `results/` | slide čísla |
| PDF | macro-F1 + **citace úseku textu** | citace u každé komplikace, ověřené | F03 | klik na citaci |
| PDF | **interpretovatelnost (reasoning trace)** | trace + CDC žebřík | F11, F16 | žebřík |
| PDF | **uncertainty / triage, umí nepřidělit grade** | jistota, alternativy, `abstain`, fronta | F04, F05 | fronta |
| PDF | **robustnost na jiné specializaci/stylu** | obecné detektory zásahů + test jiný obor | F21 | slide čísla |
| PDF | **human-in-the-loop**, lékař má kontrolu | F06 + audit + návrhy pravidel | F06, F18 | oprava SYN-0003 |
| Slide 7 | 01 Kde si je AI nejistá – a ukáže to? | jistota, alternativy, čárkovaná špička, fronta | F04, F05, F07 | fronta + detail |
| Slide 7 | 02 Jak lékař jedním klikem opraví stupeň – a proč? | 1 klik + rychlé důvody + audit + zpětná vazba | F06 | oprava |
| Slide 7 | 03 Hospitalizace bez čtení 30 stran | EKG + replay + shrnutí | F07, F08, F17 | EKG |
| Slide 7 | Stupeň a čas komplikace jednoznačně čitelné | velký badge + „D+N“ u každé špičky | F07 | EKG |
| Slide 8 | Real time – dokumentace přibývá den po dni | replay + `until_hours` API | F08 | ▶ přehrát |
| Slide 8 | Varování dřív, než to lékař zapíše, s důkazem | alert + signály + `lead_hours` | F09 | alert D+4 |
| Slide 8 | Zhoršující se stav (horečka, CRP, drén, ATB) | signály v `signals.yaml` | F09 | čipy signálů |
| Slide 8 | Rizika při příjmu (věk, ASA, DM, katetry) | F10 | `signals.yaml: risk_factors` | karta rizik |
| Slide 8 | Propojit zásah a následek (katetr → horečka → kultivace) | podezření z kombinace signálů | `suspicions` | text alertu |
| Slide 8 | „Měříme předstih, ne F1“ | `lead_hours`, medián předstihu | F09 | statistika |
| Slide 9 | Klinický přínos | 9 % k revizi, předstih, registr, re-MDT | – | čísla |
| Slide 9 | Originalita | EKG, žebřík, replay, HITL který se učí, „mezi řádky“, MDTcore | – | celé demo |
| Slide 9 | **Důvěryhodnost (důkazy, nejistota, audit stopa)** | F03, F04, F06, Provenance | – | demo |
| Slide 9 | Použitelnost bez školení | 1 obrazovka, 5 s orientace, 1 klik | D | test s laikem |
| Slide 9 | Funkční demo | Vercel + RPi + fallback + video | C, D | živě |
| Slide 9 | **Klinik přijde se změnou, 30 min** | YAML + hot reload + playbook | F13, [`docs/09`](docs/09_ZMENA_30MIN.md) | ukázat diff |
| Slide 9 | Podpůrný nástroj, ne diagnostika | text v UI, FHIR Device note, pitch | všude | patička |
| Slide 9 | Žádná reálná data bez anonymizace | jen syntetika; on-prem; pseudonym | – | slide on-prem |
| Slide 9 | **Každý alert s důkazem a jde vypnout** | `signals.yaml: enabled` | F09 | ukázat přepínač |
| Mentorka | labely per pacient, 0 existuje, nauzea spontánně = 0 | loader FN Brno, pravidlo upraveno | `evaluate.py` | 9/9 |
| Mentorka | **nesrovnává se baseline, cílem není %** | % jen jako důkaz důvěryhodnosti | – | pitch |
| Mentorka | transparentně klasifikovat, vizualizovat, rozhodovací proces, HITL, **be original** | F03–F18 | – | celé demo |
| Mentorka | **dashboard + kompletní aplikace + technický popis on-prem s lokálním LLM** | D1, D2, D3 | – | slide on-prem + RPi |
| Mentorka | výpočetní kapacitu nemají | pravidla běží na RPi, LLM volitelně | – | RPi na stole |

## 6. Kritéria poroty → jak bodujeme
| Kritérium | Co porota musí vidět (demo moment) | Odpovídá |
|---|---|---|
| Klinický přínos | „Z 500 hospitalizací otevřete jen 46.“ + alert D+4 s předstihem + re-MDT | D, B |
| Originalita | EKG hospitalizace + replay + CDC žebřík + „mezi řádky“ + HITL, který mění pravidla | D, B |
| Důvěryhodnost | klik na citaci → zvýrazněný text; „model si není jistý: 0 nebo I?“; audit; FHIR Provenance | B, D |
| Použitelnost | otevřu případ → do 5 s vím stupeň a kdy; oprava 1 klikem | D |
| Funkční demo | živě z RPi, žádný slide místo dema; záloha video + demo data | C, D |
| (+ InterSystems) | FHIR R4 Bundle, Provenance, AIAST, kompatibilita s IRIS/MDTcore | B |

## 7. Originalita – 7 věcí, které nikdo jiný mít nebude
1. **EKG hospitalizace** v řeči vizuálu zadavatele (špička = komplikace, výška = stupeň).
2. **Replay den po dni**, kde se alert rozsvítí dřív než zápis lékaře, s **předstihem v hodinách**.
3. **CDC žebřík**: kontrafaktuální vysvětlení „proč ne vyšší“ s citací u každé příčky.
4. **„Mezi řádky“**: detekce komplikace, která je v dekurzech, ale ne v propouštěcí zprávě.
5. **HITL, který se učí transparentně**: oprava s důvodem → návrh změny pravidla → schválení → méně případů ve frontě.
6. **Neuro-symbolika**: LLM čte a cituje, pravidla v YAML rozhodují. Klinik pravidlu rozumí a změní ho za 5 min.
7. **Ekosystém**: FHIR R4 + kompatibilita s MDTcore (onkologická komise) + běh na Raspberry Pi bez cloudu.

## 8. Nefunkční požadavky
- **On-premise:** žádné volání cloudu v produkčním režimu (`KMZ_LLM_PROVIDER=ollama|vllm`). Pravidla bez GPU (RPi).
- **Výkon:** 500 hospitalizací < 30 s (pravidla), detail případu < 1 s, start API < 90 s na RPi (cache: KMZ-031).
- **Spolehlivost dema:** web funguje bez API (demo data), ⚙ přepnutí URL, záložní video, laptop jako plán C.
- **Bezpečnost:** žádné klíče v gitu, CORS omezit na Vercel doménu před pitchem, zápis configu jen s tokenem (KMZ-034).
- **Soukromí:** pseudonym, žádná jména/RČ, syntetická data. GDPR a AI Act popsané v D3.
- **Přístupnost a čitelnost:** kontrast WCAG AA, klávesnice, od 360 px, velký stupeň (projektor!).
- **Testy:** `pytest` zelený na main vždy, `npm run build` zelený.

## 9. Architektura a integrace (odkazy)
- Architektura a příkazy: [`AGENTS.md`](AGENTS.md) §Architektura, [`README.md`](README.md)
- Pravidla CDC: [`docs/05_CDC_PRAVIDLA.md`](docs/05_CDC_PRAVIDLA.md) · FHIR: [`docs/06_FHIR.md`](docs/06_FHIR.md)
- On-premise: [`docs/12_ON_PREMISE.md`](docs/12_ON_PREMISE.md) · **MDTcore interop:** [`docs/14_INTEROP_MDTCORE.md`](docs/14_INTEROP_MDTCORE.md)
- **Koordinace agentů (povinně R.U.Ch.):** [`docs/13_RUCH.md`](docs/13_RUCH.md)

## 10. Metriky do pitche (jak je změříme)
| Metrika | Jak | Kdo | Aktuálně |
|---|---|---|---|
| Shoda s expertními labely (acc, macro-F1, matice) | `kmz.cli eval --labels data/labels.csv` | A | 9/9 (ukázka) |
| Podíl případů k revizi | `/stats.needs_review / n` | C | 46/500 = 9 % |
| Senzitivita alertů pro ≥ II, falešné alerty | skript v `results/` | B | ~92 % / ~12 % |
| **Medián předstihu alertu** (h) | `lead_hours` | B | ~0–3 h → cíl > 12 h |
| Robustnost (jiný obor) | 20 textů, acc pravidla/LLM/ensemble | A | – |
| Rychlost (laptop / RPi) | `time kmz.cli predict` | C | 14 s / ? |
| Čas lékaře na případ (odhad) | čtení 30 stran ~15 min vs revize ~1 min × jen 9 % | D | – |

## 11. Mimo rozsah (záměrně NEděláme)
Trénování vlastního modelu (není compute ani čas) · reálná data · integrace do konkrétního NIS (jen FHIR a popis) ·
diagnostická doporučení léčby · vlastní autentizace (on-prem = SSO nemocnice, popsáno v D3).

## 12. Rizika → mitigace
Viz [`docs/02_STRATEGIE.md`](docs/02_STRATEGIE.md) §Rizika. Klíčové: výpadek sítě (demo data + video), rozbitý main
(pytest + backup branch), 30min změna (YAML + playbook), overfit na šablony (robustnostní test + poctivost v pitchi).

## 13. Rozdělení práce
| Zadání | Kdo | Soubor |
|---|---|---|
| **A – Model a evaluace** (lokální LLM, eval, shrnutí, robustnost) | Claude #1 | [`zadani/A_MODEL.md`](zadani/A_MODEL.md) |
| **B – Klinická logika** (pravidla, signály, FHIR, 30min změna) | Claude #2 | [`zadani/B_KLINICKA_LOGIKA.md`](zadani/B_KLINICKA_LOGIKA.md) |
| **C – Backend + Raspberry Pi + provoz** | Claude #3 / Claude na RPi | [`zadani/C_BACKEND_RPI.md`](zadani/C_BACKEND_RPI.md) |
| **D – Web a UX** | Claude #4 | [`zadani/D_WEB_UX.md`](zadani/D_WEB_UX.md) |
| **E – Pitch, prezentace, video** | Claude #4 + lidé | [`zadani/E_PITCH.md`](zadani/E_PITCH.md) |
| **F – Integrace s MDTcore** | B + C (+ tým MDTcore) | [`zadani/F_INTEGRACE_MDTCORE.md`](zadani/F_INTEGRACE_MDTCORE.md) |
| **G – Raspberry Pi (runner)** | Claude na RPi | [`zadani/G_RASPBERRY_PI.md`](zadani/G_RASPBERRY_PI.md) |
| **H – Úkoly pro lidi** | Matyáš + tým | [`zadani/H_LIDE.md`](zadani/H_LIDE.md) |
