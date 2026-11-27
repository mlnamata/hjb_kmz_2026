# Záznam ověření (pá 27. 11. 2026, večer)

Co bylo ověřeno spuštěním (ne odhadem), čím a s jakým výsledkem. Co ověřit nešlo, je na konci.

| Oblast | Jak | Výsledek |
|---|---|---|
| Instalace backendu načisto | nový klon + nový venv + `pip install -e .[dev]` | ✅ bez chybějících závislostí |
| Testy | `pytest -q` | ✅ 24 passed |
| Expertní labely (ukázka 9) | `kmz.cli eval` | ✅ 9/9 (acc 1,0) – celé labely čekají na KMZ-080 |
| Determinismus | predikce 500 případů 2× | ✅ shodné s commitnutými (12 s / 500 na notebooku) |
| API | 37 kontrol (TestClient): fronta, detail, replay, review + validace (422), audit, FHIR stavy final/amended, interop, upload, config (nevalidní YAML → 422), 404 | ✅ 37/37 |
| Citace v celém korpusu | 4 448 citací (komplikace, alerty, rizika, žebřík) | ✅ všechny doslova ve zdroji, platné offsety, odstavec v Evidence ID sedí |
| 30min změna přes API | `PUT /config/rules` (biochemický únik → I) + vypnutí alertů | ✅ 21 případů 0 → I, přepočet 19 s; alerty 0 |
| LLM vrstva | mock Anthropic API + mock Ollama (29 kontrol): SDK parametry (`betas`, `fallbacks`, `output_config`, cache 1 h), tvar požadavku, ověření citací, vymyšlená citace → flag + jistota ≤ 0,5, ensemble shoda/neshoda, výpadek → pravidla, batch request | ✅ 29/29 (skutečné volání modelu neproběhlo – není klíč) |
| FHIR R4 validace | HAPI FHIR 7.4 validator offline (R4 core), 6 bundlů vč. režimu MDTcore | ✅ **0 errorů**; zbylá varování = best practice (narrative, performer) a rozšiřitelné číselníky (AIAST, kategorie) |
| MDTcore – odstavce | **jejich** `split_paragraphs` na 12 625 našich dokumentech | ✅ identické (91 545 odstavců) |
| MDTcore – ID | **jejich** `parse_evidence_id` / `resource_type_for_id` + patch z `docs/14` | ✅ 1 132/1 132 Evidence ID, 5 078/5 078 resource ID (bez patche 0 – očekávané) |
| R.U.Ch. | hub `npx -y github:mlnamata/RUCh` + 2 agenti, celý postup z `docs/13` | ✅ vč. blokace cizí oblasti, zákazu self-approve, odmítnutí falešné citace |
| Web | `tsc`, `next build`, Playwright e2e live + demo + mobil 390 px | ✅ 29/29 (po opravě zvýraznění překrývajících se citací) |
| `sync.sh` | sandbox: souběžné pushe 2 agentů, tajemství v souboru i v obsahu (klíč, invite link, id_rsa) | ✅ rebase OK, tajemství zablokována |
| `backup.sh` | sandbox | ✅ branch `backup/…` |
| `update.sh` (RPi) | sandbox: změna configu → restart; **rozbitý main → rollback**; **živá změna config/ → pauza**, po commitu pokračuje | ✅ |
| `setup.sh` + `doctor.sh` | čistý klon, cesta bez systemd (kontejner) | ✅ 33 s, doctor 12 PASS / 0 FAIL |
| systemd jednotky | `systemd-analyze verify` | ✅ bez varování (po přesunu tunelu do skriptu) |
| Tunel | skript s falešným `cloudflared` | ✅ URL zachycena; bez cloudflared jasná chyba |
| Odkazy v dokumentaci | 73 relativních odkazů | ✅ 0 rozbitých |
| Tajemství | aktuální strom + celá historie gitu | ✅ 0 nálezů |
| Issues ↔ TASKS.md | 57 issues vs. řádky TASKS | ✅ 0 nesouladů |

## Chyby nalezené ověřením a opravené
1. `ruch_setup.sh` vracel exit 1 při úspěchu → opraveno.
2. Zkratky dokumentů kolidovaly s MDTcore (`lab` = DiagnosticReport, `hosp` = náš Encounter) → `labm`, `hzp`.
3. Klik na citaci nezvýraznil text, když se citace překrývaly → slučování úseků v `DocViewer`.
4. Demo fronta nabízela 500 případů, ale detail jen 33 → demo fronta jen s detaily.
5. Systemd `ExecStart` rozbaloval `$u` → URL tunelu by byla prázdná → logika v `tunnel_service.sh`.
6. `.env.example` s komentáři na řádku hodnoty → systemd by předal nevalidní `KMZ_ANCHOR_DATE` → komentáře zvlášť.
7. `update.sh` by při rozbitém main restartoval do chyby → testy + rollback; při reinstalaci zůstal ve špatném adresáři → subshell.
8. `update.sh` by přepsal živou změnu pravidel z API (upozornil audit týmu) → pauza, dokud se změna necommitne.
9. `sync.sh` hlídal jen názvy souborů → přidána kontrola obsahu (API klíče, tokeny, R.U.Ch. kódy).
10. FHIR: přidán `effectiveDateTime`, standardní kategorie Condition, ořez mezer v Provenance.

## Co ověřit NEŠLO (a proč)
- **Skutečné volání Claude / Ollama** – v prostředí není API klíč ani model → KMZ-012/013 (A).
- **Zápis do skutečného IRIS for Health** – nebyl k dispozici IRIS server → KMZ-061 (F).
- **Oficiální HL7 validator** – blokované `packages.fhir.org`; náhradou HAPI validator s přibalenými definicemi R4.
- **systemd na RPi a Cloudflare tunel naživo** – kontejner nemá systemd a `trycloudflare.com` je blokované → ověří Claude na RPi (`doctor.sh`).
- **`gh_setup.sh`** – `gh` je zde omezené na vyhledávání → spustí člověk (KMZ-089).
