#!/usr/bin/env bash
# Jednorázově: ověří gh a vytvoří štítky pro workflow úkolů (idempotentní, --force).
set -euo pipefail
gh auth status >/dev/null || { echo "!! gh není přihlášené: gh auth login"; exit 1; }
R=mlnamata/hjb_kmz_2026
gh label create "status:doing"   --repo $R --color FBCA04 --description "Někdo na tom právě pracuje" --force
gh label create "status:blocked" --repo $R --color B60205 --description "Blokováno (důvod v komentáři)" --force
gh label create "status:review"  --repo $R --color 0E8A16 --description "Hotovo, čeká na review" --force
for r in A B C D E F G H; do gh label create "role:$r" --repo $R --color 1D76DB --force >/dev/null; done
for p in must should could; do gh label create "prio:$p" --repo $R --color 5319E7 --force >/dev/null; done
echo "OK. Moje úkoly: gh issue list --repo $R --label role:<A-H> --state open"
