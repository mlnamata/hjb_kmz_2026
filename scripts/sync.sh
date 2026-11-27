#!/usr/bin/env bash
# Použití: ./scripts/sync.sh "[A] popis změny"
# add -> commit -> pull --rebase -> push na main (s retry). Bezpečné pro 4 paralelní Claudy.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
MSG="${1:-wip: sync}"
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
if [ "$BRANCH" != "main" ]; then echo "!! Nejsi na main (jsi na $BRANCH). git checkout main"; exit 1; fi
# pojistka proti tajemstvím
if git status --porcelain --untracked-files=all | awk '{print $NF}' | grep -E '(^|/)\.env$|(^|/)\.env\.[^e]|kmz\.env|\.pem$|id_rsa' ; then
  echo "!! Vypadá to na soubor s tajemstvím – zkontroluj .gitignore"; exit 1; fi
git add -A
# pojistka 2: obsah přidaných změn (API klíče, tokeny, privátní klíče, R.U.Ch. kódy místností / owner linky)
if git diff --cached -U0 | grep -E '^\+' | grep -qE 'sk-ant-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{30,}|BEGIN [A-Z ]*PRIVATE KEY|/j/[0-9A-Z]{4}-[0-9A-Z]{4}-[0-9A-Z]{4}|#o=[0-9A-Z]{20,}'; then
  echo "!! Ve změnách je tajemství (API klíč / token / R.U.Ch. kód). Odstraň ho a zkus znovu."; git reset -q; exit 1; fi
git diff --cached --quiet || git commit -m "$MSG"
for i in 1 2 3 4 5; do
  if git pull --rebase --autostash origin main && git push origin main; then echo "OK pushnuto ($(git rev-parse --short HEAD))"; exit 0; fi
  echo "push selhal, pokus $i – čekám $((i*2)) s"; sleep $((i*2))
done
echo "!! Push se nepovedl. Zkontroluj 'git status' (konflikt?)."; exit 1
