# Zadání – výzva č. 4 „Komplikace mezi řádky“ (FN Brno, Anna Winklerová)

Zdroj: `data/challenge/vyzva_zadani.pdf`, `vyzva_slides.pdf`, `vyzva_prezentace.pptx` (**včetně poznámek řečníka**, ty říkají nejvíc).

## Úkol
Z nestrukturovaných textů hospitalizace odvodit **stupeň pooperační komplikace podle Clavien–Dindo (CDC)**:
0 · I · II · IIIa · IIIb · IVa · IVb · V. Stupeň pacienta = nejvyšší stupeň za hospitalizaci.

> „Komplikace se neklasifikuje podle toho, **co** se stalo, ale podle toho, **jak razantně** se to muselo řešit.“
> Model nesmí jen hledat klíčová slova („infekce“, „krvácení“), musí pochopit **sled událostí**: co se stalo → co lékař udělal → závažnost.

## Co porota hodnotí (slide 9 + poznámky)
> „Porota nebude počítat F1. Na konci odpoví lékař na jedinou otázku: **chtěl bych to zítra na oddělení?**“

| Kritérium | Co tím myslí (z poznámek) | Jak to plníme |
|---|---|---|
| **Klinický přínos** | šetří čas, kvalita péče, registr | fronta jen nejistých případů (~9 %), CCI, alerty |
| **Originalita** | „vymyslete vlastní“ vizualizaci | EKG hospitalizace, CDC žebřík, replay den po dni |
| **Důvěryhodnost** | **důkazy, nejistota, audit stopa** | citace s ověřením, jistota + alternativy, abstence, audit log, FHIR Provenance |
| **Použitelnost** | bez školení | stupeň + kdy, čitelné do 5 s, oprava jedním klikem |
| **Funkční demo** | živé, ne slidy | Vercel + RPi, fallback demo data, záložní video |

## Tři otázky, na které má dashboard odpovědět (slide 7)
1. **Kde si je AI nejistá a ukáže to?** Návrh stupně s citacemi a mírou jistoty, **nejisté případy na začátek fronty**.
2. **Jak lékař jedním klikem opraví stupeň a proč?** Potvrdit / opravit / nejasné, **každá oprava i s důvodem do audit stopy** a zpět jako zpětná vazba.
3. **Jak vypadá hospitalizace, když nemáte čas číst 30 stran?** Originální vizualizace (inspirace: metro mapa, předpověď počasí, Člověče nezlob se, **EKG**, letová mapa, komiks…).
   „Vtipný obal ano. **Stupeň a čas komplikace musí jít přečíst jednoznačně.**“

## Něco navíc (slide 8): Kdy by se rozsvítil alert?
- **Real time:** dokumentace se do dashboardu přehrává den po dni, jako by se právě psala.
- **Varování dřív, než to lékař zapíše, s důkazem v textu.**
- Zhoršující se stav: horečka, CRP, drén, „zhoršení“, nová ATB. Rizika při příjmu: věk, ASA, diabetes, katetry, předchozí výkony.
- Propojit zásah a následek (katetr → horečka → kultivace = iatrogenní komplikace).
- **„Měříme předstih, ne F1.“** → `lead_hours` v alertech.

## Pravidla (slide 9)
- Podpůrný nástroj, ne diagnostika. · Žádná reálná data bez anonymizace. · **Každý alert s důkazem a jde vypnout.**
- ⚠️ **„Uprostřed hackathonu přijde klinik se změnou. Máte 30 minut.“** → `docs/09_ZMENA_30MIN.md`.

## Upřesnění zadavatelky (pá 19:00) – viz `docs/11_OTAZKY_MENTOR.md`
- Labely jsou k dispozici, **baseline se nesrovnává**, cílem není překonat procenta.
- Cíl: transparentní klasifikace, vizualizace, rozhodovací proces, HITL. **„Be original.“**
- Odevzdává se **dashboard + kompletní aplikace + technický popis on-premise nasazení (lokální LLM)**.

## Formální specifikace (původní, už jen orientačně)
task: text → CDC grade · data: 1000+ případů pankreas FN Brno (dostali jsme 500 syntetických) · method: prompting, few-shot, CoT, ensembling ·
metrics: accuracy, macro-F1, confusion matrix · SOTA: JMIR 2026 (Warmer et al.), zero-shot acc 0,78 / macro-F1 0,75, slabé na IVa/IVb ·
evaluace: (1) přesnost + matice, (2) macro-F1 + **citace důkazu**, (3) **interpretovatelnost (reasoning trace), nejistota/triage
(umí nepřidělit grade), robustnost na jiné specializaci/stylu záznamu**.
