# PULZ – Komplikace mezi řádky · Hack jak Brno 2026 (výzva č. 4, FN Brno)

**AI asistent, který z hospitalizační dokumentace navrhne stupeň pooperační komplikace podle Clavien–Dindo,
ukáže důkaz v textu a míru jistoty, nechá lékaře jedním klikem potvrdit nebo opravit stupeň a varuje dřív,
než komplikaci někdo zapíše.** Je to podpůrný nástroj, ne diagnostika.

| | |
|---|---|
| Vstup | XML export hospitalizace (přijímací zpráva, dekurzy, op. protokoly, RTG/CT, laboratoř, propouštěcí zpráva) |
| Výstup | CDC stupeň (0–V) + seznam komplikací + **citace** + jistota/alternativy + CCI + alerty s předstihem + **FHIR R4 Bundle** |
| Metoda | neuro-symbolická: LLM čte a cituje, pravidla (YAML) rozhodují → vysvětlitelné, auditovatelné, změna za 30 min |
| Human-in-the-loop | fronta podle nejistoty, potvrdit / opravit (s důvodem) / nejasné, audit log, zpětná vazba |
| Běh | API na Raspberry Pi (FastAPI) · web na Vercelu (Next.js) · funguje i offline (pravidla) |

## Rychlý start
```bash
cd backend && uv venv && . .venv/bin/activate && uv pip install -e ".[dev]"
pytest -q
python -m kmz.cli show SYN-0391          # rozbor jednoho případu s důkazy
uvicorn kmz.api:app --port 8000          # API → http://localhost:8000/docs
cd ../web && npm i && NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

## Struktura
```
backend/kmz/      parser, rules (CDC), llm (Claude), ensemble, signals (early warning), fhir, api, store (audit)
config/           cdc_rules.yaml (katalog komplikací + detektory zásahů), signals.yaml (alerty, rizika)
data/raw/         syntetický dataset od FN Brno (500 případů, XML)
data/challenge/   zadání výzvy (PDF, PPTX)
data/processed/   predikce, silver labely
web/              Next.js dashboard (Vercel)
deploy/rpi/       Raspberry Pi: systemd, auto-update z main, tunel
docs/             strategie, rešerše, tým, data, pravidla, FHIR, prezentace, harmonogram
```

## Pro tým
- **[ZADANI.md](ZADANI.md)** – master zadání řešení (co, proč to vyhraje, matice splnění zadání, kritéria poroty)
- **[zadani/](zadani/README.md)** – dílčí zadání A–H se startovními prompty · **[TASKS.md](TASKS.md)** + GitHub Issues (`gh issue list --label role:X`)
- **[AGENTS.md](AGENTS.md)** – pravidla pro všechny agenty (CLAUDE.md ho importuje): **R.U.Ch. a `gh` povinně**, push na main
- **[docs/13_RUCH.md](docs/13_RUCH.md)** – koordinace agentů přes [R.U.Ch.](https://github.com/mlnamata/RUCh)
- **[docs/14_INTEROP_MDTCORE.md](docs/14_INTEROP_MDTCORE.md)** – kompatibilita s [MDTcore](https://github.com/Plokar/Rakhaton2026) (FHIR/IRIS, Evidence ID, kontrakt `kmz-mdtcore/1`)
- **[docs/18_PREHLED_V_BODECH.md](docs/18_PREHLED_V_BODECH.md)** – co musíme mít a jak to funguje (v bodech)
- **[docs/19_OVERENI.md](docs/19_OVERENI.md)** – co je ověřené spuštěním a co ne
- **[docs/03_TYM_4_CLAUDE.md](docs/03_TYM_4_CLAUDE.md)** – kdo je kdo
- **[docs/STATUS.md](docs/STATUS.md)** – kdo na čem dělá
- **[RASPBERRY_PI.md](RASPBERRY_PI.md)** – Raspberry Pi: A = co udělá člověk, **B = prompt pro Clauda na RPi**, C = runbook
- **[docs/02_STRATEGIE.md](docs/02_STRATEGIE.md)** – jak vyhrát
- **[docs/11_OTAZKY_MENTOR.md](docs/11_OTAZKY_MENTOR.md)** – otázky + odpovědi klinika
