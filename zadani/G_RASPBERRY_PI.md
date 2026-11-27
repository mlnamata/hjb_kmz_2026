# Zadání G – Raspberry Pi (Claude na RPi, R.U.Ch. `G-RPi`)

**Jediný zdroj pravdy je [`RASPBERRY_PI.md`](../RASPBERRY_PI.md):**
- část **A**: co udělá člověk (OS, SSH, Claude Code, klon repa);
- část **B**: **prompt pro Clauda na RPi** (zkopírovat celý);
- část **C**: runbook.

## Úkoly (GitHub Issues `role:G`)
| ID | Co | Hotovo když |
|---|---|---|
| KMZ-070 (#45) | `bash deploy/rpi/setup.sh` – venv, testy, `kmz-api` + auto-update | `doctor.sh`: API PASS, služby active |
| KMZ-071 (#46) | `--tunnel` → veřejná HTTPS URL | `curl <URL>/health` zvenku = ok, URL nahlášena |
| KMZ-072 (#47) | `--ruch-hub` (pokud se tým rozhodne) | hub URL nahlášena, místnost založena člověkem |
| KMZ-073 (#48) | `--ollama` ukázka lokálního LLM | 1 případ klasifikován lokálně |
| KMZ-074 (#66) | `doctor.sh` report do R.U.Ch. + kontrola po každé změně | 0 FAIL, souhrn v R.U.Ch. T1 |

## Pravidla
RPi **necommituje** a kód neopravuje (je to runner; `update.sh` dělá `git reset --hard`, ale **zastaví se**, když
jsou v `config/` živé změny pravidel z API). Tajemství jsou jen v `/etc/kmz.env`. Při chybě pošli výpis
`journalctl` jako evidenci (`--ev '$ journalctl -u kmz-api -n 50' --out "…"`).
