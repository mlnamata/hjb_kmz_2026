#!/usr/bin/env bash
# Instalace KMZ API na Raspberry Pi (Raspberry Pi OS 64-bit / Debian / Ubuntu). Idempotentní.
# Použití:  cd ~/hjb_kmz_2026 && bash deploy/rpi/setup.sh
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
USER_NAME="$(id -un)"
echo "== repo: $REPO, uživatel: $USER_NAME"

sudo apt-get update -y
sudo apt-get install -y python3 python3-venv python3-pip git curl sqlite3

# uv (rychlý pip); fallback na venv+pip
if ! command -v uv >/dev/null 2>&1; then curl -LsSf https://astral.sh/uv/install.sh | sh || true; export PATH="$HOME/.local/bin:$PATH"; fi
cd "$REPO/backend"
if command -v uv >/dev/null 2>&1; then
  uv venv .venv && . .venv/bin/activate && uv pip install -e ".[dev]"
else
  python3 -m venv .venv && . .venv/bin/activate && pip install -U pip && pip install -e ".[dev]"
fi
python -m pytest -q

# env soubor s tajemstvími (mimo git)
if [ ! -f /etc/kmz.env ]; then
  sudo cp "$REPO/.env.example" /etc/kmz.env
  sudo chmod 600 /etc/kmz.env && sudo chown "$USER_NAME" /etc/kmz.env
  echo "!! Doplň ANTHROPIC_API_KEY do /etc/kmz.env (nano /etc/kmz.env)"
fi

# systemd služby (API + auto-update z main každé 2 min)
for f in kmz-api.service kmz-update.service kmz-update.timer; do
  sed -e "s#__REPO__#$REPO#g" -e "s#__USER__#$USER_NAME#g" "$REPO/deploy/rpi/$f" | sudo tee "/etc/systemd/system/$f" >/dev/null
done
# auto-update smí restartovat API bez hesla
echo "$USER_NAME ALL=(root) NOPASSWD: /usr/bin/systemctl restart kmz-api.service, /bin/systemctl restart kmz-api.service" | sudo tee /etc/sudoers.d/kmz >/dev/null
sudo chmod 440 /etc/sudoers.d/kmz
sudo systemctl daemon-reload
sudo systemctl enable --now kmz-api.service kmz-update.timer
sleep 3
curl -fsS --retry 30 --retry-delay 2 --retry-all-errors http://localhost:8000/health && echo && echo "== API běží na :8000"
