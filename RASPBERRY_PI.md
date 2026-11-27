# RASPBERRY_PI.md – instrukce pro Claude běžícího na Raspberry Pi

> **Pro Clauda na RPi:** jsi „runner“ backendu. Na RPi se NEVYVÍJÍ. Kód přichází z `origin/main` (auto-update každé 2 min).
> Tvůj cíl: API běží 24/7, má veřejnou HTTPS URL, kterou volá web na Vercelu. Postupuj krok po kroku a každý krok ověř.
> Na konci nahlas uživateli: **veřejnou URL**, výstup `curl <URL>/health`, a jestli je nastavený ANTHROPIC_API_KEY (jen ano/ne, nikdy hodnotu).

## 0. Předpoklady
- Raspberry Pi 4/5 (doporučeno 8 GB), **64-bit** Raspberry Pi OS (Bookworm) nebo Ubuntu, internet (stačí odchozí – tunel je outbound).
- Ověř: `uname -m` → `aarch64`; `python3 --version` → ≥ 3.11; volné místo `df -h ~` ≥ 2 GB.

## 1. Repo
```bash
cd ~ && git clone https://github.com/mlnamata/hjb_kmz_2026.git || (cd ~/hjb_kmz_2026 && git pull)
cd ~/hjb_kmz_2026
```

## 2. Instalace + služby (jeden příkaz)
```bash
bash deploy/rpi/setup.sh
```
Co udělá: apt balíčky, `uv`/venv, `pip install -e backend[dev]`, **pytest**, `/etc/kmz.env` (z `.env.example`),
systemd `kmz-api.service` (uvicorn :8000) + `kmz-update.timer` (git pull z main každé 2 min a restart API, když se změnil backend/config/data).

Ověření:
```bash
systemctl status kmz-api --no-pager | head -5
curl -s localhost:8000/health        # {"ok":true,"version":"0.1.0","cases":500}
curl -s localhost:8000/stats | head -c 300
journalctl -u kmz-api -n 30 --no-pager   # při chybě
```
První start trvá déle (načítá 500 případů a počítá signály, na RPi zhruba 1–2 min). `curl` s retry počká.

## 3. Tajemství (API klíč) – NIKDY do gitu
```bash
nano /etc/kmz.env     # doplň ANTHROPIC_API_KEY=...  (uživatel ti ho dá, nevypisuj ho do chatu ani logu)
sudo systemctl restart kmz-api
```
Bez klíče API funguje dál (pravidlová metoda). LLM se používá jen pro ensemble/předpočítání.

## 4. Veřejná HTTPS URL (vyber JEDNU variantu)

**A) Cloudflare quick tunnel** – bez účtu, nejrychlejší (URL se mění po restartu tunelu):
```bash
bash deploy/rpi/tunnel.sh            # vypíše https://xxxx.trycloudflare.com  (Ctrl+C ukončí)
# trvale jako služba:
sed -e "s#__USER__#$(id -un)#g" deploy/rpi/kmz-tunnel.service | sudo tee /etc/systemd/system/kmz-tunnel.service
sudo systemctl daemon-reload && sudo systemctl enable --now kmz-tunnel
sleep 8 && cat ~/kmz_tunnel_url.txt
```

**B) Tailscale Funnel** – stabilní URL `https://<rpi>.<tailnet>.ts.net` (potřebuje Tailscale účet):
```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up            # přihlášení odkazem
sudo tailscale funnel --bg 8000
tailscale funnel status
```

Ověř zvenku: `curl -s https://<URL>/health`.

## 5. Napojení webu (Vercel)
- Ve Vercelu: Project → Settings → Environment Variables → `NEXT_PUBLIC_API_URL=https://<URL>` → Redeploy.
- Rychlá změna bez redeploye: ve webu ikona ⚙ (Nastavení API) → vložit URL (uloží se v prohlížeči).
- Zapiš URL do `docs/STATUS.md` (sekce Společné) – to udělá Claude C z laptopu, ne RPi (RPi necommituje).

## 6. Provoz během hackathonu
| Situace | Příkaz |
|---|---|
| Ruční update hned | `bash deploy/rpi/update.sh` |
| Restart API | `sudo systemctl restart kmz-api` |
| Logy | `journalctl -u kmz-api -f` |
| Logy auto-update | `journalctl -u kmz-update -n 20 --no-pager` |
| Změna pravidel bez gitu (nouze) | `curl -X PUT <URL>/config/rules -H 'content-type: application/json' -d '{"yaml": "..."}'` |
| Revize lékařů (DB) | `sqlite3 ~/hjb_kmz_2026/data/kmz.sqlite 'select * from audit order by id desc limit 10'` |
| Záloha DB | `cp data/kmz.sqlite ~/kmz_backup_$(date +%H%M).sqlite` |

`git reset --hard` v update.sh nemaže `data/kmz.sqlite` (je v .gitignore), revize lékařů přežijí.

## 7. Volitelně: lokální LLM (data neopustí nemocnici)
RPi 5 / 8 GB zvládne malý model pomalu (pár tokenů/s), takže jen pro ukázku jednoho případu, ne pro 500.
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:3b
echo -e "KMZ_LLM_PROVIDER=ollama\nOLLAMA_MODEL=qwen2.5:3b" | sudo tee -a /etc/kmz.env
```

## 8. Troubleshooting
- `pytest` padá → `git log -1` (rozbitý main?) → napiš týmu, ať opraví. API mezitím poběží na posledním dobrém commitu,
  pokud ho restartuješ po `git checkout <dobrý-hash>`.
- Port 8000 obsazený → `sudo lsof -i :8000`.
- Pomalé načítání → `htop`; Claude C dodá cache predikcí.
- Časté odpojování Wi-Fi na hackathonu → tunel se sám obnoví (Restart=always), u varianty A se ale změní URL.

## 9. R.U.Ch. hub na RPi (koordinace agentů – jen pokud to tým zvolí, KMZ-032/072)
Všichni agenti na všech počítačích se připojují do jedné R.U.Ch. místnosti ([docs/13_RUCH.md](docs/13_RUCH.md)).
Lokální hub je vidět jen z jednoho počítače, proto ho tu spustíme a vystavíme tunelem.
```bash
# Node 22.13+ (hub potřebuje node:sqlite)
node -v || true
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt-get install -y nodejs
mkdir -p ~/.ruch/backups
for f in ruch-hub.service ruch-tunnel.service; do
  sed -e "s#__USER__#$(id -un)#g" deploy/rpi/$f | sudo tee /etc/systemd/system/$f >/dev/null; done
sudo systemctl daemon-reload && sudo systemctl enable --now ruch-hub ruch-tunnel
sleep 15 && cat ~/ruch_hub_url.txt            # https://xxxx.trycloudflare.com = adresa hubu
echo "RUCH_PUBLIC_URL=$(cat ~/ruch_hub_url.txt)" | sudo tee /etc/ruch.env && sudo systemctl restart ruch-hub
curl -s "$(cat ~/ruch_hub_url.txt)" | head -c 200
```
Adresu hubu nahlas člověku. **Místnost zakládá člověk** (owner link je jen jeho), kód pro agenty se posílá soukromě.
Změní-li se URL tunelu (restart), agenti použijí `--hub <nová URL>`; místnosti zůstávají v `~/.ruch/hub.db`.

## 10. Připojení Clauda na RPi do R.U.Ch.
```bash
./scripts/ruch_setup.sh
node .ruch/ruch.mjs join <KOD> --name G-RPi --hub <URL hubu>
node .ruch/ruch.mjs start "provoz RPi: API + tunel + hub" --rules "RPi je jen runner, necommituju"
```
