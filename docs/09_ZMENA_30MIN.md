# „Uprostřed hackathonu přijde klinik se změnou. Máte 30 minut.“ – playbook

Cíl: ukázat, že umíme iterovat. Většina změn = **YAML**, ne kód. Vede **B**, A/C/D pomáhají a nic jiného nepushují.

## Postup
1. **0–3 min:** zapsat zadání změny doslova do `docs/STATUS.md`. `./scripts/backup.sh` (záloha před změnou).
2. **3–8 min:** zařadit typ změny (tabulka níže), rozdělit práci.
3. **8–22 min:** implementace + test (`pytest -q`, `python -m kmz.cli silver`, `git diff --stat data/processed/`).
4. **22–27 min:** `./scripts/sync.sh "[B] změna: …"`, RPi se do 2 min sám aktualizuje (nebo `PUT /config/rules`).
   `python -m kmz.cli export-web` pro demo data, D ověří UI.
5. **27–30 min:** ukázat klinikovi: před/po (kolik případů změnilo stupeň, příklad s citací).

## Pravděpodobné změny a kde je udělat
| Změna | Kde | Čas |
|---|---|---|
| „X má být jiný stupeň“ (např. biochemický únik = I) | `config/cdc_rules.yaml` → `catalog[].grade` | 2 min |
| „Tohle není komplikace“ (např. subfebrilie) | `grade: "0"` nebo `exclusions` | 2 min |
| Nová komplikace / zkratka | `catalog` (pattern bez diakritiky, lowercase) + test | 5 min |
| Nový typ zásahu (např. „VAC systém“ = IIIb?) | `interventions.*.patterns` | 3 min |
| Sledovat jen do D+30 / jen do propuštění | `rules.py` (`report_events`/`_postop_docs`: filtr `day <= N`) | 10 min |
| Readmise do 30 dní započítat | `parser.py` (INP.HospZprava s DTPrijeti > propuštění) + `rules.between_lines` | 20 min |
| Nový alert / jiný práh | `config/signals.yaml` (`alert_threshold`, váhy, nový signál) | 3 min |
| Vypnout alerty | `config/signals.yaml: enabled: false` | 1 min |
| Jiná škála (např. jen „závažná ≥ IIIa ano/ne“) | `cdc.py` + UI badge (D) | 15 min |
| Nový sloupec ve frontě / jiné řazení | `service.list_cases` (C) + `web/app/page.tsx` (D) | 10 min |
| Jiný formát vstupu (nové XML) | `parser.py` (B) + `/cases/upload` | 20+ min |
| Export pro registr (CSV/REDCap) | `api.py` nový endpoint (C) z `predictions` | 10 min |
