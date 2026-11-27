# Zadání A – Model a evaluace (Claude #1, R.U.Ch. `A-Model`)

## Startovní prompt (zkopíruj do Claude)
```
Jsi A-Model v týmu PULZ (Hack jak Brno 2026, výzva „Komplikace mezi řádky“). Repo: https://github.com/mlnamata/hjb_kmz_2026
(pushujeme přímo na main přes ./scripts/sync.sh). Koordinace: R.U.Ch. (https://github.com/mlnamata/RUCh) – stáhni klienta,
zeptej se mě na kód místnosti, pak: node .ruch/ruch.mjs start "<plán>" --area "backend/kmz/llm.py backend/kmz/ensemble.py
backend/kmz/evaluate.py backend/prompts/ results/" --rules "výstup LLM vždy jen JSON se schématem; citace se ověřují".
Úkoly bereš z GitHub Issues: gh issue list --label role:A. Přečti AGENTS.md, ZADANI.md, zadani/A_MODEL.md, docs/11_OTAZKY_MENTOR.md,
docs/12_ON_PREMISE.md. Před psaním LLM kódu použij skill claude-api.
```

## Proč to děláš (jak to boduje)
Zadavatelka: „cílem není překonat procenta“, ale **důvěryhodnost** a **on-premise s lokálním LLM**. Tvoje čísla jsou
**důkaz**, že návrhy sedí s expertem (slide „Čísla“), a tvoje lokální LLM je důkaz, že to poběží ve FNB bez cloudu.
Pravidla (B) rozhodují stupeň; LLM **čte, strukturovaně extrahuje a cituje** a je druhý názor (ensemble).

## Oblast a hranice
- Vlastníš: `backend/kmz/llm.py`, `ensemble.py`, `evaluate.py`, `backend/prompts/`, `results/`, `data/processed/predictions_*.jsonl`.
- Pravidla CDC jsou B (`config/cdc_rules.yaml`). Chyby pravidel řeš přes `request B-Klinika`, needituj YAML sám.
- Nové endpointy dělá C (`request C-Backend`). Kontrakt (`schemas.py` ↔ `web/lib/types.ts`) měň jen po ohlášení v R.U.Ch.

## Úkoly
### KMZ-010 Eval pravidel na plných labelech (MUST, závisí na KMZ-080)
**Jak:**
1. `data/labels.csv` (formát FN Brno, středník; loader to umí). Když chybí → `ask human "kde je labels.csv?"`.
2. `cd backend && python -m kmz.cli predict --method rules && python -m kmz.cli eval --labels ../data/labels.csv --json ../results/eval_rules.json`
3. Matice záměn jako obrázek (skill `dataviz`, matplotlib) → `results/confusion_rules.png`.
4. `results/eval_rules.md`: n, accuracy, macro-F1, within-one, per-class P/R/F1, coverage, **seznam chyb**.
**DoD:** soubory v `results/`, čísla v `docs/STATUS.md` (sekce A) a v `ZADANI.md` §10.

### KMZ-011 Analýza chyb (MUST)
Pro každou chybu: `python -m kmz.cli show SYN-XXXX`, porovnej s `dindo_clavien_raw` v labelech.
Kategorie: (a) chybí v katalogu, (b) špatný stupeň v katalogu, (c) chyba parseru/negace, (d) label je sporný.
Pro (a)–(c) `request B-Klinika "KMZ-020: …" "<case, label, náš stupeň, citace>"` s `--ev`. (d) → `ask human`.

### KMZ-012 Lokální LLM přes Ollama (MUST)
**Jak:**
1. Na stroji s GPU / Apple Silicon: `ollama pull qwen2.5:7b` (nebo `qwen3:8b`, `llama3.1:8b`; zkus 2 modely).
2. `KMZ_LLM_PROVIDER=ollama OLLAMA_MODEL=qwen2.5:7b python -m kmz.cli predict --method llm --limit 30 --out ../results/pred_llm_local.jsonl`
   (pro výběr 30 pestrých případů: každý stupeň aspoň 3×; skript `results/pick30.py`).
3. Měř: latence/případ, % validních JSON, % **ověřených citací** (`Evidence.verified`), acc vs labely, shoda s pravidly.
4. Laď prompt (`llm.py: SYSTEM_PROMPT`, pasti IIIa/IIIb, IVa/IVb, monitorace JIP). Few-shot příklady dej do `backend/prompts/fewshot.md`.
**DoD:** `results/llm_local.md` + doporučený model a HW do `docs/12_ON_PREMISE.md` §2 (`request C-Backend`, je to jeho soubor).

### KMZ-013 Referenční Claude API (SHOULD)
`KMZ_LLM_PROVIDER=anthropic` (default model `claude-opus-5-5`, klíč jen v `.env`). Stejných 30 případů. Tabulka:
pravidla vs lokální LLM vs Claude vs ensemble → `results/compare.md`. Hromadně přes Message Batches (`llm.batch_request`).

### KMZ-014 Shrnutí hospitalizace v 5 větách s citacemi (SHOULD)
Funkce `summarize(case) -> {sentences: [{text, citations: [evidence_id]}]}` v `llm.py`; každá věta ≥ 1 citace,
citace ověřit `verify_quote`. Neověřené věty zahodit. Endpoint `GET /cases/{id}/summary` udělá C (`request C-Backend`).
Předpočítat pro demo případy → `web/public/demo/summary/<id>.json` (`request D-Web`, je to web).

### KMZ-015 Robustnost: jiný obor/styl (SHOULD)
20 krátkých syntetických hospitalizací **bez šablonových frází** (cholecystektomie, hemikolektomie, kýla, TEP kyčle…),
ke každé ručně stupeň + zdůvodnění → `results/robustness_cases/*.txt` + `labels.csv`. Spusť přes `POST /analyze/text`
nebo přímo `rules.classify` a LLM. **DoD:** `results/robustness.md` (pravidla/LLM/ensemble) + 3 nejčastější chyby → B.

### KMZ-016 Ensemble všech 500 (SHOULD) → `data/processed/predictions_ensemble.jsonl` (API ho načte s `KMZ_METHOD=ensemble`).
### KMZ-017 Q&A nad případem (COULD) – odpověď jen s ověřenými citacemi, jinak „v dokumentaci nenalezeno“.
### KMZ-018 Prompt injection (SHOULD) – skill `securitymaxxing:llm`; 3 útoky vložené do dekurzu; výsledek a obrana v `results/security_llm.md`.

## Nesmíš
- Hardcodovat model ID (jen env `KMZ_LLM_MODEL`, `OLLAMA_MODEL`). Commitovat klíče. Měnit `config/` (B).
- Prezentovat silver labely jako expertní. Tvrdit číslo bez souboru v `results/` (R.U.Ch. evidence `--ev results/…`).
