# Hloubkový audit implementace, logických chyb a WAU vylepšení

> Doplňuje `docs/15_PLAN_IMPLEMENTACE.md` a `docs/17_UKOLY_PODKLAD.md`.
> Vzniklo na základě křížové kontroly všech `.md` dokumentů, PDF zadání, **poznámek řečníka v `data/challenge/vyzva_prezentace.pptx`**,
> pravidel v `config/*.yaml`, 500 syntetických XML hospitalizací a aktuálního kódu v `backend/kmz/` a `web/`.
>
> ⚠️ **Review so 28. 11. (kap. 4) část tohoto auditu opravuje.** Neplatí:
> - kap. 2.5 (conformal): škrtnuto
> - WAU 3 „přepočet pod 0,5 s“: naměřeno 10,2 s
> - WAU 4 „DRG & Epikríza Guard“: škrtnuto
> - rozlišení „prostý BL vs. BL s prodlouženou drenáží“ v kap. 2.1: na datech neověřitelné
>
> Platí kap. 4.

---

## 1. Shrnutí: Dává současný směr a architektura smysl?

**Strategicky ANO – směr je zvolený výborně.**
Po pátečním upřesnění zadavatelky Anny Winklerové (`docs/11_OTAZKY_MENTOR.md`) tým správně opustil honbu za procenty na 30 syntetických šablonách a postavil řešení na tom, co porota skutečně hodnotí (*„Chtěl bych to zítra na oddělení?“*):

1. **Neuro-symbolické jádro („LLM čte a cituje → deterministická pravidla/strom rozhodují → lékař potvrzuje fakta“)** přímo řeší hlavní selhání čistých LLM ze studie Warmer et al. (JMIR 2026) na hraničních stupních IIIa/IIIb a IVa/IVb a dává 100% ověřitelné citace bez tichých halucinací.
2. **Vědomé zamítnutí slepých uliček** (fine-tuning na 500 šablonových případech, GraphRAG, JEPA, volné agentní smyčky) šetří čas a brání přeučení.
3. **Provozní odolnost dema** (statický JSON fallback ve `web/public/demo/`, contract-first `schemas.py` ↔ `types.ts`, lokální běh pravidel na Raspberry Pi + FHIR R4 Bundle) chrání tým před výpadkem Wi-Fi či API při pitchi.

Při kontrole reálného chování kódu nad 500 XML soubory se ale ukázalo **7 závažných logických problémů a rozporů**, které by mohly při živém demu nebo dotazech chirurgů v porotě způsobit problém. Všechny jsou níže detailně rozebrané včetně přesného řešení a promítnuté do `docs/15_PLAN_IMPLEMENTACE.md` a `docs/17_UKOLY_PODKLAD.md`.

---

## 2. Odhalené logické problémy a skryté chyby v kódu a plánu

### 2.1 Skutečná příčina 21 chyb `I → 0` (T02) + rozpor mezi `cdc_rules.yaml` a `llm.py`
- **Co tvrdil původní audit:** Pravidla prý nechytají mírné komplikace stupně I (*BL, PONV+NGS, subfebrilie, ionty, ileus, serom*).
- **Empirická realita v datech (`data/processed/predictions_rules.jsonl`):**
  Pravidla **už teď chytají** všechny ostatní mírné komplikace:
  - `seroma`: 11 výskytů celkem (6× jako nejvyšší stupeň `I`, 5× překryto vyšší komplikací)
  - `ileus_paralytic`: 22 celkem (9× stupeň `I`)
  - `nausea_ngs`: 22 celkem (15× stupeň `I`)
  - `hypokalemia`: 14 celkem (11× stupeň `I`)
  - `subfebrile`: 18 celkem (13× stupeň `I`)
  - Součet: `6 + 9 + 15 + 11 + 13 = 54` případů stupně `I`.
  **Všech 21 chyb `I → 0` tvoří jediná položka:** `biochemical_leak` (celkem 31 výskytů, z toho u **21 případů** jde o jedinou komplikaci: `54 + 21 = 75` případů tř. `I` v `labels.csv`, `309 − 21 = 288` případů tř. `0`).
- **Dvě pasti, na které si dát pozor v T02:**
  1. **Rozpor s promptem v `backend/kmz/llm.py:107`:** V `SYSTEM_PROMPT` je natvrdo napsáno: *„Biochemický únik z drénu bez klinického dopadu (ISGPS 2016) není komplikace (0).“* Pokud role B v `config/cdc_rules.yaml` přepne biochemický únik s prodlouženou drenáží na `I` a role A neupraví prompt v `llm.py`, ensemble se rozhádá (`rules_llm_disagree`) na všech 31 případech!
  2. **Klinická podstata (udělat z toho přednost!):** Podle ISGPS 2016 biochemický únik (dříve POPF A) není pravá píštěl (`0`), ale pokud si vyžádal **ponechání drénu déle než obvykle** (např. `SYN-0014`: *„drén ponechán do D+9“*), registr FN Brno ho kóduje jako odchylku od běžného průběhu (`I`). Pravidlo má rozlišit *prostý BL* vs. *BL s prodlouženou drenáží* (nebo ho využít pro WAU demo živé úpravy pravidla – viz kap. 3.2).

---

### 2.2 Slepá skvrna v `between_lines()` maže stupně `I` a `II` při Replayi i bez propouštěcí zprávy
- **Kde:** `backend/kmz/rules.py:200`:
  ```python
  strong = [h for h in hits if cdc.rank(h[1]) >= cdc.rank("IIIa") and h[0] != "death"]
  ```
- **Proč je to problém:**
  1. **Replay po dnech (`until_hours`, T14):** Během hospitalizace (např. D+5) ještě neexistuje `INP.ZaverecnaZprava` (ta vzniká až v den propuštění). `classify()` proto padá čistě na `between_lines()`. Protože `between_lines()` ignoruje vše pod `IIIa`, **všechny komplikace stupně I a II během přehrávání hospitalizace zmizí (`grade = "0"`)**!
     - *Ověřený důkaz:* U `SYN-0010` má pacient D+2 paroxysmus FiS léčený amiodaronem (`II`), v dekurzech D+4 i D+5 se píše *„Po amiodaronu obnoven SR, pokračuje p.o. Cordarone“*, ale volání `c.until(120)` (D+5) vrací `grade = "0"` a `complications = []`!
  2. **Test bez propouštěcí zprávy (`komplikace-CDC.md`, kap. 6):** Po odebrání `INP.ZaverecnaZprava` spadne recall na třídách `I` a `II` (130 z 212 komplikovaných pacientů!) na **0 %**.
- **Jak to opravit (T02 / T29):**
  - V `between_lines()` povolit detekci stupňů `II` (terapeutická ATB mimo profylaxi, pooperační transfuze, PN mimo prosté překlenutí, amiodaron, terapeutický somatostatin) a jednoznačných zásahů stupně `I` v pooperačních `INP.Epikriza` (rozpuštění rány u lůžka, opětovné zavedení NGS, terapie prokinetiky/antiemetiky, substituce K), zatímco běžnou pooperační analgezii/profylaxi filtrovat lokální exkluzí.
- **Pozor na opravu mrtvé větve v T20 (`rules.py:195-198`):**
  Nesmí se použít `if excluded(d.text, rules): continue` na celý dokument! V `INP.Epikriza` bývá na konci řádek *„preventivní dávka somatostatinu“* nebo *„k monitoraci“* a o pár řádků výš *„zahájena CVVHDF“*. Exkluze se musí kontrolovat **pouze v lokálním okně (`±120` znaků / stejná věta)** kolem nalezeného zásahu (stejně jako v `ladder()` na ř. 376–378).

---

### 2.3 Čtyři logické chyby ve včasném varování (`signals.py`) a demo scénáři
Ověřeno spuštěním `signals.compute()` na showcase případech:

1. **Hlavní demo případ `SYN-0008` má záporný předstih `-2,8 h`!**
   - V `docs/17_UKOLY_PODKLAD.md` (T14) i `docs/07_PREZENTACE.md` je demo včasného varování napsané na `SYN-0008`.
   - Jenže v XML `SYN-0008` jsou D+1..D+3 úplně klidné (`afebrilní, CRP 50, amyláza z drénu negativní`), na `D+4 11:30` (`107,5 h`) je už hotový `OPE.Protokol` relaparotomie a teprve `D+4 14:20` (`110,3 h`) vzniká záznam příjmu na ORIM, který vyvolá alert → **`lead_hours = -2,8 h`** (varování téměř 3 hodiny *po* reoperaci!).
   - **Řešení:** V demo scénáři a T14 použít pro včasné varování **`SYN-0010`**, kde už `D+5 05:08` (`125,1 h`) naskakuje febrilie + oslabené dýchání + meteorismus, `D+6 07:48` (`151,8 h`) kalná sekrece s amylázou 11 µkat/l + CRP 220 a relaparotomie je až `D+6 20:00` (`164 h`) → **skutečný předstih `+26,7 h` před diagnózou v dekurzu a `+38,9 h` před reoperací**! (`SYN-0008` ponechat jako ukázku stupně `V` a MODS.)
2. **Falešný „předstih +342,8 h“ kvůli neúplnému `documented_terms_for()` (`signals.py:171-184`):**
   - `documented_terms_for()` hledá první zápis lékaře jen přes přesný text katalogu a `reoperation_ga`/`intervention_no_ga`, **ale vynechává `organ_failure` (`cvvhdf`, `upv`, `noradrenalin`), příjem na ORIM i `drugs`**.
   - Důsledek u `SYN-0002`: Pacient má D+6 akutní selhání ledvin a překlad na ORIM se zahájením CVVHDF (`158,3 h`), ale slova *„akutní renální selhání“* zazní až v propouštěcí zprávě D+22 (`540 h`). Alert, který ve skutečnosti přišel až **D+8** (`197,2 h`, tedy **2 dny po zahájení dialýzy!**), tak dostane `lead_hours = 540 - 197,2 = +342,8 h`!
   - **Řešení:** Do `documented_terms_for()` zahrnout vzory `organ_failure`, `mods_patterns`, terapeutické `drugs` (pro komplikace stupně II) a akutní `OPE.Protokol` (`d.hours` reoperace), plus do `signals.yaml` přidat signál oligurie / kreatinin > 180 / zahájení orgánové podpory.
3. **„Zombie alerty“ po reoperaci / na ORIM (alert fatigue):**
   - U `SYN-0008` i `SYN-0010` naskakují po uplynutí `cooldown_hours: 72` další alerty na D+10, D+14, D+17 (`lead_hours = -192 h`), protože v každé denní epikríze na JIP/ORIM se opakuje *„Po relaparotomii… Meronem… CRP 272“*.
   - **Řešení:** Jakmile u pacienta proběhla reoperace/intervence ≥ IIIa nebo leží na ORIM s orgánovou podporou, ztlumit obecné alerty z pokračující léčby (nebo alertovat jen novou kategorii komplikace, např. rannou infekci / uroinfekci).
4. **Únik budoucnosti v Replay API (`service.py:94`):**
   - Při `GET /cases/{id}?until_hours=125` se volá `signals.compute(c, signals.documented_terms_for(self.preds[cid]))`, což použije `self.preds[cid]` ze závěrečné zprávy z budoucnosti a vrátí `first_documented_hours = 151.8` (které nastane až za 27 hodin!).
   - **Řešení:** Při `until_hours != null` buď nevracet `lead_hours` pro události s `first_documented_hours > until_hours`, nebo je v UI jasně označit jako *„retrospektivní vyhodnocení předstihu“*.

---

### 2.4 Rozhodovací strom CDC (T08–T10): chyba přepočtu při přepnutí anestezie, sčítání intubace a duplicita UI
1. **Plochý seznam uzlů rozbije přepnutí `CA → LA`:**
   - V `komplikace-CDC.md` (kap. 3.4) a původním T08 jsou uzly ploché (`intervention_ga`, `intervention_no_ga`). Když má pacient relaparotomii v CA, nastaví se `intervention_ga = yes` a `intervention_no_ga = no`. Pokud lékař v UI přepne `intervention_ga` z `yes` na `no` (*„nebyla v celkové, byla v lokální anestezii“*), algoritmus propadne až na `extra_drugs` (`II`) nebo `0` místo na **`IIIa`**!
   - **Řešení (hierarchická logika uzlů):**
     - `death` (*Zemřel pacient?* `yes → V`)
     - `organ_failure` (*Selhání orgánu s podporou na JIP/ARO?* `yes` → poduzel `multi_organ` *≥ 2 orgány / MODS?*: `yes → IVb`, `no → IVa`, `unknown → IVa` s alt. `IVb`)
     - `intervention` (*Chirurgický, endoskopický nebo RDG zákrok?* `yes` → poduzel `general_anesthesia` *V celkové anestezii?*: `yes → IIIb`, `no → IIIa`, `unknown → IIIa` s alt. `IIIb`)
     - `extra_drugs` (*Farmakoterapie nad rámec st. I – ATB, transfuze, PN, antiarytmika?* `yes → II`)
     - `deviation` (*Odchylka od běžného průběhu – převazy, NGS, ionty, antiemetika, prodloužený drén?* `yes → I`, jinak `0`).
     Díky tomu přepnutí `general_anesthesia: yes → no` deterministicky a klinicky správně změní `IIIb → IIIa`!
2. **Falešné `IVb` kvůli slovu `"intubac"` v `organ_failure.respiratory` (`cdc_rules.yaml:103`):**
   - Každá operace v CA obnáší orotracheální intubaci. Pokud má pacient hemoragický šok (`circulatory`) a jde na sál k relaparotomii v CA, prostá přítomnost slova `intubac` přidá druhý orgán (`respiratory`) → falešné `IVb` místo `IIIb`/`IVa`. Ze vzoru `respiratory` odstranit prosté `"intubac"` (nechat `upv`, `umel[a-z]* plicni ventilac`, `reintubac`, `respiracni selhan`).
3. **Sjednocení UI komponent (`Ladder.tsx` + `DecisionTree.tsx` + `ReviewPanel.tsx`) a přepočet CCI:**
   - Detail případu už má `ReviewPanel` a `Ladder`. Přidání třetího boxu `DecisionTree` by zdvojilo 7 stupňů CDC na jedné obrazovce. **Nahraďte statický `Ladder` interaktivním `DecisionTree`**, kde má každý uzel citaci, kontrafakt (*„Kdyby v LA → IIIa“*) a přepínač `ANO / NE / ?`, který rovnou ukládá strukturovanou revizi a přepočítá i **CCI**.

---

### 2.5 Matematická past v Conformal Prediction (T11)
- Pravidla vracejí jen pár diskrétních hodnot `confidence` (`0.95`, `0.90`, `0.75`, `0.70`). Při rovnoměrném rozdělení `1 - confidence` mezi zbylých 7 tříd dostane každá nezmíněná třída stejnou malou pravděpodobnost – conformal množina pak buď obsahuje jen `{g}` (falešný klid), nebo skokově všech 8 tříd `{0..V}`.
- **Řešení (Ordinální rozdělení pravděpodobnosti):**
  Rozdělit `1 - confidence` přednostně do explicitních `alternatives` a otevřených `unknown` uzlů stromu (např. `0.70` na `IIIa` a `0.24` na `IIIb`) a malý vyhlazovací zbytek (`0.06`) rozložit exponenciálně podle ordinální vzdálenosti `|rank(g) - rank(pred)|`. Pak split conformal na holdoutu vrátí klinicky smysluplné úzké množiny jako `{IIIa, IIIb}` nebo `{0, I}` se zaručeným pokrytím ≥ 90 %!

---

### 2.6 Infrastrukturní a procesní kolize
1. **Rozpor `komplikace-CDC.md` vs. reálné repo:** `komplikace-CDC.md` v rootu zmiňuje adresář `cdc/` a Streamlit (`app.py`), zatímco projekt běží v `backend/kmz/` a Next.js `web/`. V hlavičce `komplikace-CDC.md` je nutné jasně uvést, že závazná struktura souborů je v `CLAUDE.md` a `docs/17_UKOLY_PODKLAD.md`.
2. **Next.js v on-prem Dockeru (T17):** `docs/12_ON_PREMISE.md` navrhuje servírovat `./web/out` přes `nginx`, ale `web/next.config.mjs` nemá `output: "export"` a dynamická routa `/case/[id]` bez `generateStaticParams()` při statickém exportu spadne. V Dockeru použijte `output: "standalone"` (lehký Node runtime), který zvládne i nově nahrané XML případy.
3. **`scripts/sync.sh` blokuje PR větve:** Plán nařizuje pro rizikové změny PR z větve `T12-...`, ale `scripts/sync.sh:8` na jiné větvi než `main` končí s `exit 1`. Pro PR větve používat standardní `git push -u origin <branch>` a `sync.sh` nechat pro přímé commity na `main`.
4. **RPi `deploy/rpi/update.sh` maže živé úpravy YAMLu:** `update.sh` volá každé 2 minuty `git reset --hard origin/main`. Pokud při „30min změně od klinika“ zapíšete pravidla přes `PUT /config/rules`, další push na `main` je na RPi přepíše! Pravidlo: každou trvalou změnu v YAML ihned commitnout do gitu (nebo ukládat runtime override mimo sledované soubory).
5. **Pořadí polí v `backend/kmz/llm.py`:** Pole `reasoning` musí být v `SCHEMA["properties"]` i `required` na **prvním místě** (teď je poslední), aby lokální modely při constrained decodingu nejprve uvažovaly a až poté volily klasifikační enumy.

---

## 3. Šest „WAU momentů“ pro vítězství u klinické i IT poroty

### WAU 1 · „Iatrogenní stopa“ – kauzální řetězec přímo z poznámek zadavatelky (Slide 8)
- **Inspirace přímo ze zadání:** V poznámkách řečníka ke Slide 8 (`vyzva_prezentace.pptx`) Anna Winklerová říká: *„A umí propojit zásah a následek: katetr, horečka, kultivace. To je iatrogenní komplikace, kterou jde odhalit dřív.“*
- **Implementace (T26 + T27):** V `signals.py` a UI poskládat pro každou závažnější komplikaci klikací **4krokový kauzální řetězec**:
  `[Riziko / vstupní zásah (PMK, měkký pankreas, Wirsung ≤ 3 mm)]` ➔ `[Časný signál (febrilie, meteorismus, oligurie)]` ➔ `[Průkaz (kalná sekrece + amyláza, E. coli v moči, CT kolekce)]` ➔ `[Terapeutická reakce → CDC stupeň]`.

### WAU 2 · Multi-track klinická osa pod EKG („30 stran za 3 sekundy“, bez GPU)
- **Problém:** Současná `EkgTimeline.tsx` kreslí jen jednu linku se špičkami komplikací.
- **Implementace (T26 + T27):** Deterministickým regexem nad `INP.Epikriza` vytáhnout denní strukturované hodnoty a vykreslit pod EKG křivku **3 synchronizované klinické pruhy**:
  1. **Pobyt:** barevné úseky `JIP` / `Standardní oddělení` / `ORIM` (okamžitě odhalí neplánovaný překlad zpět na JIP/ORIM).
  2. **Trend zánětu a teploty:** mini-křivka `CRP` (např. u `SYN-0010`: `50 → 220 → 305 → 74`) + body `febrilie ≥ 38 °C`.
  3. **Drény a sekrece:** klidná serózní sekrece vs. červeně zvýrazněná `kalná / hemoragická / bilózní sekrece` nebo zvýšená amyláza.

### WAU 3 · „1 klik lékaře = 21 vyřešených případů“ (Živé učení pravidel + 30min změna za 30 s)
- **Příběh pro živé demo:** Místo prostého tichého přepsání biochemického úniku ukázat na pódiu sílu neuro-symbolického HITL:
  Když lékař opraví uzel (např. *biochemický únik s prodlouženou drenáží* `0 → I`), systém prohledá podobné případy se stejným vzorem/uzlem a nabídne **Batch Impact Preview**:
  *„Stejný klinický vzor se vyskytuje u dalších 20 případů ve frontě. Navrhnout úpravu pravidla (YAML diff)?“* → po schválení přepočet všech 500 hospitalizací pod 0,5 s.

### WAU 4 · „DRG & Epikríza Guard“ – záchrana úhrad pro nemocnici
- **Pro koho:** Šéf IT nemocnice a management FN Brno.
- **Implementace (T29):** Rozšířit příznak `underdocumented` (kdy v dekurzech/op. protokolu je závažný zásah ≥ II/IIIa, ale v `INP.ZaverecnaZprava` chybí nebo je vágní) o:
  1. **1-klikový návrh chybějící věty do propouštěcí epikrízy** s přesným dnem, výkonem a citací.
  2. **Upozornění pro kódování CZ-DRG** (chybějící vedlejší diagnóza pooperační komplikace `T81.x` / výkon reoperace či orgánové podpory znamená pro nemocnici ztrátu úhrady v řádu desítek až stovek tisíc Kč na případ).

### WAU 5 · 1-Click Export do REDCap vedle FHIR R4
- **Důkaz z dat:** Každé XML v datasetu obsahuje element `<REDCap dg="C250" op_date_start="D+0" .../>` – klinika si vede výzkumný registr v **REDCapu**.
- **Implementace (T28):** Přidat endpoint `GET /export/redcap.csv` a tlačítko v UI, které vyexportuje lékařem potvrzené případy přesně ve struktuře pankreatického registru (`pseudonym`, `operation`, `dindo_clavien` 0–7, `grade`, `cci`, `dindo_clavien_raw`, `verified_by`, `verified_at`). **FHIR R4 + InterSystems IRIS** cílí na bonus InterSystems a integraci s NIS; **REDCap CSV** lze na klinice používat doslova v pondělí ráno.

### WAU 6 · „Smart Clinical Digest“ pro bleskový a přesný lokální LLM offline
- **Implementace (v rámci T05):** V `llm.case_to_prompt()` deterministicky odfiltrovat `PAC.Anamneza` (100% eliminace falešných úmrtí z rodinné anamnézy *„otec zemřel“*), ze závěrečné zprávy oříznout duplicitní anamnézu a dlouhý výpis min/max laboratoří na konci a z klidných dekurzů vynechat opakující se hlavičky.
- **Dopad:** Zkrácení promptu z ~5 000 tokenů na **~1 000–1 400 tokenů** → 3–4× rychlejší lokální inference na notebooku bez internetu (6–12 s místo minuty) a vyšší přesnost citací u 7B–14B modelů.

---

## 4. Review so 28. 11.: ověření spuštěním kódu nad 500 případy

> Směr dává smysl a audit výše je z velké části správný. Plán ale měl díry, které by rozbily hlavní demo, a na zbývající čas byl příliš široký. Nic v kódu se neměnilo, jen se měřilo.
> Reference: `data/labels.csv` na měřicím počítači nebyl, proto se jako reference použila pravidla s BL přepnutým na I. Podle auditu to odpovídá expertním labelům a počty sedí (479/500 = 0,958, všech 21 rozdílů je `0 → I`).

### 4.1 Naměřeno
| Měření | Výsledek |
|---|---|
| Shoda s referencí, plná dokumentace | 479/500 (po opravě BL bude 500/500) |
| Totéž s **prázdným katalogem** | 479/500, úplně stejné → závislost není na katalogu, ale na struktuře propouštěcí zprávy („PRŮBĚH HOSPITALIZACE“, řádky D+N) |
| **Bez propouštěcí zprávy** | **365/500 = 0,73**; stupeň I 0/75, II 0/55, V 0/2, IIIa 27/30 |
| Replay SYN-0010 ve 120 h a 150 h | stupeň 0 |
| Replay SYN-0010 ve 170 h | IIIb, ale jistota 0,15 a `abstain=True` |
| Příznak `underdocumented` v plném režimu | 0× z 500 |
| Fronta k revizi | 46 případů: 43× stupeň I, 3× IIIa, všechno sporné položky katalogu |
| Hodnoty jistoty | jen tři: 0,95 (288×), 0,9 (166×), 0,7 (46×) |
| Klasifikace 500 případů | 10,2 s na notebooku (na RPi výrazně víc) |
| Alert před prvním doloženým zásahem ≥ IIIa (práh 4,0) | 14 ze 79 případů (18 %) |

Měřicí skripty: `audit_check.py`, `lead_sweep.py` (v dočasné složce jiné session; do repa je přesune T34).

### 4.2 Logické problémy, které audit výše neuvedl
1. **Replay se při první komplikaci zdrží stupně.**
   - Bez závěrečné zprávy se každá nalezená komplikace označí jako `underdocumented` (kritický příznak, −0,35) a přičte se pokuta za chybějící zprávu (`rules.py:291-322`). Vrchol dema tak ukáže „model stupeň nepřiděluje“.
   - Oprava má dva řádky: při `rep is None` příznak ani pokutu nedávat. → **T29 (P0, M1)**
2. **„DRG & Epikríza Guard“ nemá na čem běžet.** Příznak, na kterém stojí, nesvítí u žádného z 500 případů. Částka „desítky až stovky tisíc Kč“ není ničím podložená a před kliniky je riskantní. → **škrtnuto, včetně kroku 2:05 v demo skriptu**
3. **Závislosti úkolů byly špatně.**
   - T14 chtěl „ve 130 h vrací II“, což vyžaduje T29, ale závisel jen na T26.
   - T29 závisel na T08 bez důvodu a byl P1/M2, přitom na něm stojí celý replay.
   - T26 a T29 míchaly P0 opravy s velkými novými funkcemi. → **opravy zůstaly v T26/T29 (M1), funkce jsou v T30 a T31**
4. **T02 a demo „1 klik = 21 případů“ se vylučují.** T02 opraví BL v sobotu dopoledne, takže při demu už nebude co opravovat.
   - → `config/demo_before.yaml` se starým pravidlem a v demu se ukáže přechod (T31).
   - Rozlišení prostého BL a BL s prodlouženou drenáží na datech ověřit nejde, protože všech 21 izolovaných BL má label I. Stačí `grade: I`, `borderline: ["0"]` a otázka na mentorku (`docs/11`, otázka 5).
5. **Dev/holdout podle hashe pseudonymu není nezávislý holdout.**
   - Obě půlky obsahují stejných ~30 šablon, takže vyjde stejné číslo a falešný klid.
   - Poctivá trojice čísel je: **s propouštěcí zprávou · bez ní · jiný obor (T19)**. Samotných 100 % na syntetice bude na pódiu vypadat jako overfit.
6. **Conformal triáž (T11) by byla prázdná.**
   - Při třech hodnotách jistoty a přesnosti ~100 % vyjdou samé jednoprvkové množiny a `needs_review = len(grade_set) > 1` frontu vyprázdní.
   - Garance pokrytí se navíc nepřenáší na reálná data. Věta „zaručené pokrytí 90 %“ je nejrizikovější věta pitche.
   - → **škrtnuto.** Množina stupňů se odvodí deterministicky z otevřených uzlů (neznámá anestezie dá `{IIIa, IIIb}`) a „IV/V vždy k revizi“ je jeden řádek.
7. **Ensemble odporuje heslu „LLM čte, pravidla rozhodují“.**
   - `ensemble.py:37` bere stupeň od toho, kdo si víc věří, a LLM si jistotu hlásí sám, takže rozhoduje LLM. T08 měl u uzlů zdroj `llm`, ale žádný úkol neříkal, jak je LLM plní.
   - → **T07:** ze schématu vyhodit `grade`, `overall_grade` a `confidence`. LLM vrací jen fakta (zásah, anestezie, orgány, citace) a stupeň počítá stejná funkce jako u pravidel.
8. **Strom má být na komplikaci, ne na pacientovi.**
   - Stupeň CDC je vlastnost komplikace a CCI se počítá ze všech komplikací. Pacientský strom neumí říct, které komplikaci se po přepnutí uzlu změnil stupeň, ani zachytit dva zákroky (jeden v LA, druhý v CA).
   - T10 chtěl stejnou logiku podruhé v TypeScriptu. Stačí poslat z backendu hotovou tabulku kontrafaktů a na webu jen vybírat.
   - Přepnutí uzlu musí zapsat stejný záznam revize jako `ReviewPanel`, jinak opravu `final_grade` v `service.py:77` neuvidí. → **T08, T09, T10**
9. **Předstih alertů je slabší, než plán tvrdil.** SYN-0010 je jeden z mála případů, kde alert přijde dřív. Medián ve `/stats` je nepoužitelný, protože chyba ze SYN-0002 postihuje všech 15 případů IVa (medián „+388 h“). → **T26: měřit proti času zásahu**
10. **„Přepočet 500 případů pod 0,5 s“ neplatí.** Naměřeno 10,2 s jen na klasifikaci, na RPi víc. `PUT /config` navíc přepočítává i signály. → **T31: náhled dopadu počítat jen pro případy, kde se změněný vzor vyskytuje**
11. **Rozsah.** M2 měl 19 úkolů a do freeze zbýval zhruba den.
    - **Škrtnuto:** T11 (conformal), T23, T24, DRG půlka T29, T13 (dokud InterSystems nepotvrdí bonus, stačí export Bundle).
    - **Zmenšeno:** T06 na 1–2 modely.
12. **`data/labels.csv` musí ještě dnes nahrát ten, kdo ho má.** Blokuje T02, T03 a regresní gate. Čas „~8 s“ pro lokální LLM v demo skriptu zatím nikdo nezměřil.

### 4.3 Vylepšení pro WAU moment (nahrazují WAU 3 a WAU 4)
| WAU | Proč | Úkol |
|---|---|---|
| **Přepínač „zakryj propouštěcí zprávu“** | Doslovné předvedení názvu výzvy: stupeň jen z dekurzů. Dnes 0,73, po opravě `between_lines` to bude **hlavní poctivé číslo prezentace**. Cesta v kódu už existuje, stačí parametr. | T29, T32 |
| **Dva čtenáři, jeden rozhodčí** | Pravidla a lokální LLM vedle sebe na úrovni faktu, každý se svou citací („pravidla: anestezie neuvedena · LLM: ‚výkon v CA‘“). Neshoda ve faktu pošle případ do fronty. Nejistota je pak vlastností případu, ne šablony. | T07 |
| **Křivka předstih vs. falešné alerty** s posuvníkem prahu | Přesně to, co zadání chce slovy „měříme předstih, ne F1“. Klinik si práh zvolí sám, čímž splňuje i požadavek „alerty jdou ztlumit“. Tabulka (skupina „stupeň 0“ zatím obsahuje i 21 případů BL): práh 4,0 → 3,6 % FP / 18 % předstih · 3,0 → 9,1 % / 25 % · 2,5 → 16,8 % / 43 %. | T26, T33 |
| **Náhled změny pravidla před uložením** | „Klinik přijde se změnou, máte 30 minut“ je jistá událost. Proto P0 a nezávislé na T09. Pokrývá i „1 klik = 21 případů“. | T31 |

### 4.4 Pořadí na sobotu
1. Nahrát `data/labels.csv`.
2. Opravit `between_lines` pro I/II a pokuty v replayi (T29).
3. Opravit výpočet předstihu a měřit ho proti času zásahu (T26).
4. Strom na úrovni komplikace s tabulkou kontrafaktů (T08).
5. Náhled změny pravidla (T31).
6. LLM jako extraktor faktů (T07).
7. Vizuální pruhy pod EKG (T30, T27).
