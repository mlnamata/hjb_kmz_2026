# CLAUDE.md – pravidla pro VŠECHNY Claude instance v tomto repu

Projekt: **Hack jak Brno 2026, výzva č. 4 „Komplikace mezi řádky“ (FN Brno)**: z nestrukturované hospitalizační
dokumentace navrhnout stupeň pooperační komplikace podle **Clavien–Dindo** (0, I, II, IIIa, IIIb, IVa, IVb, V)
s citací důkazu, mírou jistoty, human-in-the-loop revizí, včasným varováním a FHIR exportem.

Hackathon: **27.–29. 11. 2026**, FN u sv. Anny, Brno. Start v pátek ve 13:00, výsledky v neděli. Na čase záleží víc než na eleganci.

## ⚡ PRIORITY po odpovědi zadavatelky (pá 19:07) – čti jako první
1. **Neměří se procenta proti baseline.** Hodnotí se: dashboard pro lékaře, transparentnost, vizualizace hospitalizace,
   human-in-the-loop, originalita („Be original“), funkční demo, a **technický popis on-premise nasazení s lokálním LLM**.
2. **On-premise first:** vše musí jít provozovat v síti FNB bez cloudu (pravidla offline + lokální LLM přes Ollama/vLLM).
   Claude API smíme používat při vývoji na syntetických datech, ale v prezentaci a architektuře je výchozí lokální LLM.
3. Labely jsou k dispozici (`data/labels*.csv`) – přesnost měříme, ale je to důkaz důvěryhodnosti, ne cíl.

## 0. Než začneš (2 minuty)
1. `git pull --rebase --autostash`
2. Přečti `docs/STATUS.md` (kdo na čem dělá) a **svou roli** v `docs/03_TYM_4_CLAUDE.md`.
3. Přečti `docs/11_OTAZKY_MENTOR.md`: odpovědi od klinika mají přednost před vším ostatním.
4. Jazyk: s týmem mluv česky, kód a identifikátory piš anglicky a komentáře česky.

## 1. Git – všichni pushují na `main`
- **Malé commity často** (každých 20–40 min nebo po každé fungující věci). Prefix role: `[A] …`, `[B] …`, `[C] …`, `[D] …`.
- Commit a push dělej jen přes `./scripts/sync.sh "[X] zpráva"`. Skript udělá add, commit, `pull --rebase` a push s retry.
- **Sahej jen na své soubory** (vlastnictví v `docs/03_TYM_4_CLAUDE.md`). Sdílené soubory (`backend/kmz/schemas.py`,
  `web/lib/types.ts`, `CLAUDE.md`, `README.md`) měň minimálně a hned pushni.
- `docs/STATUS.md`: každý edituje **jen svou sekci**.
- **Nikdy** `push --force` na main, nikdy nepřepisuj historii, nikdy nemaž cizí soubory.
- Konflikt při rebase vyřeš tak, že zachováš OBĚ změny. Když si nejsi jistý, `git rebase --abort` a napiš to do STATUS.
- Zálohy: `./scripts/backup.sh` vytvoří branch `backup/YYYYMMDD-HHMM` z aktuálního main. Spusť ho před riskantní změnou
  a pravidelně každé ~2 h (stará se Claude C). Na backup branche se nevyvíjí.
- **Main musí být vždy demo-schopný.** Před pushem: `cd backend && pytest -q`, a pokud jsi měnil web, `cd web && npm run build`.

## 2. Architektura (stručně)
```
data/raw/synthetic/*.xml ─► backend/kmz/parser.py ─► Case (dokumenty chronologicky, čas relativně k D+0)
                                   │
          ┌────────────────────────┼─────────────────────────────┐
          ▼                        ▼                             ▼
   rules.py (pravidla,       llm.py (Claude, structured     signals.py (včasné varování,
   config/cdc_rules.yaml)    output + ověřené citace)       rizika při příjmu, config/signals.yaml)
          └──────────► ensemble.py ◄───────┘                     │
                           │                                     │
                     service.py ──► api.py (FastAPI, Raspberry Pi :8000) ──► Cloudflare/Tailscale tunel
                           │                                     │
                      fhir.py (R4 Bundle)                   web/ (Next.js na Vercelu)
                      store.py (SQLite audit)               fallback: web/public/demo/*.json
```
- **Pravidla rozhodují, LLM čte.** Stupeň musí jít vysvětlit: zásah → stupeň (`config/cdc_rules.yaml`, pole `why`).
- **Každý stupeň má důkaz** (doslovná citace + doc_id). Citace od LLM se ověřují (`textutil.verify_quote`).
- **Nejistota je funkce, ne chyba:** `confidence`, `alternatives`, `needs_review`, `abstain`. Nejisté případy jdou do fronty jako první.
- **Konfigurace místo kódu:** „klinik přijde se změnou, máte 30 min“. Řeší se v YAML (`PUT /config/rules`), viz `docs/09_ZMENA_30MIN.md`.

## 3. Příkazy
```bash
cd backend && uv venv && . .venv/bin/activate && uv pip install -e ".[dev]"   # setup
pytest -q                                          # testy (musí projít před pushem)
python -m kmz.cli show SYN-0008                    # lidsky čitelný rozbor případu
python -m kmz.cli predict --method rules           # predikce -> data/processed/predictions_rules.jsonl
python -m kmz.cli predict --method ensemble --limit 50   # pravidla + LLM (potřebuje ANTHROPIC_API_KEY)
python -m kmz.cli eval --labels data/labels.csv --pred data/processed/predictions_rules.jsonl
python -m kmz.cli silver                           # silver labely z pravidel (NEJSOU to expertní labely!)
python -m kmz.cli export-web                       # statická demo data pro web (fallback bez backendu)
uvicorn kmz.api:app --reload --port 8000           # API, dokumentace na /docs
cd web && npm i && npm run dev                     # web, NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 4. Tvrdá pravidla kvality (porota = klinici)
1. Žádný stupeň bez citace z textu. Žádná citace, která není ve zdroji.
2. UI musí jednoznačně ukázat **stupeň + kdy komplikace vznikla** (bez školení, do 5 s).
3. Oprava lékařem jedním klikem, **s důvodem** → audit log (`store.py`) → zpětná vazba (`/feedback.csv`).
4. Alerty: každý s důkazem a **dají se vypnout** (`config/signals.yaml: enabled`).
5. Je to podpůrný nástroj, ne diagnostika. Tuhle větu má UI i prezentace.
6. Žádná reálná data bez anonymizace. Klíče (ANTHROPIC_API_KEY…) **nikdy do gitu**, jen do `.env` nebo `/etc/kmz.env`.
7. Neoverfitovat na syntetické šablony: unseen set může být **jiná specializace**. Obecné detektory zásahů musí fungovat i bez katalogu.

## 5. LLM
- Default model `claude-opus-5-5` (env `KMZ_LLM_MODEL`), effort `KMZ_LLM_EFFORT` (default medium). Volba levnějšího
  modelu je rozhodnutí týmu, ne Claudova.
- Structured output (`output_config.format` JSON schema), prompt caching systémového promptu (1h TTL).
- Hromadně přes Message Batches API (50 % ceny), viz `llm.batch_request`.
- Lokální varianta (data neopustí nemocnici): `KMZ_LLM_PROVIDER=ollama`.

## 6. r.u.ch
> TODO (Matyáš): doplnit, co přesně je „r.u.ch“ a jak ho používat (odkaz, instalace, příkazy). Dokud tu nic není,
> řiď se tímto souborem.

## 7. Dokumenty
`docs/00_ZADANI.md` (kritéria poroty!) · `01_RESERSE.md` (vítězové, ONTRA) · `02_STRATEGIE.md` · `03_TYM_4_CLAUDE.md` ·
`04_DATA.md` · `05_CDC_PRAVIDLA.md` · `06_FHIR.md` · `07_PREZENTACE.md` · `08_HARMONOGRAM.md` · `09_ZMENA_30MIN.md` ·
`10_SKILLS.md` · `11_OTAZKY_MENTOR.md` · `12_ON_PREMISE.md` · `STATUS.md`

## 8. Skills, které používej
Viz `docs/10_SKILLS.md`. Hlavně: `claude-api` (LLM kód), `frontend-design` + `uxkin:no-ui-slop` (UI),
`dataviz` (grafy a matice), `anthropic-skills:pptx` (prezentace), `code-review` (před velkým pushem),
`securitymaxxing:llm` (prompt injection v klinickém textu), `eu-ai-governance:classify-ai-risk` (slide o AI Act).
