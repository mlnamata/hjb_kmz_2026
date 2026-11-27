# TASKS – task board (zdroj pravdy pro úkoly)

**Stavy:** ⬜ volné · 🟨 rozpracované (`@kdo`) · ✅ hotové · ⛔ blokované (důvod).
**Protokol:** vezmi ⬜ úkol své role se splněnými závislostmi → v R.U.Ch. `task "KMZ-0xx …" --to <JménoAgenta>` a
`task <id> doing` → tady změň stav na 🟨 `@JménoAgenta` → pracuj → commit `[X] KMZ-0xx: …` přes `./scripts/sync.sh` →
DoD splněno → ✅ + v R.U.Ch. `task <id> review` (schvaluje jiný agent nebo člověk, ne ty).
Měň jen řádky svých úkolů (konflikty). Detail každého úkolu = dílčí zadání v [`zadani/`](zadani/README.md).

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
| KMZ-010 | Eval pravidel na **plných labelech** | MUST | KMZ-080 | `results/eval_rules.md` + matice (obrázek) + per-class, čísla ve STATUS | ⬜ |
| KMZ-011 | Analýza každé chyby → `request B` s citací | MUST | 010 | seznam chyb s příčinou (pravidlo vs label) | ⬜ |
| KMZ-012 | **Lokální LLM (Ollama)** na 30 pestrých případech | MUST | – | `results/llm_local.md`: model, HW, latence, acc vs labely, % ověřených citací | ⬜ |
| KMZ-013 | Referenční běh Claude API na stejných 30 | SHOULD | 012 | tabulka lokální vs Claude vs pravidla vs ensemble | ⬜ |
| KMZ-014 | **Shrnutí hospitalizace v 5 větách s citacemi** | SHOULD | 012 | funkce + endpoint (s C) + předpočítané pro demo případy | ⬜ |
| KMZ-015 | Robustnost: 20 textů jiný obor/styl | SHOULD | – | `results/robustness.md` (pravidla/LLM/ensemble) | ⬜ |
| KMZ-016 | Ensemble predikce všech 500 | SHOULD | 012/013 | `data/processed/predictions_ensemble.jsonl` | ⬜ |
| KMZ-017 | Q&A nad případem s citacemi | COULD | 014 | endpoint + odpovědi jen s ověřenými citacemi | ⬜ |
| KMZ-018 | Prompt-injection test klinického textu | SHOULD | 012 | 3 útoky, výsledek v `results/security_llm.md` | ⬜ |

## B – Klinická logika → [`zadani/B_KLINICKA_LOGIKA.md`](zadani/B_KLINICKA_LOGIKA.md)
| ID | Úkol | Prio | Závisí na | DoD | Stav |
|---|---|---|---|---|---|
| KMZ-020 | Opravy pravidel podle chyb z evalu | MUST | 011 | test na každou opravu, acc ↑, `rules:` commit | ⬜ |
| KMZ-021 | **Ladění alertů: medián předstihu > 12 h, falešné < 10 %** | MUST | – | `results/alerts.md` (senzitivita, FP, medián předstihu) | ⬜ |
| KMZ-022 | Obecné detektory zásahů pro jiné obory | SHOULD | 015 | testy pro cholecystektomii/kolorektum | ⬜ |
| KMZ-023 | Validace FHIR (HL7 validator / HAPI / IRIS) | SHOULD | – | 0 errorů, postup v `docs/06_FHIR.md` | ⬜ |
| KMZ-024 | Návrhy úprav pravidel z oprav lékařů (backend) | SHOULD | – | funkce: opravy → návrh YAML diffu + počet dotčených případů | ⬜ |
| KMZ-025 | Generálka 30min změny (3 simulované změny) | MUST | – | každá < 15 min, zapsáno v `docs/09` | ⬜ |
| KMZ-026 | `fhir_input.py`: MDTcore Bundle → Case | COULD | 060 | test na syntetickém bundlu | ⬜ |
| KMZ-027 | Rehospitalizace do D+30 | COULD | – | parser + pravidla + test | ⬜ |

## C – Backend, RPi, provoz → [`zadani/C_BACKEND_RPI.md`](zadani/C_BACKEND_RPI.md)
| ID | Úkol | Prio | Závisí na | DoD | Stav |
|---|---|---|---|---|---|
| KMZ-030 | RPi běží (systemd, auto-update, tunel), URL ve STATUS | MUST | 070 | `curl <URL>/health` OK zvenku | ⬜ |
| KMZ-031 | Cache predikcí → start API < 90 s na RPi | MUST | – | změřeno, cache invalidovaná hashem configu | ⬜ |
| KMZ-032 | **R.U.Ch. hub** (RPi nebo Render), adresa předána lidem | MUST | – | všichni 4 agenti v jedné místnosti | ⬜ |
| KMZ-033 | Endpointy pro D: shrnutí, návrhy pravidel, přehled v čase, CSV export | SHOULD | 014, 024 | v `/docs`, kontrakt v `web/lib/types.ts` | ⬜ |
| KMZ-034 | Bezpečnost před demem: CORS, token na `PUT /config`, ship-check | MUST | – | skill `securitymaxxing:ship-check` bez blockerů | ⬜ |
| KMZ-035 | Zálohy: `backup.sh` každé 2 h + záloha SQLite | MUST | – | branche `backup/*` existují | ⬜ |
| KMZ-036 | `docker-compose` pro on-prem (core + ollama + web) | SHOULD | – | `docker compose up` funguje, popsáno v docs/12 | ⬜ |

## D – Web a UX → [`zadani/D_WEB_UX.md`](zadani/D_WEB_UX.md)
| ID | Úkol | Prio | Závisí na | DoD | Stav |
|---|---|---|---|---|---|
| KMZ-040 | Vercel deploy (Root `web`, env API URL) | MUST | 082 | veřejná URL ve STATUS | ⬜ |
| KMZ-041 | UX polish detailu (5 s orientace, projektor, kontrast) | MUST | – | review skillem `design-critique` + a11y bez kritických | ⬜ |
| KMZ-042 | Shrnutí hospitalizace nahoře v detailu | SHOULD | 014, 033 | zobrazeno s klikacími citacemi | ⬜ |
| KMZ-043 | Přehled oddělení (stupně, CCI, ≥ IIIa v čase) | SHOULD | 033 | stránka `/prehled` | ⬜ |
| KMZ-044 | UI návrhů pravidel (HITL, který se učí) | SHOULD | 024, 033 | lékař vidí návrh, počet dotčených, schválí | ⬜ |
| KMZ-045 | Klávesové zkratky fronty | COULD | – | J/K, C, 0–7, ? nápověda | ⬜ |
| KMZ-046 | Přepínač alertů v UI („alert jde vypnout“) | MUST | – | viditelný stav + vypnutí přes API config | ⬜ |
| KMZ-047 | Upload XML v UI | COULD | – | nahraný případ se objeví ve frontě | ⬜ |
| KMZ-048 | Mobil/360 px + klávesnice | SHOULD | – | Playwright screenshoty 390 px bez přetečení | ⬜ |

## E – Pitch → [`zadani/E_PITCH.md`](zadani/E_PITCH.md)
| ID | Úkol | Prio | Závisí na | DoD | Stav |
|---|---|---|---|---|---|
| KMZ-050 | Slidy v1 (9 slidů, vizuál výzvy) | MUST | – | `presentation/PULZ.pptx` | ⬜ |
| KMZ-051 | Čísla do slidů (A/B/C) | MUST | 010, 021 | žádné „TBD“ | ⬜ |
| KMZ-052 | Demo skript + 2 generálky na čas | MUST | 050 | ≤ limit organizátorů | ⬜ |
| KMZ-053 | Záložní video demo | MUST | 041 | 2–3 min, přehrává se offline | ⬜ |
| KMZ-054 | Q&A příprava (10 otázek) | SHOULD | – | odpovědi v `docs/07` | ⬜ |
| KMZ-055 | Slide on-prem + GDPR/AI Act | MUST | 036 | 1 slide, architektura + HW + pilot | ⬜ |

## F – Integrace s MDTcore → [`zadani/F_INTEGRACE_MDTCORE.md`](zadani/F_INTEGRACE_MDTCORE.md)
| ID | Úkol | Prio | Závisí na | DoD | Stav |
|---|---|---|---|---|---|
| KMZ-060 | Domluva kontraktu `kmz-mdtcore/1` s týmem MDTcore | SHOULD | 086 | potvrzeno, odkaz v docs/14 | ⬜ |
| KMZ-061 | Zápis našeho Bundle do IRIS for Health (Docker) | SHOULD | 023 | transaction 200, dohledatelné `Observation?patient=P03` | ⬜ |
| KMZ-062 | Patch pro MDTcore `services/fhir/ids.py` (vzory `hospNN-…`, `SYN-…`) | COULD | 060 | PR/patch v `docs/14` | ⬜ |
| KMZ-063 | Sekce „Pooperační průběh“ v MDTcore UI | COULD | 060 | (tým MDTcore) | ⬜ |
| KMZ-064 | Demo scénář P03 po resekci jater → KMZ → re-MDT | COULD | 061 | 1 slide + 30 s dema | ⬜ |

## G – Raspberry Pi → [`zadani/G_RASPBERRY_PI.md`](zadani/G_RASPBERRY_PI.md)
| ID | Úkol | Prio | DoD | Stav |
|---|---|---|---|---|
| KMZ-070 | `setup.sh`, pytest zelený, `kmz-api` běží | MUST | `curl localhost:8000/health` | ⬜ |
| KMZ-071 | Tunel → veřejná URL | MUST | URL nahlášena člověku | ⬜ |
| KMZ-072 | R.U.Ch. hub na RPi (pokud se zvolí) | SHOULD | `https://…/` otevře hub | ⬜ |
| KMZ-073 | Ollama malý model (ukázka on-prem LLM) | COULD | 1 případ klasifikován lokálně | ⬜ |

## H – Lidé → [`zadani/H_LIDE.md`](zadani/H_LIDE.md)
| ID | Úkol | Prio | Stav |
|---|---|---|---|
| KMZ-080 | Celý `labels.csv` → `data/labels.csv` | MUST | ⬜ |
| KMZ-081 | Založit R.U.Ch. místnost, kód **soukromě** rozeslat agentům | MUST | ⬜ |
| KMZ-082 | Vercel projekt (Root `web`) | MUST | ⬜ |
| KMZ-083 | API klíč / Ollama stroj pro LLM (nikdy do gitu) | SHOULD | ⬜ |
| KMZ-084 | Zjistit: délka pitche, deadline, co odevzdat, pravidla InterSystems | MUST | ⬜ |
| KMZ-085 | Konzultace s mentorkou (EKG, žebřík, alerty) – sobota ráno | MUST | ⬜ |
| KMZ-086 | Kontakt s týmem MDTcore (Plokar) | SHOULD | ⬜ |
| KMZ-087 | HW: RPi napájení, powerbanka, HDMI, záložní laptop | MUST | ⬜ |
| KMZ-088 | Generálka pitche, nahrání videa | MUST | ⬜ |
