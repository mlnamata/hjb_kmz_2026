# Otázky na mentora / zadavatele (FN Brno)

## ✅ ODPOVĚDI Anny Winklerové (pá 27. 11., 18:59–19:07) – PLATÍ PŘEDNOSTNĚ
1. **Labely dodány:** `labels.csv` (středník): `pseudonym;operation;dindo_clavien;grade;dindo_clavien_raw;_sex;_age_at_op`.
   `dindo_clavien` 0–7 = 0, I, II, IIIa, IIIb, IVa, IVb, V. Label je **per pacient (nejvyšší stupeň)**, `dindo_clavien_raw` = textový popis.
   Ukázka 9 řádků: `data/labels_sample.csv`. **Celý soubor dát do `data/labels.csv`** → `python -m kmz.cli eval --labels ../data/labels.csv`.
2. **Stupeň 0 existuje** („bez komplikací“). Mírná nauzea, která odezněla spontánně = **0** (SYN-0003).
3. Syntetická data vznikla z anonymizovaných reálných dat. **Reálná data nebudou.** Předpoklad nasazení **on-premise ve FNB**.
4. **Srovnání s baseline se NEDĚLÁ. Cílem není překonat procenta z paperu.** Cíl: pomoct lékaři a personálu
   **transparentně klasifikovat** komplikace, **vizualizovat hospitalizaci**, **zprostředkovat rozhodovací proces**,
   **Human in the Loop**… **„Be original.“**
5. **Výpočetní kapacitu pořadatel nemá.**
6. **Odevzdává se:** dashboard pro lékaře + kompletní aplikace + **technický popis, jak to realizovat on-premise
   v nemocnici (např. s lokálním LLM)** → `docs/12_ON_PREMISE.md`.

---

> Odpovědi zapisuj PŘÍMO sem pod otázku (`**Odpověď:** ...`) a pushni. Ostatní Claudy to čtou.
> Pokud odpověď mění pravidlo → uprav `config/cdc_rules.yaml` a napiš do commitu `rules:`.

## 🔴 Kritické (blokují práci)
1. ~~**Labely:**~~ (zodpovězeno výše) Dataset (500 syntetických případů) neobsahuje CDC stupně. Dostaneme labely pro train? Kdy, v jakém formátu (CSV `case_id,grade`)? Label je per pacient (nejvyšší stupeň) nebo per komplikace?
   **Odpověď:**
2. **Evaluace:** Posíláme predikce (formát?), nebo pouštíte náš kód na unseen data? Bude unseen set jiná chirurgická specializace ve stejném XML formátu?
   **Odpověď:**
3. **Cloud LLM:** Smíme posílat (syntetická) data do cloudového LLM (Claude API)? Nebo musí běžet lokálně? Jaký model + prompt počítá lokální zero-shot baseline – dostaneme ho?
   **Odpověď:**
4. **Stupeň 0:** Je „bez komplikace“ samostatná třída? (Zadání: I–V; ~50 % dat je bez komplikace.)
   **Odpověď:**

## 🟠 Sporné hranice
5. Biochemický únik z drénu bez klinického dopadu (ISGPS 2016): 0 nebo I?  **Odpověď:**
6. „Mírná nauzea, odezněla spontánně“: I nebo 0?  **Odpověď:**
7. Plánovaný pobyt na ORIM „k monitoraci“: komplikace? (my: NE, není IV)  **Odpověď:**
8. Paralytický ileus + prokinetika: I nebo II? Endoskopická hemostáza bez zmínky o anestezii: IIIa?  **Odpověď:**
9. Časové okno: do propuštění, nebo 30/90 dní vč. rehospitalizací? (`window_end` = D+30)  **Odpověď:**
10. Chcete i seznam všech komplikací + CCI? Příponu „d“ (následky při propuštění)?  **Odpověď:**

## 🟡 Produkt a hodnocení
11. Kdo a kdy nástroj používá (vizita / propouštění / data manager pro REDCap)? Export do REDCap?  **Odpověď:**
12. Alerty: přijatelná míra falešných poplachů? Nejdůležitější časné signály u pankreatu (amyláza v drénu, CRP > ?)?  **Odpověď:**
13. Pitch: délka, live demo povinné?, deadline, co odevzdat (repo/video/slidy)?  **Odpověď:**
14. „Změna od klinika“: kdy zhruba, jakého typu (nové pravidlo / třída / typ dokumentu)?  **Odpověď:**
15. Počítá se FHIR/InterSystems řešení i do speciální ceny InterSystems?  **Odpověď:**
