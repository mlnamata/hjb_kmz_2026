# Zadání C – Backend, Raspberry Pi a provoz (Claude #3, R.U.Ch. `C-Backend`)

## Startovní prompt
```
Jsi C-Backend v týmu PULZ (Hack jak Brno 2026). Repo: https://github.com/mlnamata/hjb_kmz_2026 (push na main přes
./scripts/sync.sh). Koordinace R.U.Ch. (https://github.com/mlnamata/RUCh): stáhni klienta, zeptej se mě na kód místnosti,
pak node .ruch/ruch.mjs start "<plán>" --area "backend/kmz/api.py backend/kmz/service.py backend/kmz/store.py
backend/kmz/cli.py deploy/ scripts/ RASPBERRY_PI.md docs/12_ON_PREMISE.md" --rules "kontrakt API měním jen po ohlášení;
main musí být vždy demo-schopný". Úkoly: gh issue list --label role:C. Přečti AGENTS.md, ZADANI.md, zadani/C_BACKEND_RPI.md,
RASPBERRY_PI.md, docs/12_ON_PREMISE.md, docs/13_RUCH.md.
```

## Proč to děláš
„Funkční demo“ je jedno z 5 kritérií a **technický popis on-prem** je povinný výstup. Ty držíš systém živý: API na RPi,
veřejná URL, R.U.Ch. hub, zálohy, bezpečnost a rychlost.

## Oblast
`backend/kmz/{api,service,store,cli}.py`, `deploy/`, `scripts/`, `RASPBERRY_PI.md`, `docs/12_ON_PREMISE.md`.

## Úkoly
### KMZ-030 RPi běží (MUST) – řídíš Claude na RPi (zadání G). Po hotovu: URL do `docs/STATUS.md` (Společné) + R.U.Ch. `say 1`.
### KMZ-031 Cache predikcí (MUST)
Start API teď ~19 s na laptopu (500 případů + signály). Cache `data/cache/state-<hash>.pkl`, hash = verze kódu + SHA
`config/*.yaml` + seznam XML. Při `reload(rules=True)` přepočet. **DoD:** start < 90 s na RPi, změřeno (`time curl …/health`).
### KMZ-032 R.U.Ch. hub (MUST)
Varianta 1 (doporučeno na hackathon): hub na RPi + tunel (`deploy/rpi/ruch-hub.service`, `docs/13_RUCH.md` §3).
Varianta 2: Render one-click (pozor: free disk je dočasný). Adresu hubu dej lidem (H) **soukromě**, ne do gitu, pokud jde
o kód místnosti. Adresa hubu samotná do gitu smí.
### KMZ-033 Endpointy pro web (SHOULD)
`GET /cases/{id}/summary` (A), `GET /learning/suggestions` + `POST /learning/suggestions/{id}/apply` (B, s tokenem),
`GET /stats/timeline` (stupně a CCI po týdnech/měsících – syntetika nemá datum → použij pořadí/`KMZ_ANCHOR_DATE`),
`GET /export.csv` (case_id, stupeň, jistota, revize). Kontrakt → `web/lib/types.ts` (request D-Web).
### KMZ-034 Bezpečnost před demem (MUST)
`KMZ_CORS=https://<vercel-domena>`, `PUT /config/*` a `/reload` jen s hlavičkou `X-KMZ-Token` (env `KMZ_ADMIN_TOKEN`),
upload limit velikosti, skill `securitymaxxing:ship-check`. **Nikdy** nezveřejnit token.
### KMZ-035 Zálohy (MUST) – `./scripts/backup.sh` každé 2 h (R.U.Ch. připomínka), `cp data/kmz.sqlite` na RPi.
### KMZ-036 docker-compose on-prem (SHOULD)
`backend/Dockerfile`, `docker-compose.onprem.yml` (core + ollama + nginx se statickým webem), `docker compose up` funguje,
popis do `docs/12_ON_PREMISE.md` §6. To je podklad pro slide „Jak to nasadíte ve FNB“.

## Nesmíš
Rozbít kontrakt bez ohlášení. Pushnout s červeným `pytest`. Dát tajemství do gitu (`/etc/kmz.env`, `.env`).
