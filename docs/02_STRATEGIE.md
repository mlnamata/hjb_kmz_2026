# Strategie: jak vyhrát „Komplikace mezi řádky“

## Jedna věta
**„Asistent, který přečte 30 stran hospitalizace za lékaře, navrhne stupeň Clavien–Dindo s důkazem v textu, sám řekne,
kde si není jistý, a varuje o hodiny dřív, než komplikaci někdo zapíše. Běží v nemocnici, bez cloudu.“**

## Proč vyhrajeme (diferenciace)
1. **Neuro-symbolický přístup: „LLM čte, pravidla rozhodují.“** Stupeň vždy jde vysvětlit jako zásah → stupeň
   (YAML čitelný pro klinika). To je přímo princip CDC („ne co se stalo, ale jak razantně se to řešilo“).
2. **Transparentnost ve 3 vrstvách:** citace v textu (ověřené) → **CDC žebřík** (proč ne vyšší / nižší) → reasoning trace.
3. **Human-in-the-loop, který se učí:** fronta podle nejistoty (jen ~9 % případů k revizi), oprava jedním klikem
   s důvodem → audit → **návrh úpravy pravidla** (příběh SYN-0003: model sám řekl „0 nebo I?“, expertka řekla 0,
   pravidlo upraveno, 36 podobných případů zmizelo z fronty).
4. **„Mezi řádky“ doslova:** porovnáváme propouštěcí zprávu s dekurzy a op. protokoly. Když je v dekurzech reoperace,
   ale ve zprávě „průběh komplikován infektem rány“, nástroj to označí (`underdocumented`).
5. **EKG hospitalizace:** vizuální jazyk výzvy (křivka se špičkou). Výška špičky = stupeň, barva = stupeň,
   čárkovaně = nejisté, trojúhelník = alert. **Replay den po dni** ukazuje, kdy by se rozsvítil alert.
6. **On-premise ready:** pravidla běží offline na Raspberry Pi (důkaz: celé demo jede z RPi), LLM vrstva je lokální
   (Ollama/vLLM), **FHIR R4** s Provenance pro NIS (InterSystems IRIS for Health). Viz `docs/12_ON_PREMISE.md`.
7. **Změna za 30 minut:** klinik změní pravidlo v YAML a vše se přepočítá. Demo to ukáže živě.

## Priority (MoSCoW) – co musí být v demu
**MUST (pá večer):** fronta · detail s citacemi · stupeň + jistota + alternativy · potvrdit/opravit/nejasné + audit ·
EKG timeline · replay · alerty s důkazem · FHIR export · běží na Vercelu + RPi · fallback demo data.
**SHOULD (so):** LLM shrnutí hospitalizace (5 vět s citacemi) · přehled oddělení (CCI, podíl ≥ IIIa v čase) ·
návrhy úprav pravidel z oprav lékařů · lokální LLM ukázka (Ollama) · validace FHIR · robustnost na jiném oboru.
**COULD:** klávesové zkratky revize · nahrání XML za běhu · export do REDCap · tmavý režim na projektor · „zeptej se případu“ (Q&A s citacemi).
**WON'T:** trénování vlastního modelu (není compute ani čas), reálná data.

## Demo scénář (3 minuty v pitchi) → podrobně v `docs/07_PREZENTACE.md`
1. Fronta: „Z 500 hospitalizací musí lékař otevřít jen ~46 (9 %), seřazené podle nejistoty.“
2. SYN-0008: stupeň V, EKG se špičkami, klik na citaci → zvýrazněný text v dekurzu, CDC žebřík.
3. Replay: přehraj den po dni → alert D+4 „podezření na píštěl“ s důkazy (sekrece z drénu, horečka, hypotenze).
4. SYN-0003: „model váhal 0 vs I“ → lékař opraví s důvodem → audit → pravidlo.
5. Živá 30min změna (pokud proběhla): ukázat diff YAML a přepočet.
6. FHIR Bundle → „takhle to jde do NIS“. RPi na stole: „celé to běží tady, bez cloudu“.

## Rizika a mitigace
| Riziko | Mitigace |
|---|---|
| Wi-Fi / tunel spadne při pitchi | web má **statická demo data** (funguje bez API) + **záložní video** + lokální běh na laptopu |
| LLM API nedostupné / drahé | pravidla jsou primární, LLM jen druhý názor; ensemble padá zpět na pravidla |
| Overfit na šablony syntetiky | obecné detektory zásahů + testy na jiném oboru (role A) + poctivě říct v pitchi |
| Merge konflikty 4 Claudů | vlastnictví souborů, `scripts/sync.sh`, malé commity, STATUS po sekcích |
| 30min změna rozbije main | změna jen v YAML + `pytest` + backup branch před změnou |
| Porota nečte malé písmo | velký stupeň, kontrast, testovat na projektoru |

## Čísla do pitche (aktuální – aktualizovat!)
- 500 hospitalizací za ~14 s na laptopu (pravidla), na RPi doplní C.
- Shoda s expertními labely: **9/9** na ukázce (celé labely → role A doplní accuracy, macro-F1, matici).
- K revizi jen **46/500 (9 %)** případů. Ostatní mají návrh s vysokou jistotou a důkazem.
- Alerty: zachytí **~92 % komplikací ≥ II**, falešné alerty u ~12 % pacientů, předstih: **doplní B** (ladit!).
