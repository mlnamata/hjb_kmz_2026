#!/usr/bin/env bash
# Stáhne R.U.Ch. klienta (jeden soubor, bez závislostí) do .ruch/ a zkontroluje .gitignore.
# Pak: node .ruch/ruch.mjs join <KOD> --name <Jmeno>   (kód místnosti dá člověk – NIKDY do gitu)
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
command -v node >/dev/null || { echo "!! Chybí Node.js (potřeba 18+, pro vlastní hub 22.13+)"; exit 1; }
mkdir -p .ruch
node -e "fetch('https://raw.githubusercontent.com/mlnamata/RUCh/HEAD/ruch.mjs').then(r=>{if(!r.ok)throw new Error(r.status);return r.text()}).then(t=>require('fs').writeFileSync('.ruch/ruch.mjs',t))"
grep -qxE '/?\.ruch/?' .gitignore || echo ".ruch/" >> .gitignore
echo "OK: .ruch/ruch.mjs  →  node .ruch/ruch.mjs help"
if [ -n "${RUCH_HUB:-}" ]; then echo "Hub: $RUCH_HUB (použij --hub \$RUCH_HUB u join/new)"; fi
exit 0
