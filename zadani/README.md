# Dílčí zadání – kdo dělá co a jak

Každé zadání je samostatné: dá se zkopírovat do nového Claude účtu (startovní prompt je nahoře v souboru).
Master dokument: [`../ZADANI.md`](../ZADANI.md) · úkoly: [`../TASKS.md`](../TASKS.md) + **GitHub Issues** · pravidla: [`../AGENTS.md`](../AGENTS.md).

| Zadání | Kdo | R.U.Ch. jméno | Oblast (`--area`) |
|---|---|---|---|
| [A – Model a evaluace](A_MODEL.md) | Claude #1 | `A-Model` | `backend/kmz/llm.py backend/kmz/ensemble.py backend/kmz/evaluate.py backend/prompts/ results/` |
| [B – Klinická logika](B_KLINICKA_LOGIKA.md) | Claude #2 | `B-Klinika` | `config/ backend/kmz/rules.py backend/kmz/signals.py backend/kmz/fhir.py backend/kmz/parser.py backend/kmz/textutil.py backend/kmz/interop.py backend/tests/` |
| [C – Backend, RPi, provoz](C_BACKEND_RPI.md) | Claude #3 | `C-Backend` | `backend/kmz/api.py backend/kmz/service.py backend/kmz/store.py backend/kmz/cli.py deploy/ scripts/ RASPBERRY_PI.md` |
| [D – Web a UX](D_WEB_UX.md) | Claude #4 | `D-Web` | `web/` |
| [E – Pitch, prezentace, video](E_PITCH.md) | Claude #4 + lidé | `D-Web` (nebo `E-Pitch`) | `presentation/ docs/07_PREZENTACE.md` |
| [F – Integrace s MDTcore](F_INTEGRACE_MDTCORE.md) | B + C | `B-Klinika` / `C-Backend` | `docs/14_INTEROP_MDTCORE.md` (+ jejich oblasti) |
| [G – Raspberry Pi (runner)](G_RASPBERRY_PI.md) | Claude na RPi | `G-RPi` | nic v gitu (RPi je jen runner) |
| [H – Úkoly pro lidi](H_LIDE.md) | Matyáš + tým | člověk = `@human` | – |

## Společný pracovní cyklus (všichni agenti)
```bash
git pull --rebase --autostash                                   # 1. aktuální main
node .ruch/ruch.mjs in                                          # 2. R.U.Ch.: co je nového
gh issue list --label role:A --state open                       # 3. moje úkoly (role:A|B|C|D|E|F|G|H)
gh issue edit <N> --add-assignee @me --add-label status:doing   # 4. vezmu si úkol
node .ruch/ruch.mjs claim <soubor> --why "KMZ-0xx"              # 5. zamknu soubory, které měním
# … práce, testy …
./scripts/sync.sh "[A] KMZ-010: popis (closes #N)"              # 6. push na main (issue se zavře)
node .ruch/ruch.mjs release && node .ruch/ruch.mjs task <id> review   # 7. uvolnit, poslat na review
```
Potřebuješ něco v cizí oblasti → `node .ruch/ruch.mjs request <Jméno> "co" "detail"` (+ odkaz na issue), **needituj sám**.
