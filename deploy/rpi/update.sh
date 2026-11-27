#!/usr/bin/env bash
# Auto-update RPi z origin/main (spouští kmz-update.timer každé 2 min).
# 1) stáhne main; 2) při změně pyproject přeinstaluje závislosti; 3) pustí rychlé testy;
# 4) testy OK → restart API; testy FAIL → vrátí se na předchozí funkční commit (demo nikdy nespadne kvůli rozbitému main).
# RPi je jen runner: lokální změny se zahodí (git reset --hard). data/kmz.sqlite (revize lékařů) je v .gitignore a přežije.
set -uo pipefail
cd "$(dirname "$0")/../.."
log() { echo "$(date -Is) $*"; }

git fetch -q origin main || { log "!! git fetch selhal (síť?)"; exit 0; }
LOCAL=$(git rev-parse HEAD); REMOTE=$(git rev-parse origin/main)
[ "$LOCAL" = "$REMOTE" ] && exit 0
# Živá změna pravidel přes PUT /config (30min změna od klinika) je jen lokálně v config/ → NESMÍ se přepsat.
# Pokud se lokální config/ liší od origin/main, update se pozastaví, dokud ji někdo necommitne (stejný obsah v gitu).
if [ -n "$(git status --porcelain -- config/)" ] && [ -n "$(git diff origin/main -- config/)" ]; then
  log "!! config/ má necommitnuté živé změny (PUT /config) → auto-update POZASTAVEN. Commitni je do main (stejný obsah), pak se update obnoví."
  git diff --stat origin/main -- config/ | tail -1
  exit 0
fi
CHANGED=$(git diff --name-only "$LOCAL" "$REMOTE")
git reset -q --hard origin/main

PY=backend/.venv/bin/python
if echo "$CHANGED" | grep -q '^backend/pyproject.toml'; then
  if ( cd backend && . .venv/bin/activate && { uv pip install -q -e ".[dev]" 2>/dev/null || pip install -q -e ".[dev]"; } ); then
    log "závislosti přeinstalovány"
  else
    log "!! reinstalace závislostí selhala"
  fi
fi

if ! echo "$CHANGED" | grep -qE '^(backend/|config/|data/)'; then
  log "update na $(git rev-parse --short HEAD) (bez změny backendu, bez restartu)"; exit 0
fi

if [ -x "$PY" ] && ! ( cd backend && ../$PY -m pytest -q -x >/tmp/kmz-update-tests.log 2>&1 ); then
  log "!! nový main $(git rev-parse --short HEAD) NEPROŠEL testy → zůstávám na ${LOCAL:0:7} (log /tmp/kmz-update-tests.log)"
  git reset -q --hard "$LOCAL"
  exit 1
fi

sudo -n systemctl restart kmz-api.service 2>/dev/null || systemctl --user restart kmz-api.service 2>/dev/null || log "!! restart se nepovedl (systemd/sudo?)"
log "restart API na $(git rev-parse --short HEAD)"
