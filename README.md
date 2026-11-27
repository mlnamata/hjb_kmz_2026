# Komplikace mezi řádky – Hack jak Brno 2026 (výzva č. 4, FN Brno)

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
- **[CLAUDE.md](CLAUDE.md)** – pravidla pro všechny Claude instance (git na main, vlastnictví souborů, kvalita)
- **[docs/03_TYM_4_CLAUDE.md](docs/03_TYM_4_CLAUDE.md)** – role A/B/C/D + startovní prompty
- **[docs/STATUS.md](docs/STATUS.md)** – kdo na čem dělá
- **[RASPBERRY_PI.md](RASPBERRY_PI.md)** – nasazení backendu
- **[docs/02_STRATEGIE.md](docs/02_STRATEGIE.md)** – jak vyhrát
- **[docs/11_OTAZKY_MENTOR.md](docs/11_OTAZKY_MENTOR.md)** – otázky + odpovědi klinika
