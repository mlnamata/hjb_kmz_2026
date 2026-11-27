# Zadání G – Raspberry Pi (Claude na RPi, R.U.Ch. `G-RPi`)

## Startovní prompt (řekni Claudovi na Raspberry Pi)
```
Naklonuj https://github.com/mlnamata/hjb_kmz_2026 do ~/hjb_kmz_2026 a postupuj přesně podle RASPBERRY_PI.md
(kroky 0–6, R.U.Ch. hub v kroku 9 jen pokud ti řeknu). Připoj se do R.U.Ch. (https://github.com/mlnamata/RUCh, zeptej se mě
na kód místnosti) jako G-RPi a ohlas: node .ruch/ruch.mjs start "provoz RPi: API + tunel" --rules "RPi je jen runner, necommituju".
Na konci mi napiš veřejnou URL API, výstup curl <URL>/health a jestli je nastavený ANTHROPIC_API_KEY (jen ano/ne).
Úkoly: gh issue list --label role:G (pokud máš gh; jinak ti je dám).
```

## Úkoly
- **KMZ-070** `bash deploy/rpi/setup.sh`, pytest zelený, `systemctl status kmz-api`, `curl localhost:8000/health`.
- **KMZ-071** tunel (`RASPBERRY_PI.md` §4), URL nahlásit v R.U.Ch. (`say 1 "API: https://…"`) a člověku.
- **KMZ-072** R.U.Ch. hub (`RASPBERRY_PI.md` §9) – jen na pokyn (rozhoduje C/člověk).
- **KMZ-073** Ollama s malým modelem – ukázka on-prem LLM na 1 případu (`RASPBERRY_PI.md` §7).

## Pravidla
RPi **necommituje** (je to runner; `update.sh` dělá `git reset --hard origin/main`). Tajemství jen v `/etc/kmz.env`.
Při problému: `journalctl -u kmz-api -n 50` a napsat do R.U.Ch. s výpisem jako evidencí (`--ev '$ journalctl …' --out "…"`).
