#!/usr/bin/env bash
# Stáhne main; když se změnil backend/config/data, přeinstaluje závislosti (pokud třeba) a restartuje API.
set -euo pipefail
cd "$(dirname "$0")/../.."
git fetch -q origin main
LOCAL=$(git rev-parse HEAD); REMOTE=$(git rev-parse origin/main)
[ "$LOCAL" = "$REMOTE" ] && exit 0
CHANGED=$(git diff --name-only "$LOCAL" "$REMOTE")
git reset -q --hard origin/main     # RPi je jen "runner" – nevyvíjí se na něm (lokální změny se zahodí!)
if echo "$CHANGED" | grep -q '^backend/pyproject.toml'; then
  cd backend && . .venv/bin/activate && (uv pip install -e ".[dev]" 2>/dev/null || pip install -e ".[dev]") && cd ..
fi
if echo "$CHANGED" | grep -qE '^(backend/|config/|data/)'; then
  sudo -n systemctl restart kmz-api.service 2>/dev/null || systemctl --user restart kmz-api.service 2>/dev/null || true
  echo "$(date -Is) restart API na $(git rev-parse --short HEAD)"
fi
