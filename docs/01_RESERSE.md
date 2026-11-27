# Rešerše: vítězové a poučení (HJB 2024/2025, Rakathon 2025/2026, literatura)

> Stav k 27. 11. 2026. Některé weby nemocnic (fnbrno.cz, med.muni.cz, mou.cz, fnusa.cz) nešly z vývojového prostředí
> načíst, fakta jsou z vyhledávání a z oficiálních stránek rakathon.cz / hackjakbrno.cz. Co je „neověřeno“, je tak označené.

## Hack jak Brno
**2026 (náš ročník):** 27.–29. 11. 2026, FN u sv. Anny, 48 h, start pá 13:00, výsledky v neděli. Zadání jsou přímo z nemocnic.
Vedle hlavních cen je **samostatná soutěž InterSystems** (vlastní zadání a ceny, představení v pá 15:45:
developer.intersystems.com/intersystems-challenge-at-hack-jak-brno-2026/, stránku se nepodařilo načíst, **ověřit na místě**).

**2025 (28.–30. 11. 2025, LF MU, cca 120 účastníků, 17 výzev, ceny > 100 000 Kč):**
| Místo | Tým | Výzva (zadavatel) | Řešení |
|---|---|---|---|
| 1. | **Na jedné vlně** | X-Face (FN Brno) | webkamera + až 500 bodů obličeje → hodnocení mimiky, vzdálená diagnostika obrny lícního nervu |
| 2. | **MEDIBIT** | Sarkom FastTrack (MOÚ) | web app pro zrychlení cesty pacienta k léčbě sarkomu |
| Cena InterSystems | **Voltavian** | StructREP (MOÚ, radiologie) | **plugin do prohlížeče, který zjednodušuje práci v NIS** |

**2024 (1. ročník):** vítězem byla **aplikace zvyšující účinnost antibiotik** (podle tiskové zprávy LF MU; detaily neověřeny).

**Poučení z HJB:**
- Vyhrávají řešení, která **sedí do reálného workflow lékaře** a jdou rovnou ukázat živě (webkamera, plugin do NIS).
- Zadavatel z FN Brno vyhrál i loni (X-Face) → FN Brno umí věci převzít a stojí o použitelnost.
- InterSystems oceňuje **integraci do nemocničních systémů a interoperabilitu (FHIR)** → náš FHIR R4 Bundle + Provenance.

## Rakathon (stejný organizátor: Insane Business Ideas s.r.o.)
**2026 (16.–18. 10., Praha + Brno + Ostrava, ~500 účastníků, ceny 100/50/25 tis. Kč):**
| Místo | Tým | Projekt | Poznámka |
|---|---|---|---|
| 1. | 404: tumor not found | **KOMPACS** – komparátor PACS | automatizace dohledání a sdílení snímků mezi nemocnicemi (Motol) |
| 2. | **ICU (Ostrava)** | **ONTRA – Oncology Trace** | **nejbližší naší výzvě**, viz níže |
| 3. | MediBit | Cesta pacienta | koordinace pacienta systémem (VZP) |
| InterSystems + Asseco | Korex | MedTeam | |
| VZP | RationAI | MammoInvite | |

**ONTRA (2. místo) – vzor, ze kterého si bereme principy:**
- Nestrukturovaná onkologická dokumentace → formulář Národního onkologického registru + **FHIR R4 transaction Bundle**
  (Patient, Condition, Observation, Procedure, Organization, Endpoint).
- **Každé pole má doslovnou citaci + stranu + skok na zdroj** jedním klikem. Chybějící = „Nenalezeno“, konflikt = „Ke kontrole“.
  **„Hodnota se nikdy neprezentuje jako ověřená bez důkazu.“** → u nás `Evidence.verified`, `abstain`, `needs_review`.
- **Lokálně, bez cloudu:** VLM NuMarkdown-8B přes vLLM na GPU, **fallback bez GPU: Tesseract + pravidla** → u nás pravidla offline + lokální LLM.
- Klinické cross-checky (pohlaví × dg, lateralita, uzliny, TNM) → u nás konzistence katalog × detektory × dekurzy („mezi řádky“).
- Generátor syntetických dat se známou pravdou + šum (překlepy, rozpory). Výsledek 93,4 % polí, **0 tichých chyb**.
- Odhad dopadu v hodinách a úvazcích (25 000 h/rok ≈ 15 FTE) → u nás odhad času na klasifikaci a podílu případů k revizi.
- Docker, REST API, testy, běží uvnitř nemocniční sítě.

**2025 (1. ročník, 11.–13. 4. 2025, 29 týmů):** 1. Pixel Predators – **RadioProtect** (AI odhad toxicity radioterapie z CT, navázali
spolupráci s FN Motol); cena hackerů Commited to Care (plánování vyšetření); 3. místo + Novartis Award FIT ČVUT (predikce
recidivy karcinomu prsu na syntetických datech ÚZIS).

**Poučení z Rakathonu:** porotě se líbí (1) **dohledatelnost ke zdroji**, (2) **lokální běh / data neopustí nemocnici**,
(3) konkrétní **standard** (FHIR, registr), (4) **kvantifikovaný dopad** pro nemocnici, (5) jasné „co ještě chybí“ (poctivost).

## Literatura k CDC + LLM
- **Warmer et al., JMIR 2026;28:e92407** – zero-shot klasifikace komplikací z propouštěcích zpráv (játra, 650 případů 2010–2024),
  open-weight modely acc 0,749–0,775 (nejlepší **Qwen3-235B** 0,775), proprietární (GPT-5.1, Gemini 3 Pro) na 50 případech ~0,78
  pro jemný stupeň a **0,98 pro binární** (komplikace ano/ne). Slabé na IVa/IVb. Plný text nešel načíst (PMC13545534).
- **Staubli et al., Ann Surg 2024** – GPT-4 na propouštěcích zprávách, κ = 0,92 proti lidem.
- Urologie (Urol Oncol 2024) – GPT-4 jen **37,4 %** shoda stupně CDC → samotné LLM bez struktury selhává.
- Preprint (JMIR AI, 2026) – automatizace **CCI** strukturovaným promptem: shoda CCI 97 %, κw 0,99 pro nejvyšší stupeň.
- **Dindo, Demartines, Clavien 2004** (6 336 pacientů) – definice stupňů. **Slankamenac 2013** – CCI.
- **ISGPS 2016** – biochemický únik ≠ pankreatická píštěl; POPF B/C; DGE A/B/C.

**Závěr pro nás:** LLM samotné dělá chyby právě na hranicích (IIIa/IIIb, IVa/IVb). Strukturovaná extrakce
(zásah, anestezie, orgány) + deterministické mapování + citace + nejistota je přesně to, co literatura doporučuje,
a zároveň to, co chce zadavatelka (transparentnost, HITL).

## Zdroje
- hackjakbrno.cz · rakathon.cz · submit.rakathon.cz/projects/ontra-oncology-trace
- med.muni.cz (tiskové zprávy HJB 2024/2025) · fnbrno.cz · mou.cz · e-infra.cz (CERIT-SC podpořilo HJB 2025)
- doi.org/10.2196/92407 (JMIR 2026) · Staubli Ann Surg 2024 · assessurgery.com (CCI)
