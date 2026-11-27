# Data: syntetický dataset FN Brno (500 hospitalizací, pankreatická chirurgie)

`data/raw/synthetic/SYN-XXXX_documents_content.xml`, 500 souborů, ~15 500 znaků textu na případ (11–28 tis.).
Syntetická data vznikla z anonymizovaných reálných dat. Labely: `data/labels_sample.csv` (9 ř.), celé `data/labels.csv` (doplnit).

## Struktura XML
```
<PatientDocuments>
  <Operation op_start="D+0 09:30:00" op_end=… window_start="D-2…" window_end="D+30…" DTPrijeti=… DTPropusteni=…>
    <REDCap dg="C250" op_date_start="D+0" …/>                 ← diagnóza (MKN-10), čas operace
    <Document TypDokumentu="INP.Epikriza" Reason="…" DateStart="D+3 06:42:00">
      <Metadata><Item Key="DateTimeofDocument">D+3 06:42:00</Item>…</Metadata>
      <Note>decoded utf-8 | metadata only - no document attachment | retrieve failed…</Note>
      <Content>…text…</Content>
```
**Čas je relativní k operaci** (`D+0` = den operace). Parser převádí na `day` a `hours` (`backend/kmz/parser.py`).

## Typy dokumentů (počty přes všech 500)
| Typ | n | Obsah | Význam pro CDC |
|---|---|---|---|
| INP.Epikriza | 6802 | denní dekurzy (subj., obj., bilance, drény, lab., plán, pobyt JIP/ORIM) | **signály, zásahy „mezi řádky“** |
| AMB.Karta | 2767 | jen metadata | nic |
| AMB.Zaznam | 2034 | indikační komise, přijetí, **předanestetické vyšetření (ASA)** | rizika při příjmu |
| RCP.Lek | 1028 | recepty (ATC, dávkování) | ATB při propuštění |
| PAC.Anamneza | 1000 | anamnéza (2× duplicitně) | rizika; **pozor RA: „otec zemřel“** |
| RIS.Nalez | 623 | RTG/CT/UZ nálezy (text i v metadatech) | kolekce, absces, insuficience |
| INP.HospZprava | 620 | metadata hospitalizace; >500 = **další hospitalizace / překlad** | readmise, ORIM |
| INP.PrijmaciZprava | 561 | přijetí (TK, TF, T, BMI); i **příjem na ORIM** | IV |
| OPE.Protokol | 537 | op. protokoly; **37 případů má 2. operaci** (reoperace) | **IIIb** (meta: OperaceTyp=akutní) |
| INP.ZaverecnaZprava | 500 | **propouštěcí zpráva, sekce PRŮBĚH HOSPITALIZACE** | hlavní zdroj |
| PAC.Alergie, LAB.* | 390, 364 | alergie, kultivace (hemokultura, moč) | infekce |

Operace: PPPD 409, distální pankreatektomie se splenektomií 48, Whipple 43. Reoperace: relaparotomie (lavage, hemostáza,
revize anastomózy, adheziolýza), resutura laparotomie.

## Šablony komplikací v propouštěcích zprávách → stupeň (pravidla v1)
252 případů bez komplikace, 188 s 1 komplikací, 60 se 2. Silver rozložení po úpravě dle expertky:
**0: 309 · I: 54 · II: 55 · IIIa: 30 · IIIb: 25 · IVa: 15 · IVb: 10 · V: 2.**

| n | Fráze (zkráceně) | Stupeň | Pozn. |
|---|---|---|---|
| 36 | mírná nauzea, odezněla spontánně | **0** | rozhodla expertka (SYN-0003) |
| 31 | biochemický únik z drénu bez klinického dopadu | 0 | ISGPS 2016, sporné 0/I |
| 22 | nauzea a zvracení, opakované zavedení NGS, antiemetika | I | label SYN-0001 = I ✔ |
| 22 | prolongovaný paralytický ileus, konzervativně, prokinetika | I | label SYN-0009 = I ✔ |
| 18 | přechodné subfebrilie bez průkazu infekčního fokusu | I | sporné 0/I |
| 17 | absces v subhepatiu, CT navigovaná perkutánní drenáž v LA, ATB | IIIa | label SYN-0004 = IIIa ✔ |
| 14 | hypokalémie, substituce iontů | I | elektrolyty = I |
| 12 | pankreatická píštěl grade B, somatostatin, ATB, drenáž, výživa | II | |
| 12 | porucha evakuace žaludku grade B, NGS, PN | II | PN = II |
| 11 | serom laparotomie, rozpuštění sutury, převazy | I | |
| 10 | insuficience pankreatické anastomózy, relaparotomie v CA | IIIb | |
| 10 | respirační selhání při pneumonii, ORIM, UPV | IVa | |
| 9 | paroxysmus FiS, kardioverze amiodaronem | II | |
| 9 | anemizace, N TU erymasy | II | |
| 9 | pneumonie, ATB | II | |
| 8 | povrchová infekce rány, rozpuštění, ATB | II | |
| 8 | uroinfekce E. coli, ATB | II | |
| 8 | pooperační krvácení, relaparotomie v CA | IIIb | |
| 8 | masivní krvácení, hemoragický šok, embolizace + relaparotomie, UPV, CVVHDF | IVb | |
| 5 | akutní renální selhání, ORIM, CVVHDF | IVa | label SYN-0002 = IVa ✔ |
| 5 | fluidothorax, hrudní drenáž v LA | IIIa | |
| 5 | kolitida C. difficile, vankomycin p.o. | II | |
| 4 | mechanický ileus z adhezí, relaparotomie | IIIb | |
| 3 | dehiscence laparotomie, resutura v CA | IIIb | |
| 3 | krvácení do GIT, endoskopická hemostáza, TU | IIIa | sporné IIIa/IIIb (anestezie neuvedena) |
| 3 | biliární leak z HJA, PTD | IIIa | |
| 2+2 | pankreatická píštěl grade C, septický šok, MODS | IVb / **V** | úmrtí → V (SYN-0008 ✔) |
| 2 | sentinel bleeding, pseudoaneurysma, embolizace | IIIa | |

## Pasti v datech (testy v `backend/tests/test_core.py`)
- „Časné pooperační období na **ORIM k monitoraci**, bez komplikací, D+2 zpět na JIP“ = **není** komplikace (není IV).
- **RA: „otec zemřel“, „matka zemřela“** v anamnéze ≠ úmrtí pacienta.
- **„afebrilní“** obsahuje „febril“. Detekce horečky má lookbehind.
- **Profylaxe:** „ATB profylaxe: cefazolin při úvodu“, „preventivní dávka somatostatinu“ ≠ léčba komplikace.
- **„V celkové anestezii horní střední laparotomie“** je v indexovém op. protokolu → nepočítat jako reoperaci.
- „ZEMŘEL“ case-insensitive se objeví ve 326 souborech (kvůli RA), skutečná úmrtí jsou **2**.
- Negace: „bez nutnosti reoperace“, „amyláza z drénu negativní“, „kultivace negativní“.

## Užitečné nástroje
```bash
python -m kmz.cli show SYN-0008          # rozbor
python -m kmz.cli silver                 # silver labely → data/processed/silver_labels.csv
python -m kmz.cli eval --labels ../data/labels.csv
```
