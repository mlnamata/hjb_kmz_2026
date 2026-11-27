#!/usr/bin/env bash
# Vytvoří záložní branch z aktuálního origin/main: backup/YYYYMMDD-HHMM (na backup se NEvyvíjí).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
git fetch origin main
NAME="backup/$(date +%Y%m%d-%H%M)"
git push origin "origin/main:refs/heads/$NAME"
echo "OK záloha: $NAME"
