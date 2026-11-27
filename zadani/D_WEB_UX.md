# Zadání D – Web a UX (Claude #4, R.U.Ch. `D-Web`)

## Startovní prompt
```
Jsi D-Web v týmu PULZ (Hack jak Brno 2026, „Komplikace mezi řádky“). Repo: https://github.com/mlnamata/hjb_kmz_2026
(push na main přes ./scripts/sync.sh; před pushem cd web && npm run build). Koordinace R.U.Ch. (https://github.com/mlnamata/RUCh):
stáhni klienta, zeptej se mě na kód místnosti, pak node .ruch/ruch.mjs start "<plán>" --area "web/ presentation/
docs/07_PREZENTACE.md" --rules "stupeň a čas komplikace musí být čitelné do 5 s; žádný text AI bez citace".
Úkoly: gh issue list --label role:D (a role:E). Přečti AGENTS.md, ZADANI.md, zadani/D_WEB_UX.md, zadani/E_PITCH.md,
docs/00_ZADANI.md, web/README.md. Skills: frontend-design, uxkin:no-ui-slop, dataviz, a11y-enforcer, design-critique.
```

## Proč to děláš
Porota hodnotí **„chtěl bych to zítra na oddělení?“** = tvoje obrazovky. Tři otázky ze slidu 7 musí mít odpověď
v UI na první pohled: (1) kde si je AI nejistá, (2) jak lékař 1 klikem opraví a proč, (3) hospitalizace bez 30 stran.

## Oblast
`web/**`, `presentation/`, `docs/07_PREZENTACE.md`. Kontrakt `web/lib/types.ts` = zrcadlo `backend/kmz/schemas.py`.

## Úkoly
### KMZ-040 Vercel (MUST) – Root Directory `web`, env `NEXT_PUBLIC_API_URL`, URL do STATUS. Funguje i bez API (demo data).
### KMZ-041 UX polish (MUST)
- Detail: nahoře **stupeň + „D+N: komplikace“** velkým písmem, pod tím rozhodnutí lékaře (už je), pak EKG.
- Kontrast a velikost pro projektor (testuj 1280×720, tmavý i světlý režim), čitelné z 3 m.
- Prázdné stavy, chyby (skill `vectorlab-ux-skills:errors`, `empty-states`), loadery.
- Na konci `design-skills:design-critique` + `a11y-enforcer:a11y-check`, opravit kritické.
### KMZ-042 Shrnutí hospitalizace (SHOULD) – karta „Hospitalizace v 5 větách“ nad EKG, každá věta s klikací citací (data od A/C).
### KMZ-043 Přehled oddělení `/prehled` (SHOULD) – rozložení stupňů, CCI, podíl ≥ IIIa v čase, podíl k revizi, medián předstihu (skill `dataviz`).
### KMZ-044 HITL, který se učí (SHOULD) – panel „Návrhy úprav pravidel z vašich oprav“: pravidlo, z → na, kolik oprav, důvody,
kolik případů se změní, tlačítko „Schválit (vyžaduje admin token)“. Příběh SYN-0003 musí jít ukázat.
### KMZ-045 Zkratky (COULD) – J/K další/předchozí, C potvrdit, 0–7 stupeň, ? nápověda.
### KMZ-046 Přepínač alertů (MUST) – viditelný stav „Alerty zapnuté“ + vypnutí (přes `PUT /config/signals` s tokenem); v demo módu jen informace.
### KMZ-047 Upload XML (COULD) – drag&drop → `POST /cases/upload` → otevřít nový případ.
### KMZ-048 Mobil/360 px (SHOULD) – Playwright screenshot 390 px, žádné horizontální přetečení, EKG čitelné (scroll v ose).

## Design pravidla
Vizuál výzvy: navy `#1b2b5e`, korálová `#e8546b`, EKG modrá `#0b8bd6`. Barvy stupňů = sekvenční škála (už v `globals.css`).
Tři oddělené barevné systémy: **stupeň**, **jistota**, **AI vs člověk** (AI text vizuálně odlišit – stejně jako MDTcore).
Patička všude: „Podpůrný nástroj, ne diagnostika.“

## Nesmíš
Zobrazit tvrzení AI bez citace. Skrýt nejistotu. Měnit backend (request C). Pushnout s rozbitým buildem.
