#!/usr/bin/env bash
# Cloudflare quick tunnel pro lokální port; veřejnou URL zapisuje do souboru (pro doctor.sh a člověka).
# Použití: tunnel_service.sh <lokální_port> <soubor_pro_url>      (spouští kmz-tunnel.service / ruch-tunnel.service)
set -uo pipefail
PORT="${1:?port}"; OUT="${2:?soubor}"
command -v cloudflared >/dev/null || { echo "!! cloudflared není nainstalovaný (bash deploy/rpi/setup.sh --tunnel)"; exit 1; }
: > "$OUT"
cloudflared tunnel --no-autoupdate --url "http://localhost:${PORT}" 2>&1 | while IFS= read -r line; do
  echo "$line"
  if [[ "$line" =~ (https://[a-z0-9-]+\.trycloudflare\.com) ]]; then
    echo "${BASH_REMATCH[1]}" > "$OUT"
  fi
done
