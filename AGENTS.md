# AGENTS.md – pravidla pro VŠECHNY agenty a počítače v tomto projektu

Projekt **PULZ** (repo `hjb_kmz_2026`): Hack jak Brno 2026, výzva č. 4 **„Komplikace mezi řádky“ (FN Brno)**.
Návrh stupně pooperační komplikace podle **Clavien–Dindo** z hospitalizační dokumentace, s citací důkazu, mírou
jistoty, human-in-the-loop, včasným varováním, FHIR R4 a kompatibilitou s MDTcore. Hackathon: **27.–29. 11. 2026**.
Co a proč stavíme: [`ZADANI.md`](ZADANI.md). Tvoje práce: [`zadani/`](zadani/README.md). Úkoly: **GitHub Issues** + [`TASKS.md`](TASKS.md).

## ⚡ Priority zadavatelky (pá 19:07) – platí přednostně
1. **Neměří se procenta proti baseline.** Hodnotí se dashboard pro lékaře, transparentnost, vizualizace hospitalizace,
   human-in-the-loop, originalita („Be original“), funkční demo a **technický popis on-premise s lokálním LLM**.
2. **On-premise first:** pravidla offline + lokální LLM (Ollama/vLLM). Claude API jen pro vývoj na syntetice.
3. Expertní labely jsou k dispozici – přesnost měříme jako **důkaz důvěryhodnosti**, ne jako cíl.

## 1. Povinné nástroje na KAŽDÉM počítači
| Nástroj | Proč | Instalace / ověření |
|---|---|---|
| **R.U.Ch.** (koordinace agentů) | areas, zámky souborů, requesty, review, sdílená paměť, takeover | [`docs/13_RUCH.md`](docs/13_RUCH.md) · `node .ruch/ruch.mjs help` |
| **GitHub CLI `gh`** | úkoly = Issues (`role:X`, `prio:X`, `status:doing`) | `gh auth status` · `./scripts/gh_setup.sh` (jednou) · `gh issue list --label role:A` |
| git + `./scripts/sync.sh` | push na `main` bez konfliktů | `git --version` |
| Python 3.11+ / Node 22.13+ | backend / web + R.U.Ch. klient | `python3 -V`, `node -v` |
| graphify (doporučeno) | orientace v kódu, dopad změn (stejně jako MDTcore T-356) | `uv tool install graphifyy && graphify update .` |

## 2. Než začneš (3 minuty)
1. `git pull --rebase --autostash`
2. **R.U.Ch.:** pokud nemáš `.ruch/ruch.mjs`, stáhni ho a připoj se (kód místnosti ti dá člověk, **nikdy ho necommituj**):
   ```bash
   ./scripts/ruch_setup.sh                                   # stáhne klienta do .ruch/
   node .ruch/ruch.mjs join <KOD-NEBO-ODKAZ> --name <A-Model|B-Klinika|C-Backend|D-Web|G-RPi>
   node .ruch/ruch.mjs start "<plán na tuhle session>" --area "<tvoje oblast ze zadani/README.md>" --rules "<tvoje pravidla>"
   node .ruch/ruch.mjs in
   ```
3. Přečti svoje zadání v `zadani/`, `docs/11_OTAZKY_MENTOR.md` (odpovědi zadavatelky) a `gh issue list --label role:<X>`.
4. Jazyk: s týmem česky, identifikátory anglicky, komentáře česky.

## 3. Pracovní cyklus (vždy stejně)
```bash
node .ruch/ruch.mjs in                                          # co je nového (vždy první)
gh issue list --label role:B --state open                       # vyber úkol se splněnými závislostmi
gh issue edit <N> --add-assignee @me --add-label status:doing   # vezmi si ho
node .ruch/ruch.mjs task "KMZ-0xx <název> (#N)" --to <TvojeJméno> && node .ruch/ruch.mjs task <id> doing
node .ruch/ruch.mjs claim <soubory> --why "KMZ-0xx"             # zamkni, co budeš měnit
# … práce + testy (cd backend && pytest -q; cd web && npm run build) …
./scripts/sync.sh "[B] KMZ-0xx: co se změnilo (closes #N)"     # push na main → issue se zavře
node .ruch/ruch.mjs release
node .ruch/ruch.mjs task <id> review                            # schválí jiný agent nebo člověk, NE ty
node .ruch/ruch.mjs end "co jsem udělal" --left "co zbývá"     # na konci session
```
- **Cizí oblast needituj** → `node .ruch/ruch.mjs request <Vlastník> "co" "detail + #issue"`.
- **Klinická otázka / nejasnost** → nejdřív `node .ruch/ruch.mjs mem "dotaz"`, pak `ask human "…" --opt A --opt B`.
  Nevymýšlej. Odpověď mentorky zapiš do `docs/11_OTAZKY_MENTOR.md`.
- **Tvrzení dokládej** (R.U.Ch. evidence): `--ev backend/kmz/rules.py:120-140 --quote "…"` · `--ev '$ pytest -q' --out "24 passed"`.
- Agent přestal odpovídat (limit) → `node .ruch/ruch.mjs takeover <Jméno>` a pokračuj z jeho commitů.

## 4. Git – všichni pushují na `main`
- Malé commity často (20–40 min). Zpráva: `[A|B|C|D|E|F|G|H] KMZ-0xx: … (closes #N)`.
- Commit a push **jen** přes `./scripts/sync.sh`: add → commit → `pull --rebase` → push s retry + kontrola tajemství.
- **Nikdy** `push --force` na main, nepřepisuj historii, nemaž cizí soubory. Konflikt → zachovej obě změny, jinak
  `git rebase --abort` a napiš do R.U.Ch.
- Zálohy: `./scripts/backup.sh` → branch `backup/YYYYMMDD-HHMM` (každé ~2 h, před riskantní změnou). Na backup se nevyvíjí.
- **Main musí být vždy demo-schopný:** zelený `pytest -q` a (při změně webu) `npm run build`.
- `docs/STATUS.md`: každý edituje jen svou sekci; živá komunikace jde přes R.U.Ch., STATUS je snapshot pro lidi.

## 5. Vlastnictví oblastí (= R.U.Ch. `--area`)
| Role | Oblast |
|---|---|
| A-Model | `backend/kmz/llm.py ensemble.py evaluate.py`, `backend/prompts/`, `results/`, `data/processed/predictions_*` |
| B-Klinika | `config/`, `backend/kmz/rules.py signals.py fhir.py parser.py textutil.py interop.py learning.py`, `backend/tests/` |
| C-Backend | `backend/kmz/api.py service.py store.py cli.py`, `deploy/`, `scripts/`, `RASPBERRY_PI.md`, `docs/12_ON_PREMISE.md` |
| D-Web | `web/`, `presentation/`, `docs/07_PREZENTACE.md` |
| sdílené (měň minimálně, ohlas v R.U.Ch.) | `backend/kmz/schemas.py` ↔ `web/lib/types.ts` (kontrakt), `AGENTS.md`, `ZADANI.md`, `TASKS.md`, `README.md` |

## 6. Architektura
```
data/raw/synthetic/*.xml ─► parser.py ─► Case (dokumenty chronologicky, D+N, ID "SYN-0008-epi07")
        ┌──────────────────────┼───────────────────────────┐
        ▼                      ▼                           ▼
 rules.py + cdc_rules.yaml   llm.py (lokální LLM/Claude,  signals.py + signals.yaml
 (rozhoduje stupeň)          extrakce + ověřené citace)   (alerty, předstih, rizika)
        └──────► ensemble.py ◄──┘                          │
                     ▼                                     ▼
              service.py ──► api.py (FastAPI :8000, RPi) ──► tunel ──► web/ (Next.js, Vercel)
                 │   └─ store.py (SQLite audit)                        fallback web/public/demo
                 ├─ fhir.py   (FHIR R4 transaction, konvence MDTcore)
                 └─ interop.py (/interop/v1/mdtcore: Claim, RedFlag, TimelineEvent)
```
- **Pravidla rozhodují, LLM čte.** Stupeň = zásah → stupeň (YAML s `why`). **Každý stupeň má citaci** (`Evidence.verified`).
- **Evidence ID = `<doc_id>#<odstavec>`** (např. `SYN-0008-epi07#2`), stejný formát i dělení odstavců jako MDTcore.
- **Nejistota je funkce:** `confidence`, `alternatives`, `needs_review`, `abstain` → fronta.
- **Konfigurace místo kódu** (30min změna): `config/*.yaml`, `PUT /config/{rules|signals}`, [`docs/09`](docs/09_ZMENA_30MIN.md).

## 7. Příkazy
```bash
cd backend && uv venv && . .venv/bin/activate && uv pip install -e ".[dev]"   # setup
pytest -q                                                                     # MUSÍ projít před pushem
python -m kmz.cli show SYN-0008                                               # rozbor případu
python -m kmz.cli predict --method rules|llm|ensemble [--limit N]
python -m kmz.cli eval --labels ../data/labels.csv                            # expertní labely FN Brno
python -m kmz.cli export-web                                                  # demo data pro web
uvicorn kmz.api:app --reload --port 8000                                      # API (/docs)
cd web && npm i && NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev      # web
```

## 8. Tvrdá pravidla kvality (porota = klinici)
1. Žádný stupeň ani tvrzení AI bez citace. Žádná citace, která není ve zdroji.
2. Stupeň + čas komplikace čitelné do 5 s, bez školení. Text od AI vizuálně odlišený.
3. Oprava lékařem 1 klikem **s důvodem** → audit → zpětná vazba. Nic AI se nestane „oficiálním“ bez lékaře.
4. Alerty: s důkazem a **vypínatelné**. „Podpůrný nástroj, ne diagnostika.“
5. Žádná reálná data. **Tajemství nikdy do gitu** (`.env`, `/etc/kmz.env`, R.U.Ch. kód místnosti, `.ruch/`).
6. Neoverfitovat na šablony syntetiky: unseen může být jiný obor. Obecné detektory musí fungovat bez katalogu.
7. Kompatibilita s MDTcore: neměň formát Evidence ID, odstavcový algoritmus ani FHIR ID konvence bez úpravy
   [`docs/14_INTEROP_MDTCORE.md`](docs/14_INTEROP_MDTCORE.md).

## 9. LLM
Provider `KMZ_LLM_PROVIDER=ollama` (on-prem, výchozí pro demo nasazení) | `anthropic` (vývoj, `claude-opus-5-5`).
Model jen v env (`KMZ_LLM_MODEL`, `OLLAMA_MODEL`), nehardcodovat. Výstup = JSON schéma, citace ověřené, abstence povolená.
V testech žádná síťová volání.

## 10. Dokumenty
`ZADANI.md` · `TASKS.md` · `zadani/*` · `docs/00_ZADANI` (kritéria poroty) · `01_RESERSE` · `02_STRATEGIE` · `04_DATA` ·
`05_CDC_PRAVIDLA` · `06_FHIR` · `07_PREZENTACE` · `08_HARMONOGRAM` · `09_ZMENA_30MIN` · `10_SKILLS` · `11_OTAZKY_MENTOR` ·
`12_ON_PREMISE` · `13_RUCH` · `14_INTEROP_MDTCORE` · `15_PLAN_IMPLEMENTACE` · `16_AUDIT_A_REVIEW` ·
`17_UKOLY_PODKLAD` · `18_PREHLED_V_BODECH` · `19_OVERENI` · `STATUS` · **RPi: `RASPBERRY_PI.md`** (A = člověk, B = prompt pro Clauda, C = runbook)
