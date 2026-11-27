# RASPBERRY_PI.md – Raspberry Pi jako server PULZ (API + volitelně R.U.Ch. hub)

RPi je **runner**: běží na něm backend (FastAPI na portu 8000), který volá web na Vercelu přes veřejnou HTTPS URL
(Cloudflare tunel). Kód se na RPi **nevyvíjí**. Každé 2 minuty se sám aktualizuje z `origin/main`, před restartem
pustí testy a při rozbitém `main` zůstane na poslední funkční verzi. Všechny kroky instalace jsou ověřené
(`setup.sh` a `doctor.sh` v čistém klonu, `update.sh` v sandboxu včetně rollbacku a ochrany živých změn pravidel).

---

## A. Pro člověka – příprava RPi a spuštění Clauda (cca 15 min)
1. **Hardware:** Raspberry Pi 4/5 (doporučeno 8 GB, stačí 4 GB), microSD ≥ 32 GB, originální zdroj, chlazení, Wi-Fi nebo kabel.
2. **Systém:** v [Raspberry Pi Imager](https://www.raspberrypi.com/software/) zvol **Raspberry Pi OS (64-bit), Bookworm**.
   V nastavení (⚙) vyplň hostname `pulz`, uživatele a heslo, Wi-Fi a **zapni SSH**. Nahraj na kartu a nabootuj.
3. **Připoj se:** `ssh <uživatel>@pulz.local`
4. **Nainstaluj git a Claude Code:**
   ```bash
   sudo apt-get update && sudo apt-get install -y git curl
   curl -fsSL https://claude.ai/install.sh | bash      # nebo: npm install -g @anthropic-ai/claude-code (Node 18+)
   exec $SHELL -l
   ```
5. **Repo a Claude:**
   ```bash
   git clone https://github.com/mlnamata/hjb_kmz_2026.git ~/hjb_kmz_2026 && cd ~/hjb_kmz_2026
   claude                                              # při prvním spuštění se přihlas
   ```
6. **Vlož Claudovi prompt z části B.** Během práce po tobě může chtít:
   - **sudo heslo:** na Raspberry Pi OS má první uživatel obvykle sudo bez hesla. Pokud se ptá na heslo, spusť
     `bash deploy/rpi/setup.sh --tunnel` sám v terminálu a pak Claudovi napiš „hotovo, pokračuj kontrolou“;
   - **jestli má RPi hostit i R.U.Ch. hub** (doporučeno na hackathon, viz `docs/13_RUCH.md`);
   - **kód R.U.Ch. místnosti** (dej mu ho; do gitu ani do issue nikdy);
   - **API klíč** (volitelný): **nepiš ho do chatu**, doplň ho sám přes `nano /etc/kmz.env` (řádek `ANTHROPIC_API_KEY=`).
7. Claude ti na konci nahlásí **veřejnou URL API** a výsledek `doctor.sh`. URL nastav ve Vercelu
   (`NEXT_PUBLIC_API_URL`, Redeploy) nebo ve webu přes ⚙. Zapiš ji do `docs/STATUS.md`.

---

## B. Prompt pro Claude na Raspberry Pi (zkopíruj celé)
```
Jsi G-RPi v týmu PULZ (Hack jak Brno 2026, výzva „Komplikace mezi řádky“). Jsi na Raspberry Pi v ~/hjb_kmz_2026.
Tvůj úkol: připravit RPi k provozu jako server API (a případně R.U.Ch. hubu) a nahlásit výsledek. Postupuj přesně:

1) Přečti RASPBERRY_PI.md (části B a C) a AGENTS.md §8. Ověř: uname -m (čekám aarch64), python3 --version (≥ 3.11),
   df -h ~ (≥ 2 GB volno), ping na internet. Kdyby něco nesedělo, zastav se a řekni mi to.
2) Zeptej se mě: „Má RPi hostit i R.U.Ch. hub?“ Podle odpovědi spusť
   bash deploy/rpi/setup.sh --tunnel            (jen API)
   bash deploy/rpi/setup.sh --tunnel --ruch-hub  (API + hub)
   Když sudo chce heslo, nezkoušej ho obcházet: požádej mě, ať příkaz spustím sám, a pak pokračuj bodem 3.
3) Spusť bash deploy/rpi/doctor.sh. Cíl: 0 FAIL. Každý FAIL oprav podle hlášky (journalctl -u <služba> -n 50,
   systemctl status <služba>). První start API trvá 1–3 min, než prohlásíš chybu, počkej.
   Kód aplikace NEOPRAVUJ (RPi je runner). Když je chyba v kódu, popiš ji a pošli mi výpis.
4) Nahlas mi: veřejnou URL API (~/kmz_tunnel_url.txt), případně URL hubu (~/ruch_hub_url.txt),
   výstup curl <URL>/health, souhrnný řádek doctor.sh a jestli je v /etc/kmz.env ANTHROPIC_API_KEY (jen ano/ne,
   nikdy hodnotu). API klíč nikdy nevypisuj ani nečti nahlas.
5) R.U.Ch.: ./scripts/ruch_setup.sh, zeptej se mě na kód místnosti (a URL hubu), pak
   node .ruch/ruch.mjs join <KOD> --name G-RPi --hub <URL hubu>
   node .ruch/ruch.mjs start "provoz RPi: API + tunel" --rules "RPi je runner, necommituju, kód neměním"
   node .ruch/ruch.mjs say 1 "API: <URL> | doctor: <souhrn>"
6) Pravidla: na RPi nic necommituj ani nepushuj. Tajemství (/etc/kmz.env, .ruch/, kód místnosti) nikam nevypisuj.
   Pokud někdo změní pravidla přes PUT /config (30min změna), auto-update se pozastaví, dokud změnu necommitne
   tým. Upozorni na to v R.U.Ch. (doctor.sh to hlásí jako WARN).
7) Na konci session: node .ruch/ruch.mjs end "RPi v provozu: <URL>" a zůstaň připravený na „spusť doctor.sh“.
```

---

## C. Runbook (provoz)

### C1. Co dělá `deploy/rpi/setup.sh` (idempotentní, jde pouštět opakovaně)
| Krok | Co | Ověřeno |
|---|---|---|
| 0 | předletová kontrola: architektura, internet, místo | ✅ |
| 1 | apt: python3, venv, git, curl, sqlite3 | ✅ |
| 2 | `uv` (fallback pip) → `backend/.venv` + `pip install -e .[dev]` | ✅ |
| 3 | `pytest -q -x` (main musí být zelený) | ✅ 24 passed |
| 4 | `/etc/kmz.env` z `.env.example` (chmod 600, mimo git) | ✅ |
| 5 | systemd: `kmz-api.service` + `kmz-update.timer` (2 min), sudoers jen pro restart API; bez systemd → nohup | ✅ (nohup cesta, jednotky `systemd-analyze verify` OK) |
| 6 | volby `--tunnel` (cloudflared + `kmz-tunnel.service`), `--ruch-hub` (Node 22 + `ruch-hub` + `ruch-tunnel`), `--ollama` | ✅ skript tunelu (zachycení URL) |
| 7 | `doctor.sh` – kontrola provozu | ✅ 12 PASS / 0 FAIL |

### C2. Služby a soubory
| Služba / soubor | Účel |
|---|---|
| `kmz-api.service` | uvicorn `kmz.api:app` na :8000, env z `/etc/kmz.env`, Restart=always |
| `kmz-update.timer` → `kmz-update.service` → `deploy/rpi/update.sh` | každé 2 min `origin/main` → testy → restart; při FAIL rollback; při živé změně `config/` pauza |
| `kmz-tunnel.service` → `deploy/rpi/tunnel_service.sh 8000 ~/kmz_tunnel_url.txt` | veřejná URL API (Cloudflare quick tunnel; po restartu tunelu nová URL) |
| `ruch-hub.service` (+ `ruch-tunnel.service` → `~/ruch_hub_url.txt`) | R.U.Ch. hub (`npx -y github:mlnamata/RUCh`, DB `~/.ruch/hub.db`, zálohy `~/.ruch/backups`) |
| `/etc/kmz.env` | konfigurace + tajemství (API klíč); **bez komentářů na řádku s hodnotou** (systemd je nepodporuje) |
| `data/kmz.sqlite` | revize lékařů (audit) – v `.gitignore`, auto-update ji nesmaže |

### C3. Běžné operace
| Situace | Příkaz |
|---|---|
| Kontrola všeho | `bash deploy/rpi/doctor.sh` |
| Update hned | `bash deploy/rpi/update.sh` |
| Restart API | `sudo systemctl restart kmz-api` |
| Logy API / update / tunel | `journalctl -u kmz-api -f` · `journalctl -u kmz-update -n 20` · `journalctl -u kmz-tunnel -n 30` |
| Veřejná URL | `cat ~/kmz_tunnel_url.txt` |
| Revize lékařů | `sqlite3 data/kmz.sqlite 'select ts,case_id,action,grade,reason from audit order by id desc limit 10'` |
| Záloha DB | `cp data/kmz.sqlite ~/kmz_backup_$(date +%H%M).sqlite` |
| Stabilní URL místo quick tunelu | Tailscale Funnel: `curl -fsSL https://tailscale.com/install.sh \| sh && sudo tailscale up && sudo tailscale funnel --bg 8000` |

### C4. „30min změna od klinika“ na živém RPi
1. Změna přes web/API (`PUT /config/rules`) platí okamžitě. `update.sh` ji **nepřepíše**: když se lokální
   `config/` liší od `origin/main`, auto-update se pozastaví (`doctor.sh` hlásí WARN).
2. Tým (B) commitne stejnou změnu do `main` (`config/cdc_rules.yaml`). Pak se auto-update sám obnoví.
3. Alternativa: změnu udělat rovnou v gitu (`./scripts/sync.sh`) a RPi si ji do 2 minut stáhne.

### C5. Volitelně: lokální LLM (ukázka „data neopustí nemocnici“)
`bash deploy/rpi/setup.sh --ollama` (model `qwen2.5:3b`; RPi zvládne jen pár tokenů/s, takže je to ukázka na 1 případu, ne na 500).
Pro skutečné on-prem nasazení viz `docs/12_ON_PREMISE.md` (GPU server + vLLM).

### C6. Troubleshooting
- **API neodpovídá:** první start trvá 1–3 min (500 případů). Pak `journalctl -u kmz-api -n 50`.
- **doctor: „repo ≠ origin/main“:** buď je pauza kvůli živé změně `config/` (C4), nebo nový `main` neprošel testy
  (`journalctl -u kmz-update -n 20`, `/tmp/kmz-update-tests.log`) a RPi zůstává na funkční verzi. Ozvi se týmu.
- **Tunel nemá URL:** `journalctl -u kmz-tunnel -n 30`; Wi-Fi na hackathonu může blokovat. Pak zkus Tailscale (C3) nebo hotspot z telefonu.
- **Málo paměti / pomalé:** `free -h`, `htop`; cache predikcí řeší úkol KMZ-031 (#19).
