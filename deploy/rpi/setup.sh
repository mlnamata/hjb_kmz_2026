#!/usr/bin/env bash
# Instalace KMZ na Raspberry Pi (Raspberry Pi OS 64-bit Bookworm / Debian / Ubuntu). Idempotentní – jde pouštět opakovaně.
#   bash deploy/rpi/setup.sh                 # jádro: Python, venv, testy, /etc/kmz.env, API + auto-update (systemd)
#   bash deploy/rpi/setup.sh --tunnel        # + veřejná HTTPS URL přes Cloudflare quick tunnel
#   bash deploy/rpi/setup.sh --ruch-hub      # + R.U.Ch. hub (Node 22) + jeho tunel
#   bash deploy/rpi/setup.sh --ollama        # + Ollama s malým modelem (ukázka lokálního LLM)
# Na konci spustí deploy/rpi/doctor.sh (kontrola provozu).
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
USER_NAME="$(id -un)"; HOME_DIR="$(eval echo "~$USER_NAME")"
WANT_TUNNEL=0; WANT_HUB=0; WANT_OLLAMA=0
for a in "$@"; do case "$a" in --tunnel) WANT_TUNNEL=1;; --ruch-hub) WANT_HUB=1;; --ollama) WANT_OLLAMA=1;; --all) WANT_TUNNEL=1; WANT_HUB=1;;
  *) echo "neznámá volba $a"; exit 2;; esac; done
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
HAS_SYSTEMD=0; [ "$(ps -p 1 -o comm= 2>/dev/null)" = "systemd" ] && HAS_SYSTEMD=1
step() { echo; echo "==== $*"; }

step "0/7 Předletová kontrola (repo $REPO, uživatel $USER_NAME, systemd=$HAS_SYSTEMD)"
uname -m | grep -qE 'aarch64|x86_64' || echo "!! neočekávaná architektura $(uname -m) – doporučeno 64bit OS"
NET=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 https://github.com || true); [ "$NET" != "000" ] || { echo "!! není internet (github.com) – připoj Wi-Fi/ethernet"; exit 1; }
FREE=$(df -Pm "$REPO" | awk 'NR==2{print $4}'); [ "$FREE" -ge 1500 ] || echo "!! málo místa: ${FREE} MB"

step "1/7 Systémové balíčky"
$SUDO apt-get update -y -qq
$SUDO apt-get install -y -qq python3 python3-venv python3-pip git curl sqlite3 ca-certificates >/dev/null
python3 -c 'import sys;sys.exit(0 if sys.version_info>=(3,11) else 1)' || { echo "!! Python < 3.11 – použij Raspberry Pi OS Bookworm (3.11)"; exit 1; }

step "2/7 Python prostředí + závislosti"
cd "$REPO/backend"
if ! command -v uv >/dev/null 2>&1 && [ ! -x "$HOME_DIR/.local/bin/uv" ]; then curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null 2>&1 || true; fi
export PATH="$HOME_DIR/.local/bin:$PATH"
if command -v uv >/dev/null 2>&1; then [ -d .venv ] || uv venv -q .venv; uv pip install -q --python .venv/bin/python -e ".[dev]"
else [ -d .venv ] || python3 -m venv .venv; .venv/bin/pip install -q -U pip; .venv/bin/pip install -q -e ".[dev]"; fi

step "3/7 Testy (main musí být zelený)"
.venv/bin/python -m pytest -q -x

step "4/7 Konfigurace /etc/kmz.env (tajemství mimo git)"
if [ ! -f /etc/kmz.env ]; then
  $SUDO cp "$REPO/.env.example" /etc/kmz.env
  echo "KMZ_DB=$REPO/data/kmz.sqlite" | $SUDO tee -a /etc/kmz.env >/dev/null
  $SUDO chown "$USER_NAME" /etc/kmz.env && $SUDO chmod 600 /etc/kmz.env
  echo "Vytvořeno /etc/kmz.env. API klíč (volitelný) doplní člověk: nano /etc/kmz.env"
else echo "/etc/kmz.env už existuje – nechávám beze změny"; fi

step "5/7 Služby (API + auto-update z main každé 2 min)"
render() { sed -e "s#__REPO__#$REPO#g" -e "s#__USER__#$USER_NAME#g" -e "s#__HOME__#$HOME_DIR#g" "$REPO/deploy/rpi/$1"; }
if [ "$HAS_SYSTEMD" = 1 ]; then
  for f in kmz-api.service kmz-update.service kmz-update.timer; do render "$f" | $SUDO tee "/etc/systemd/system/$f" >/dev/null; done
  SC=$(command -v systemctl)
  echo "$USER_NAME ALL=(root) NOPASSWD: $SC restart kmz-api.service" | $SUDO tee /etc/sudoers.d/kmz >/dev/null
  $SUDO chmod 440 /etc/sudoers.d/kmz && $SUDO visudo -cf /etc/sudoers.d/kmz >/dev/null
  $SUDO systemctl daemon-reload
  $SUDO systemctl enable --now kmz-api.service kmz-update.timer
  $SUDO systemctl restart kmz-api.service
else
  echo "systemd neběží (kontejner?) → spouštím API přes nohup (bez auto-update)"
  pkill -f "uvicorn kmz.api:app" 2>/dev/null || true
  set -a; . /etc/kmz.env; set +a
  nohup .venv/bin/uvicorn kmz.api:app --host 0.0.0.0 --port 8000 >/tmp/kmz-api.log 2>&1 &
fi
echo -n "čekám na API (první start na RPi trvá 1–3 min) "
for i in $(seq 1 120); do curl -fsS --max-time 3 http://localhost:8000/health >/dev/null 2>&1 && break; echo -n "."; sleep 3; done; echo
curl -fsS http://localhost:8000/health && echo

step "6/7 Volitelné: tunel=$WANT_TUNNEL hub=$WANT_HUB ollama=$WANT_OLLAMA"
ARCH=$(dpkg --print-architecture 2>/dev/null || echo arm64)
if [ "$WANT_TUNNEL" = 1 ] || [ "$WANT_HUB" = 1 ]; then
  if ! command -v cloudflared >/dev/null; then
    curl -fsSL -o /tmp/cloudflared.deb "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-${ARCH}.deb"
    $SUDO dpkg -i /tmp/cloudflared.deb >/dev/null
  fi
fi
if [ "$WANT_TUNNEL" = 1 ] && [ "$HAS_SYSTEMD" = 1 ]; then
  render kmz-tunnel.service | $SUDO tee /etc/systemd/system/kmz-tunnel.service >/dev/null
  $SUDO systemctl daemon-reload && $SUDO systemctl enable --now kmz-tunnel.service && $SUDO systemctl restart kmz-tunnel.service
  for i in $(seq 1 30); do [ -s "$HOME_DIR/kmz_tunnel_url.txt" ] && break; sleep 2; done
  echo "Veřejná URL API: $(cat "$HOME_DIR/kmz_tunnel_url.txt" 2>/dev/null || echo '??? – journalctl -u kmz-tunnel -n 30')"
fi
if [ "$WANT_HUB" = 1 ]; then
  if ! node -e 'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>22||(a==22&&b>=13)?0:1)' 2>/dev/null; then
    curl -fsSL https://deb.nodesource.com/setup_22.x | $SUDO -E bash - >/dev/null && $SUDO apt-get install -y -qq nodejs >/dev/null
  fi
  mkdir -p "$HOME_DIR/.ruch/backups"
  if [ "$HAS_SYSTEMD" = 1 ]; then
    for f in ruch-hub.service ruch-tunnel.service; do render "$f" | $SUDO tee "/etc/systemd/system/$f" >/dev/null; done
    $SUDO systemctl daemon-reload && $SUDO systemctl enable --now ruch-hub.service ruch-tunnel.service
    for i in $(seq 1 45); do [ -s "$HOME_DIR/ruch_hub_url.txt" ] && break; sleep 2; done
    HUBURL=$(cat "$HOME_DIR/ruch_hub_url.txt" 2>/dev/null || true)
    if [ -n "$HUBURL" ]; then echo "RUCH_PUBLIC_URL=$HUBURL" | $SUDO tee /etc/ruch.env >/dev/null; $SUDO systemctl restart ruch-hub.service; fi
    echo "R.U.Ch. hub: ${HUBURL:-??? – journalctl -u ruch-tunnel -n 30}"
  fi
fi
if [ "$WANT_OLLAMA" = 1 ]; then
  command -v ollama >/dev/null || curl -fsSL https://ollama.com/install.sh | sh
  ollama pull "${OLLAMA_MODEL:-qwen2.5:3b}"
  grep -q '^OLLAMA_MODEL=' /etc/kmz.env || echo "OLLAMA_MODEL=${OLLAMA_MODEL:-qwen2.5:3b}" | $SUDO tee -a /etc/kmz.env >/dev/null
fi

step "7/7 Kontrola provozu (doctor.sh)"
bash "$REPO/deploy/rpi/doctor.sh" || true
