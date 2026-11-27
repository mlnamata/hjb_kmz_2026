# Otázky na mentora / zadavatele (FN Brno)

> Odpovědi zapisuj PŘÍMO sem pod otázku (`**Odpověď:** ...`) a pushni. Ostatní Claudy to čtou.
> Pokud odpověď mění pravidlo → uprav `config/cdc_rules.yaml` a napiš do commitu `rules:`.

## 🔴 Kritické (blokují práci)
1. **Labely:** Dataset (500 syntetických případů) neobsahuje CDC stupně. Dostaneme labely pro train? Kdy, v jakém formátu (CSV `case_id,grade`)? Label je per pacient (nejvyšší stupeň) nebo per komplikace?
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
