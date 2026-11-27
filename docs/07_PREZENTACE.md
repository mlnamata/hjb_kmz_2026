# Prezentace + demo (vlastní Claude D, čísla dodávají A/B/C)

**Délku pitche ověřit u organizátorů** (otázka č. 13). Níže je verze na 5 min a zkratky na 3 min.
Prezentace = příběh pacienta, ne tabulka. Zadavatelka sama otevírá „Kde je v té matici pacient?“.
**Vizuální jazyk převzít z výzvy:** navy #1b2b5e, korálová #e8546b, modrá EKG linka #0b8bd6.
Tvorba: skill `anthropic-skills:pptx` (nebo Artifact Slides), screenshoty z živého webu, 16:9, velké písmo.

## Osnova (9 slidů)
1. **Titul:** „Komplikace mezi řádky – asistent, který čte hospitalizaci za vás.“ Tým, EKG linka.
2. **Problém (pacient, ne F1):** paní 66 let, PPPD, 25 dokumentů, 30 stran. Kde je komplikace? „Ve všech. A v žádném přímo.“
   Ruční klasifikace = čtení desítek stran × stovky pacientů ročně do registru.
3. **Řešení jednou větou + 3 sliby:** důkaz u každého stupně · AI řekne, kde si není jistá · lékař rozhoduje jedním klikem.
4. **LIVE DEMO (2–3 min)**, viz skript níže.
5. **Jak to funguje (transparentně):** LLM čte a cituje → pravidla CDC (YAML čitelný pro klinika) rozhodují →
   CDC žebřík „proč ne vyšší“ → nejistota → fronta. Obrázek pipeline.
6. **Human in the loop, který se učí:** oprava s důvodem → audit → návrh úpravy pravidla → méně případů ve frontě
   (příběh SYN-0003: 36 případů zmizelo z fronty po 1 rozhodnutí expertky).
7. **Včasné varování:** replay, alert D+4 s důkazy, předstih v hodinách (číslo od B), alerty vypínatelné.
8. **On-premise ve FNB:** architektura (`docs/12_ON_PREMISE.md`), lokální LLM, bez cloudu, FHIR R4 do NIS,
   „celé demo běží na tomhle Raspberry Pi“ (ukázat RPi). Pilot za 4 týdny.
9. **Čísla + co dál:** shoda s expertními labely (A), 9 % k revizi, 500 hospitalizací za X s, předstih alertů (B),
   poctivě: syntetická data, další krok = validace na reálných datech on-premise. Poděkování FN Brno.

## Demo skript (nacvičit 2×, mít záložní video!)
| Čas | Akce | Co říct |
|---|---|---|
| 0:00 | Fronta | „500 hospitalizací. Lékař otevře jen těchhle 46 – seřazené podle toho, kde si AI není jistá.“ |
| 0:20 | Otevřít SYN-0008 | „Stupeň V, jistota 90 %. Hospitalizace jako EKG – každá špička je komplikace, výška = stupeň.“ |
| 0:40 | Klik na citaci | „Každý stupeň má důkaz – klik a vidím přesně tu větu v dekurzu.“ |
| 0:55 | CDC žebřík | „Proč V a ne IVb? Úmrtí D+20 – tady. Proč IVb? MODS – tady.“ |
| 1:10 | ▶ Přehrát den po dni | „Dokumentace přibývá den po dni. D+4 ráno: alert – sekrece z drénu, horečka, hypotenze – podezření na píštěl. Lékař to zapsal o X hodin později.“ |
| 1:40 | SYN-0003 | „Tady AI váhala: 0 nebo I? Lékař jedním klikem rozhodne a napíše proč. Jde to do audit stopy.“ |
| 2:00 | FHIR / config | „Výsledek jde jako FHIR do NIS. A když klinik změní pravidlo – tady je YAML – přepočítá se to celé za sekundy.“ |
| 2:20 | RPi | „A tohle všechno běží na Raspberry Pi. Bez cloudu. V nemocnici s lokálním LLM.“ |

## Q&A příprava (pravděpodobné otázky poroty)
- *Jak víte, že je to správně?* → shoda s expertními labely (číslo), citace ověřené proti zdroji, nejisté jde k lékaři.
- *Co když text chybí / je vágní?* → abstence („neurčeno“), alternativy, příznak `underdocumented` (dekurzy vs zpráva).
- *Funguje to na jiné chirurgii?* → obecné detektory zásahů nezávislé na pankreatu + test na jiném oboru (A).
- *Proč ne jen LLM?* → literatura: LLM chybuje na IIIa/IIIb, IVa/IVb; pravidla jsou auditovatelná, LLM extrahuje.
- *Kolik to stojí / HW?* → pravidla na RPi; LLM 1 GPU server; pilot 4 týdny (`docs/12_ON_PREMISE.md`).
- *GDPR / AI Act?* → data neopustí nemocnici, podpůrný nástroj, audit, DPIA před pilotem.
- *Jak se to učí?* → opravy → návrhy změn pravidel (schvaluje člověk) + few-shot příklady pro LLM; žádné tiché přeučení.

## Záloha
- Video demo (OBS/QuickTime, 2:30) v `presentation/demo.mp4` (nedávat do gitu, jestli > 50 MB → odkaz).
- Web funguje i bez API (demo data). Laptop s lokálním `uvicorn` + `npm run start` jako plán C.
