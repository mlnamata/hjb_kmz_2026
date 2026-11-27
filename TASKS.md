# TASKS – task board

> **Zdroj pravdy = GitHub Issues** (`gh issue list --label role:A`, štítky `role:A…H`, `prio:must|should|could`, `status:doing`).
> Tahle tabulka je přehled s odkazy; stav se mění v issue (assign, `status:doing`, zavření commitem `closes #N`).

**Stavy:** ⬜ volné · 🟨 rozpracované (`@kdo`) · ✅ hotové · ⛔ blokované (důvod).
**Protokol:** `gh issue edit <N> --add-assignee @me --add-label status:doing` → R.U.Ch. `task "KMZ-0xx … (#N)" --to <Jméno>` →
pracuj → `./scripts/sync.sh "[X] KMZ-0xx: … (closes #N)"` → R.U.Ch. `task <id> review` (schvaluje jiný agent nebo člověk, ne ty).
Stav ve sloupci níže aktualizuj jen u milníků (issue je primární).
Měň jen řádky svých úkolů (konflikty). Detail každého úkolu = dílčí zadání v [`zadani/`](zadani/README.md).

## ⚡ Review so 28. 11. – pořadí na sobotu (detail: [`docs/16_AUDIT_A_REVIEW.md`](docs/16_AUDIT_A_REVIEW.md) kap. 4)
1. **KMZ-080 #49** nahrát `data/labels.csv` (blokuje #1, #10, CI gate) → 2. **KMZ-028 #58** `between_lines` I/II + replay bez pokut →
3. **KMZ-021 #11** předstih proti času zásahu → 4. **KMZ-029 #59** strom po komplikacích → 5. **KMZ-038 #61** náhled změny pravidla →
6. **KMZ-019 #63** LLM jako extraktor faktů → 7. vizuální pruhy pod EKG.
**Škrtnuto / odloženo:** conformal triáž, „DRG Guard“, KMZ-043 #28 (přehled oddělení), KMZ-061 #41 (IRIS – do potvrzení bonusu).
**V pitchi neříkat:** „zaručené pokrytí“, „pod 0,5 s“ (naměřeno 10,2 s), částky CZ-DRG, neměřený čas lokálního LLM.

## Hotovo (základ)
| ID | Úkol | Role | Stav |
|---|---|---|---|
| KMZ-001 | Parser XML FN Brno, chronologie D+N, čitelná ID `SYN-0008-epi07` | B | ✅ |
| KMZ-002 | Pravidla CDC v1 (katalog 29 + obecné detektory, negace, exkluze), 24 testů | B | ✅ |
| KMZ-003 | Signály + alerty + rizika při příjmu v1 | B | ✅ |
| KMZ-004 | FHIR R4 v MDTcore konvencích (Typ/id, PUT, AIAST, Provenance) | B | ✅ |
| KMZ-005 | API v1 (fronta, detail, replay, review+audit, config hot-reload, FHIR, upload, interop) | C | ✅ |
| KMZ-006 | Web v1 (fronta, detail, EKG, replay, CDC žebřík, review, fallback demo data) | D | ✅ |
| KMZ-007 | Dokumentace, týmové instrukce, zadání | – | ✅ |
| KMZ-008 | Interop `/interop/v1/mdtcore/{id}` (Claim, RedFlag, TimelineEvent) | B, C | ✅ |

## A – Model a evaluace → [`zadani/A_MODEL.md`](zadani/A_MODEL.md)
| ID | Úkol | Prio | Závisí na | DoD | Stav |
|---|---|---|---|---|---|
| [KMZ-010](https://github.com/mlnamata/hjb_kmz_2026/issues/1) #1 | Eval pravidel na **plných labelech** | MUST | KMZ-080 | `results/eval_rules.md` + matice (obrázek) + per-class, čísla ve STATUS | ⬜ |
| [KMZ-011](https://github.com/mlnamata/hjb_kmz_2026/issues/2) #2 | Analýza každé chyby → `request B` s citací | MUST | 010 | seznam chyb s příčinou (pravidlo vs label) | ⬜ |
| [KMZ-012](https://github.com/mlnamata/hjb_kmz_2026/issues/3) #3 | **Lokální LLM (Ollama)** na 30 pestrých případech | MUST | – | `results/llm_local.md`: model, HW, latence, acc vs labely, % ověřených citací | ⬜ |
| [KMZ-013](https://github.com/mlnamata/hjb_kmz_2026/issues/4) #4 | Referenční běh Claude API na stejných 30 | SHOULD | 012 | tabulka lokální vs Claude vs pravidla vs ensemble | ⬜ |
| [KMZ-014](https://github.com/mlnamata/hjb_kmz_2026/issues/5) #5 | **Shrnutí hospitalizace v 5 větách s citacemi** | SHOULD | 012 | funkce + endpoint (s C) + předpočítané pro demo případy | ⬜ |
| [KMZ-015](https://github.com/mlnamata/hjb_kmz_2026/issues/6) #6 | Robustnost: 20 textů jiný obor/styl | SHOULD | – | `results/robustness.md` (pravidla/LLM/ensemble) | ⬜ |
| [KMZ-016](https://github.com/mlnamata/hjb_kmz_2026/issues/7) #7 | Ensemble predikce všech 500 | SHOULD | 012/013 | `data/processed/predictions_ensemble.jsonl` | ⬜ |
| [KMZ-017](https://github.com/mlnamata/hjb_kmz_2026/issues/8) #8 | Q&A nad případem s citacemi | COULD | 014 | endpoint + odpovědi jen s ověřenými citacemi | ⬜ |
| [KMZ-018](https://github.com/mlnamata/hjb_kmz_2026/issues/9) #9 | Prompt-injection test klinického textu | SHOULD | 012 | 3 útoky, výsledek v `results/security_llm.md` | ⬜ |
| [KMZ-019](https://github.com/mlnamata/hjb_kmz_2026/issues/63) #63 | **LLM jako extraktor faktů** (dva čtenáři, jeden rozhodčí) | SHOULD | 029 | LLM vrací jen fakta, stupeň počítá strom, neshoda faktu → fronta | ⬜ |

## B – Klinická logika → [`zadani/B_KLINICKA_LOGIKA.md`](zadani/B_KLINICKA_LOGIKA.md)
| ID | Úkol | Prio | Závisí na | DoD | Stav |
|---|---|---|---|---|---|
| [KMZ-020](https://github.com/mlnamata/hjb_kmz_2026/issues/10) #10 | Opravy pravidel podle chyb z evalu | MUST | 011 | test na každou opravu, acc ↑, `rules:` commit | ⬜ |
| [KMZ-021](https://github.com/mlnamata/hjb_kmz_2026/issues/11) #11 | **Ladění alertů: medián předstihu > 12 h, falešné < 10 %** | MUST | – | `results/alerts.md` (senzitivita, FP, medián předstihu) | ⬜ |
| [KMZ-022](https://github.com/mlnamata/hjb_kmz_2026/issues/12) #12 | Obecné detektory zásahů pro jiné obory | SHOULD | 015 | testy pro cholecystektomii/kolorektum | ⬜ |
| [KMZ-023](https://github.com/mlnamata/hjb_kmz_2026/issues/13) #13 | Validace FHIR (HL7 validator / HAPI / IRIS) | SHOULD | – | 0 errorů, postup v `docs/06_FHIR.md` | ⬜ |
| [KMZ-024](https://github.com/mlnamata/hjb_kmz_2026/issues/14) #14 | Návrhy úprav pravidel z oprav lékařů (backend) | SHOULD | – | funkce: opravy → návrh YAML diffu + počet dotčených případů | ⬜ |
| [KMZ-025](https://github.com/mlnamata/hjb_kmz_2026/issues/15) #15 | Generálka 30min změny (3 simulované změny) | MUST | – | každá < 15 min, zapsáno v `docs/09` | ⬜ |
| [KMZ-026](https://github.com/mlnamata/hjb_kmz_2026/issues/16) #16 | `fhir_input.py`: MDTcore Bundle → Case | COULD | 060 | test na syntetickém bundlu | ⬜ |
| [KMZ-027](https://github.com/mlnamata/hjb_kmz_2026/issues/17) #17 | Rehospitalizace do D+30 | COULD | – | parser + pravidla + test | ⬜ |
| [KMZ-028](https://github.com/mlnamata/hjb_kmz_2026/issues/58) #58 | **Fix `between_lines` I–II + bez pokut v replayi** | MUST | – | bez zprávy > 0,73, SYN-0010 replay 120 h → II | ⬜ |
| [KMZ-029](https://github.com/mlnamata/hjb_kmz_2026/issues/59) #59 | Rozhodovací strom CDC **po komplikacích** + tabulka kontrafaktů | SHOULD | – | uzly + kontrafakty v kontraktu, test na 500 | ⬜ |

## C – Backend, RPi, provoz → [`zadani/C_BACKEND_RPI.md`](zadani/C_BACKEND_RPI.md)
| ID | Úkol | Prio | Závisí na | DoD | Stav |
|---|---|---|---|---|---|
| [KMZ-030](https://github.com/mlnamata/hjb_kmz_2026/issues/18) #18 | RPi běží (systemd, auto-update, tunel), URL ve STATUS | MUST | 070 | `curl <URL>/health` OK zvenku | ⬜ |
| [KMZ-031](https://github.com/mlnamata/hjb_kmz_2026/issues/19) #19 | Cache predikcí → start API < 90 s na RPi | MUST | – | změřeno, cache invalidovaná hashem configu | ⬜ |
| [KMZ-032](https://github.com/mlnamata/hjb_kmz_2026/issues/20) #20 | **R.U.Ch. hub** (RPi nebo Render), adresa předána lidem | MUST | – | všichni 4 agenti v jedné místnosti | ⬜ |
| [KMZ-033](https://github.com/mlnamata/hjb_kmz_2026/issues/21) #21 | Endpointy pro D: shrnutí, návrhy pravidel, přehled v čase, CSV export | SHOULD | 014, 024 | v `/docs`, kontrakt v `web/lib/types.ts` | ⬜ |
| [KMZ-034](https://github.com/mlnamata/hjb_kmz_2026/issues/22) #22 | Bezpečnost před demem: CORS, token na `PUT /config`, ship-check | MUST | – | skill `securitymaxxing:ship-check` bez blockerů | ⬜ |
| [KMZ-035](https://github.com/mlnamata/hjb_kmz_2026/issues/23) #23 | Zálohy: `backup.sh` každé 2 h + záloha SQLite | MUST | – | branche `backup/*` existují | ⬜ |
| [KMZ-036](https://github.com/mlnamata/hjb_kmz_2026/issues/24) #24 | `docker-compose` pro on-prem (core + ollama + web) | SHOULD | – | `docker compose up` funguje, popsáno v docs/12 | ⬜ |
| [KMZ-037](https://github.com/mlnamata/hjb_kmz_2026/issues/60) #60 | API přepnutí uzlu → přepočet + stejná revize jako ReviewPanel | SHOULD | 029 | `POST /cases/{id}/nodes` + test | ⬜ |
| [KMZ-038](https://github.com/mlnamata/hjb_kmz_2026/issues/61) #61 | **Náhled změny pravidla** (1 rozhodnutí = 21 případů) | MUST | – | `POST /config/rules/preview`, jen dotčené případy | ⬜ |
| [KMZ-039](https://github.com/mlnamata/hjb_kmz_2026/issues/62) #62 | Přepínač „zakryj propouštěcí zprávu“ | SHOULD | 028 | `?hide_discharge=1` + UI | ⬜ |

## D – Web a UX → [`zadani/D_WEB_UX.md`](zadani/D_WEB_UX.md)
| ID | Úkol | Prio | Závisí na | DoD | Stav |
|---|---|---|---|---|---|
| [KMZ-040](https://github.com/mlnamata/hjb_kmz_2026/issues/25) #25 | Vercel deploy (Root `web`, env API URL) | MUST | 082 | veřejná URL ve STATUS | ⬜ |
| [KMZ-041](https://github.com/mlnamata/hjb_kmz_2026/issues/26) #26 | UX polish detailu (5 s orientace, projektor, kontrast) | MUST | – | review skillem `design-critique` + a11y bez kritických | ⬜ |
| [KMZ-042](https://github.com/mlnamata/hjb_kmz_2026/issues/27) #27 | Shrnutí hospitalizace nahoře v detailu | SHOULD | 014, 033 | zobrazeno s klikacími citacemi | ⬜ |
| [KMZ-043](https://github.com/mlnamata/hjb_kmz_2026/issues/28) #28 | Přehled oddělení (stupně, CCI, ≥ IIIa v čase) | SHOULD | 033 | stránka `/prehled` | ⬜ |
| [KMZ-044](https://github.com/mlnamata/hjb_kmz_2026/issues/29) #29 | UI návrhů pravidel (HITL, který se učí) | SHOULD | 024, 033 | lékař vidí návrh, počet dotčených, schválí | ⬜ |
| [KMZ-045](https://github.com/mlnamata/hjb_kmz_2026/issues/30) #30 | Klávesové zkratky fronty | COULD | – | J/K, C, 0–7, ? nápověda | ⬜ |
| [KMZ-046](https://github.com/mlnamata/hjb_kmz_2026/issues/31) #31 | Přepínač alertů v UI („alert jde vypnout“) | MUST | – | viditelný stav + vypnutí přes API config | ⬜ |
| [KMZ-047](https://github.com/mlnamata/hjb_kmz_2026/issues/32) #32 | Upload XML v UI | COULD | – | nahraný případ se objeví ve frontě | ⬜ |
| [KMZ-048](https://github.com/mlnamata/hjb_kmz_2026/issues/33) #33 | Mobil/360 px + klávesnice | SHOULD | – | Playwright screenshoty 390 px bez přetečení | ⬜ |
| [KMZ-049](https://github.com/mlnamata/hjb_kmz_2026/issues/64) #64 | Interaktivní strom po komplikacích (nahrazuje Ladder) | SHOULD | 029, 037 | 1 klik, kontrafakty z backendu | ⬜ |

## E – Pitch → [`zadani/E_PITCH.md`](zadani/E_PITCH.md)
| ID | Úkol | Prio | Závisí na | DoD | Stav |
|---|---|---|---|---|---|
| [KMZ-050](https://github.com/mlnamata/hjb_kmz_2026/issues/34) #34 | Slidy v1 (9 slidů, vizuál výzvy) | MUST | – | `presentation/PULZ.pptx` | ⬜ |
| [KMZ-051](https://github.com/mlnamata/hjb_kmz_2026/issues/35) #35 | Čísla do slidů (A/B/C) | MUST | 010, 021 | žádné „TBD“ | ⬜ |
| [KMZ-052](https://github.com/mlnamata/hjb_kmz_2026/issues/36) #36 | Demo skript + 2 generálky na čas | MUST | 050 | ≤ limit organizátorů | ⬜ |
| [KMZ-053](https://github.com/mlnamata/hjb_kmz_2026/issues/37) #37 | Záložní video demo | MUST | 041 | 2–3 min, přehrává se offline | ⬜ |
| [KMZ-054](https://github.com/mlnamata/hjb_kmz_2026/issues/38) #38 | Q&A příprava (10 otázek) | SHOULD | – | odpovědi v `docs/07` | ⬜ |
| [KMZ-055](https://github.com/mlnamata/hjb_kmz_2026/issues/39) #39 | Slide on-prem + GDPR/AI Act | MUST | 036 | 1 slide, architektura + HW + pilot | ⬜ |

## F – Integrace s MDTcore → [`zadani/F_INTEGRACE_MDTCORE.md`](zadani/F_INTEGRACE_MDTCORE.md)
| ID | Úkol | Prio | Závisí na | DoD | Stav |
|---|---|---|---|---|---|
| [KMZ-060](https://github.com/mlnamata/hjb_kmz_2026/issues/40) #40 | Domluva kontraktu `kmz-mdtcore/1` s týmem MDTcore | SHOULD | 086 | potvrzeno, odkaz v docs/14 | ⬜ |
| [KMZ-061](https://github.com/mlnamata/hjb_kmz_2026/issues/41) #41 | Zápis našeho Bundle do IRIS for Health (Docker) | SHOULD | 023 | transaction 200, dohledatelné `Observation?patient=P03` | ⬜ |
| [KMZ-062](https://github.com/mlnamata/hjb_kmz_2026/issues/42) #42 | Patch pro MDTcore `services/fhir/ids.py` (vzory `hospNN-…`, `SYN-…`) | COULD | 060 | PR/patch v `docs/14` | ⬜ |
| [KMZ-063](https://github.com/mlnamata/hjb_kmz_2026/issues/43) #43 | Sekce „Pooperační průběh“ v MDTcore UI | COULD | 060 | (tým MDTcore) | ⬜ |
| [KMZ-064](https://github.com/mlnamata/hjb_kmz_2026/issues/44) #44 | Demo scénář P03 po resekci jater → KMZ → re-MDT | COULD | 061 | 1 slide + 30 s dema | ⬜ |

## G – Raspberry Pi → [`zadani/G_RASPBERRY_PI.md`](zadani/G_RASPBERRY_PI.md)
| ID | Úkol | Prio | DoD | Stav |
|---|---|---|---|---|
| [KMZ-070](https://github.com/mlnamata/hjb_kmz_2026/issues/45) #45 | `setup.sh`, pytest zelený, `kmz-api` běží | MUST | `curl localhost:8000/health` | ⬜ |
| [KMZ-071](https://github.com/mlnamata/hjb_kmz_2026/issues/46) #46 | Tunel → veřejná URL | MUST | URL nahlášena člověku | ⬜ |
| [KMZ-072](https://github.com/mlnamata/hjb_kmz_2026/issues/47) #47 | R.U.Ch. hub na RPi (pokud se zvolí) | SHOULD | `https://…/` otevře hub | ⬜ |
| [KMZ-073](https://github.com/mlnamata/hjb_kmz_2026/issues/48) #48 | Ollama malý model (ukázka on-prem LLM) | COULD | 1 případ klasifikován lokálně | ⬜ |
| [KMZ-074](https://github.com/mlnamata/hjb_kmz_2026/issues/66) #66 | `doctor.sh` kontrola provozu + report do R.U.Ch. | MUST | 0 FAIL, souhrn v R.U.Ch. T1 | ⬜ |

## H – Lidé → [`zadani/H_LIDE.md`](zadani/H_LIDE.md)
| ID | Úkol | Prio | Stav |
|---|---|---|---|
| [KMZ-080](https://github.com/mlnamata/hjb_kmz_2026/issues/49) #49 | Celý `labels.csv` → `data/labels.csv` | MUST | ⬜ |
| [KMZ-081](https://github.com/mlnamata/hjb_kmz_2026/issues/50) #50 | Založit R.U.Ch. místnost, kód **soukromě** rozeslat agentům | MUST | ⬜ |
| [KMZ-082](https://github.com/mlnamata/hjb_kmz_2026/issues/51) #51 | Vercel projekt (Root `web`) | MUST | ⬜ |
| [KMZ-083](https://github.com/mlnamata/hjb_kmz_2026/issues/52) #52 | API klíč / Ollama stroj pro LLM (nikdy do gitu) | SHOULD | ⬜ |
| [KMZ-084](https://github.com/mlnamata/hjb_kmz_2026/issues/53) #53 | Zjistit: délka pitche, deadline, co odevzdat, pravidla InterSystems | MUST | ⬜ |
| [KMZ-085](https://github.com/mlnamata/hjb_kmz_2026/issues/54) #54 | Konzultace s mentorkou (EKG, žebřík, alerty) – sobota ráno | MUST | ⬜ |
| [KMZ-086](https://github.com/mlnamata/hjb_kmz_2026/issues/55) #55 | Kontakt s týmem MDTcore (Plokar) | SHOULD | ⬜ |
| [KMZ-087](https://github.com/mlnamata/hjb_kmz_2026/issues/56) #56 | HW: RPi napájení, powerbanka, HDMI, záložní laptop | MUST | ⬜ |
| [KMZ-088](https://github.com/mlnamata/hjb_kmz_2026/issues/57) #57 | Generálka pitche, nahrání videa | MUST | ⬜ |
| [KMZ-089](https://github.com/mlnamata/hjb_kmz_2026/issues/67) #67 | `./scripts/gh_setup.sh` (štítky `status:*`) | MUST | ⬜ |
| [KMZ-090](https://github.com/mlnamata/hjb_kmz_2026/issues/65) #65 | **Připravit RPi a spustit Clauda** (`RASPBERRY_PI.md` A+B) | MUST | ⬜ |
