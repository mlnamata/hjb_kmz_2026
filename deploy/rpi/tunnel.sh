#!/usr/bin/env bash
# Veřejná HTTPS URL pro API (web na Vercelu ji volá). Varianta A: Cloudflare quick tunnel (bez účtu).
# URL se mění při každém restartu tunelu -> pak ji změň ve webu (ikona ⚙ v UI) nebo ve Vercel env + redeploy.
set -euo pipefail
if ! command -v cloudflared >/dev/null; then
  ARCH=$(dpkg --print-architecture)   # arm64 na RPi 4/5
  curl -fsSL -o /tmp/cloudflared.deb "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-${ARCH}.deb"
  sudo dpkg -i /tmp/cloudflared.deb
fi
cloudflared tunnel --no-autoupdate --url http://localhost:8000 2>&1 | tee /tmp/cloudflared.log | grep --line-buffered -o 'https://[a-z0-9-]*\.trycloudflare\.com'
