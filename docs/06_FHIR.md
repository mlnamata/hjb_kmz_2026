# FHIR R4 export (interoperabilita, cena InterSystems)

Endpoint: `GET /cases/{id}/fhir` → `Bundle` typu `transaction` (PUT s deterministickými UUID, takže jde poslat opakovaně).
Kód: `backend/kmz/fhir.py`.

| Resource | Obsah | Proč |
|---|---|---|
| Patient | pseudonym (case_id), pohlaví, věk při operaci (extension) | bez identifikátorů |
| Encounter | hospitalizace (IMP), období | kontext |
| Procedure | indexová operace + reoperace (typ, druh) | IIIb důkaz |
| DocumentReference | zdrojové dokumenty, na které vedou důkazy (text base64) | dohledatelnost |
| Condition | každá komplikace, `evidence.detail` → DocumentReference, citace v `note` | strukturovaná komplikace |
| Observation | CDC stupeň komplikace (`focus` → Condition) + celkový stupeň (komponenty: CCI, jistota AI, návrh AI) | výstup pro registr |
| DetectedIssue | alerty včasného varování (signály + důkazy, předstih) | real-time |
| RiskAssessment | rizika při příjmu | prevence |
| Device | AI model + verze, poznámka „podpůrný nástroj“ | transparentnost |
| Provenance | author = Device, **verifier = lékař** (po revizi), entity = zdroje | **audit / HITL** |

**Stav Observation:** `preliminary` (návrh AI) → `final` (lékař potvrdil) → `amended` (lékař opravil, hodnota = oprava).
**Kódování:** CDC stupeň = vlastní CodeSystem `…/fhir/CodeSystem/clavien-dindo` (0, I, II, IIIa, IIIb, IVa, IVb, V);
kód pozorování SNOMED CT 789279006 (převzato z MII / Senologie IG, **ověřit**). Datum: relativní D+N → kotva `KMZ_ANCHOR_DATE`.

## Validace (role B)
```bash
curl -s localhost:8000/cases/SYN-0008/fhir > /tmp/b.json
# HL7 validator (Java): java -jar validator_cli.jar /tmp/b.json -version 4.0.1
# nebo POST na HAPI test server / InterSystems IRIS for Health FHIR endpoint (transaction)
```
**InterSystems:** IRIS for Health Community (Docker) má FHIR server, Bundle jde POSTnout na `/fhir/r4`. Ověřit zadání
InterSystems výzvy na místě (pá 15:45) – možná chtějí konkrétní použití IRIS (FHIR SQL Builder, Interoperability).
