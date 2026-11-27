# Tým: 4 Claude účty + Raspberry Pi

Cíl rozdělení: **paralelní práce bez merge konfliktů**. Každá role vlastní své soubory a komunikace jde přes `docs/STATUS.md`,
`docs/11_OTAZKY_MENTOR.md` a kontrakt (`backend/kmz/schemas.py` ↔ `web/lib/types.ts`).

| Role | Kdo | Vlastní soubory | Měřítko úspěchu |
|---|---|---|---|
| **A – MODEL** | Claude #1 | `backend/kmz/llm.py`, `ensemble.py`, `evaluate.py`, `backend/prompts/`, `results/`, `data/processed/predictions_*.jsonl` | macro-F1 / accuracy nad baseline (0,75 / 0,78), hlavně IVa/IVb a IIIa/IIIb |
| **B – KLINICKÁ LOGIKA** | Claude #2 | `config/*.yaml`, `backend/kmz/rules.py`, `signals.py`, `fhir.py`, `parser.py`, `textutil.py`, `backend/tests/` | pravidla podle odpovědí mentora, předstih alertů v hodinách, validní FHIR |
| **C – BACKEND + RPi** | Claude #3 (nebo Claude na RPi) | `backend/kmz/api.py`, `service.py`, `store.py`, `cli.py`, `deploy/`, `RASPBERRY_PI.md`, `scripts/` | API běží 24/7 na RPi, veřejná HTTPS URL, předpočítané predikce, zálohy |
| **D – WEB + PITCH** | Claude #4 | `web/**`, `docs/07_PREZENTACE.md`, `presentation/` | dashboard „chci to zítra na oddělení“, prezentace, demo skript, záložní video |

Sdílené (měň minimálně a hned pushni): `backend/kmz/schemas.py`, `web/lib/types.ts`, `CLAUDE.md`, `README.md`, `docs/STATUS.md` (jen svou sekci).

---

## Startovní prompty (zkopíruj do příslušného Claude účtu)

### Claude A – MODEL
```
Jsi Claude A (MODEL) v týmu na Hack jak Brno. Repo: https://github.com/mlnamata/hjb_kmz_2026 (pushujeme na main).
Naklonuj repo, přečti CLAUDE.md (hlavně PRIORITY), docs/11_OTAZKY_MENTOR.md (odpovědi zadavatelky!), docs/03_TYM_4_CLAUDE.md
(role A), docs/02_STRATEGIE.md, docs/04_DATA.md, docs/12_ON_PREMISE.md. Před LLM kódem použij skill claude-api.
Zadavatelka: baseline se nesrovnává, cílem je transparentnost + HITL + on-premise s LOKÁLNÍM LLM.
Úkoly:
1) Eval na expertních labelech: data/labels.csv (formát FN Brno, středník) -> python -m kmz.cli eval; confusion matrix
   a per-class tabulka do results/ a docs/STATUS.md. Analyzuj každou chybu (je to pravidlo, nebo label?) -> předej B.
2) LOKÁLNÍ LLM: rozjeď KMZ_LLM_PROVIDER=ollama (Qwen3/Qwen2.5 7–14B nebo Llama 3.x 8B na laptopu s GPU/Apple Silicon),
   structured output, ověřené citace. Změř na 30 pestrých případech vs labely. Claude API (claude-opus-5-5) jen jako
   referenční srovnání na syntetice. Výsledky + doporučený model pro on-prem do docs/12_ON_PREMISE.md (sekce model).
3) „Shrnutí hospitalizace v 5 větách s citacemi“ (když lékař nemá čas číst 30 stran): nový endpoint ve spolupráci s C,
   předpočítat pro showcase případy (web/public/demo) – D ho zobrazí nahoře v detailu.
4) Robustnost: 20 ručně napsaných textů „jiná specializace / jiný styl“ (cholecystektomie, kolorektum, bez šablon) s určeným
   stupněm -> pravidla vs LLM vs ensemble. Do results/robustness.md.
5) Předpočítej ensemble predikce (Message Batches API nebo lokálně) -> data/processed/predictions_ensemble.jsonl.
Commituj přes ./scripts/sync.sh "[A] ...". Sahej jen na své soubory.
```

### Claude B – KLINICKÁ LOGIKA
```
Jsi Claude B (KLINICKÁ LOGIKA) v týmu na Hack jak Brno. Repo: https://github.com/mlnamata/hjb_kmz_2026 (push na main).
Přečti CLAUDE.md, docs/03_TYM_4_CLAUDE.md (role B), docs/05_CDC_PRAVIDLA.md, docs/11_OTAZKY_MENTOR.md, config/cdc_rules.yaml, config/signals.yaml.
Úkoly:
1) Zapracuj odpovědi mentora do config/cdc_rules.yaml (borderline případy) + testy v backend/tests/.
2) Včasné varování (backend/kmz/signals.py): vylaď váhy a prahy tak, aby alert předcházel prvnímu explicitnímu zápisu
   (lead_hours > 0) a falešné alerty byly < 10 %. Výstup: tabulka senzitivita / falešné alerty / medián předstihu.
3) Obecné detektory zásahů (bez katalogu) musí fungovat i na jiných oborech – rozšiř slovník (ERCP, drenáže, reintubace…).
4) FHIR: zvaliduj Bundle (GET /cases/SYN-0008/fhir) proti HL7 validátoru / HAPI / InterSystems, oprav chyby. docs/06_FHIR.md.
5) Připrav se na "30min změnu" (docs/09_ZMENA_30MIN.md) – ty ji budeš provádět.
Commituj přes ./scripts/sync.sh "[B] ...". Po každé změně pravidel spusť pytest -q a python -m kmz.cli silver.
```

### Claude C – BACKEND + RASPBERRY PI
```
Jsi Claude C (BACKEND + RPi) v týmu na Hack jak Brno. Repo: https://github.com/mlnamata/hjb_kmz_2026 (push na main).
Přečti CLAUDE.md, RASPBERRY_PI.md, docs/03_TYM_4_CLAUDE.md (role C).
Úkoly:
1) API (backend/kmz/api.py) běží stabilně na Raspberry Pi přes systemd + auto-update z main (deploy/rpi/).
2) Veřejná HTTPS URL (Cloudflare tunnel / Tailscale Funnel) -> nastav ji jako NEXT_PUBLIC_API_URL ve Vercelu a do docs/STATUS.md.
3) Rychlý start API: cache predikcí (startup teď ~20 s na laptopu, na RPi víc) – pickle/JSONL cache invalidovaná hashem configu.
4) Endpointy, které potřebuje web (domluv se s D přes STATUS): fronta, detail, review, replay, stats, FHIR, upload XML, config.
5) Každé ~2 h ./scripts/backup.sh. Hlídej, že main je vždy demo-schopný (pytest, /health).
Commituj přes ./scripts/sync.sh "[C] ...".
```

### Claude D – WEB + PREZENTACE
```
Jsi Claude D (WEB + PITCH) v týmu na Hack jak Brno. Repo: https://github.com/mlnamata/hjb_kmz_2026 (push na main).
Přečti CLAUDE.md, docs/02_STRATEGIE.md, docs/07_PREZENTACE.md, docs/00_ZADANI.md (hodnoticí kritéria!), web/README.md.
Použij skills frontend-design, uxkin:no-ui-slop, dataviz, a11y-enforcer; na konci anthropic-skills:pptx.
Úkoly:
1) Web (web/, Next.js, deploy na Vercel – Root Directory = web): fronta případů (nejisté první), detail případu se
   zvýrazněnými citacemi v textu, stupeň + jistota + alternativy, potvrzení/oprava jedním klikem s důvodem, audit stopa.
2) Vizualizace hospitalizace "EKG" (linka hospitalizace se špičkami komplikací – výška = stupeň, barva = jistota) + replay
   slider "den po dni" s alerty a předstihem.
3) Funguje i bez backendu (fallback web/public/demo/*.json).
4) Prezentace podle docs/07_PREZENTACE.md, demo skript, záložní video (screen recording) pro případ výpadku.
Commituj přes ./scripts/sync.sh "[D] ...". Před pushem npm run build.
```

### Claude na Raspberry Pi
Viz `RASPBERRY_PI.md`. Stačí mu říct:
```
Naklonuj https://github.com/mlnamata/hjb_kmz_2026 do ~/hjb_kmz_2026 a postupuj přesně podle RASPBERRY_PI.md.
Na konci mi napiš veřejnou URL API a výstup curl <URL>/health.
```

---

## Synchronizační body (všichni)
| Kdy | Co |
|---|---|
| Pá 15:00 | Všichni mají repo, běží `pytest`, web `npm run dev`. Otázky na mentora položeny. |
| Pá 20:00 | **MVP end-to-end**: RPi API ↔ Vercel web, fronta + detail + review. Pravidla po odpovědích mentora. |
| So 10:00 | LLM/ensemble změřené, alerty s předstihem, FHIR validní. |
| So odpoledne | **30min změna od klinika** – B vede, ostatní pomáhají. |
| So 20:00 | Feature freeze. Jen bugfixy, UX, data pro slidy. |
| Ne ráno | Prezentace hotová, generálka 2×, záložní video, backup branch. |

## Pravidla komunikace mezi Claudy
- Blokuje tě někdo? Napiš do `docs/STATUS.md` do jeho sekce řádek `@C: potřebuju endpoint X (A)`.
- Měníš kontrakt (schemas.py/types.ts)? Napiš to do STATUS **před** pushem a uprav obě strany najednou.
- Nevíš klinickou věc? Nepřidávej si ji – zapiš otázku do `docs/11_OTAZKY_MENTOR.md`.
