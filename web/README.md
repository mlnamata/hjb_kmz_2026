# Web – dashboard pro lékaře (Next.js, Vercel)

## Lokálně
```bash
npm i
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev    # API: cd ../backend && uvicorn kmz.api:app --port 8000
npm run build                                            # před každým pushem
```
Bez API běží web na statických demo datech (`public/demo/`, generuje `python -m kmz.cli export-web`).
Adresu API jde přepnout za běhu přes ⚙ v horní liště (uloží se do localStorage).

## Vercel (jednorázově, ~3 min)
1. vercel.com → Add New Project → Import `mlnamata/hjb_kmz_2026`.
2. **Root Directory: `web`**, Framework: Next.js (auto).
3. Environment Variables: `NEXT_PUBLIC_API_URL = https://<tunel-RPi>` (viz RASPBERRY_PI.md). Změna = Redeploy.
4. Deploy. Každý push na `main`, který mění `web/`, nasadí novou verzi (`vercel.json: ignoreCommand`).

## Struktura
- `app/page.tsx` – fronta (nejisté první), statistiky
- `app/case/[id]/page.tsx` – detail: stupeň + jistota, rozhodnutí lékaře, EKG hospitalizace + replay, alerty, komplikace s citacemi, CDC žebřík, rizika, dokumentace se zvýrazněním
- `components/` – `EkgTimeline`, `Ladder`, `ReviewPanel`, `DocViewer`, `Grade`, `TopBar`
- `lib/types.ts` – **kontrakt s backendem** (zrcadlí `backend/kmz/schemas.py`)
- `lib/api.ts` – živé API s fallbackem na demo data

## Nápady k dotažení (Claude D)
- Přehled oddělení: CCI v čase, podíl ≥ IIIa po měsících (kvalita péče), filtry podle operace
- „Shrnutí hospitalizace v 5 větách“ s citacemi (LLM) nahoře v detailu
- Klávesové zkratky ve frontě (J/K další/předchozí, C potvrdit, 0–7 stupeň) – rychlá revize
- Tisk / PDF pro registr, export FHIR jedním klikem
- Kontrast a čitelnost na projektoru (porota!) – velké písmo stupně, test v tmavém režimu
