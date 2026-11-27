# Technický popis: nasazení on-premise ve FN Brno (s lokálním LLM)

> Povinný výstup dle zadavatelky: „kompletní aplikace s technickým popisem, jak lze realizovat on premise v nemocnici,
> například s lokálním LLM“. Tento dokument je podklad pro slide i pro odevzdání. Data nikdy neopustí síť nemocnice.

## 1. Architektura
```
 ┌──────────────────────── Síť FN Brno (bez přístupu do internetu) ─────────────────────────┐
 │                                                                                           │
 │  NIS (Medicalc/Akord/…) ──export dokumentů──► KMZ Ingest ──► KMZ Core (FastAPI, Python)   │
 │   HL7 v2 / FHIR / XML          (cron/real-time)   │   • parser, pravidla CDC (YAML)        │
 │                                                    │   • signály + alerty                   │
 │                                                    │   • audit log (PostgreSQL)             │
 │                                                    ├──► Lokální LLM server (GPU)            │
 │                                                    │    vLLM / Ollama, open-weight model    │
 │                                                    │    (Qwen3 / Llama / Mistral, 8–32B)    │
 │                                                    └──► FHIR server (InterSystems IRIS for  │
 │                                                         Health / HAPI) ◄── REDCap, registry │
 │  Lékař ── prohlížeč ── KMZ Web (Next.js, statický build za reverse proxy, SSO/AD) ◄────────┘
 └───────────────────────────────────────────────────────────────────────────────────────────┘
```
Hackathonové demo je **stejná architektura v malém**: KMZ Core běží na Raspberry Pi (důkaz, že pravidlová vrstva
nepotřebuje GPU ani cloud), web je statický build (Vercel jen kvůli porotě, v nemocnici nginx).

## 2. Komponenty a minimální HW
| Komponenta | Technologie | HW | Poznámka |
|---|---|---|---|
| KMZ Core | Python 3.11+, FastAPI, uvicorn | 2 vCPU, 4 GB RAM (běží i na RPi 5) | pravidla: ~30 ms/případ |
| Lokální LLM | **vLLM** (produkce) nebo **Ollama** (pilot) | 1× GPU 24–48 GB (L40S / A6000 / RTX 4090) | model 8–32B, 4-bit/8-bit kvantizace |
| DB audit | PostgreSQL (pilot: SQLite) | sdílený DB server | append-only audit tabulka |
| FHIR | InterSystems IRIS for Health / HAPI FHIR | existující | Bundle transaction (PUT), Provenance |
| Web | Next.js statický export za nginx | stejný server jako Core | SSO (AD/Keycloak) |
| Kontejnery | Docker Compose → (později) Kubernetes | | air-gapped image registry |

**Volba lokálního modelu:** literatura (JMIR 2026) ukazuje open-weight modely na úrovni ~0,75–0,78 zero-shot.
U nás LLM **nerozhoduje stupeň**, jen strukturovaně extrahuje zásah, anestezii a orgány a cituje. Stačí proto menší
model (Qwen3-8B/14B, Llama-3.x-8B, Mistral-Small) se **structured output** (JSON schema, v Ollama `format`, ve vLLM
`guided_json`). Rozhodnutí o stupni dělají pravidla. Bez GPU systém funguje dál v režimu „jen pravidla“.

## 3. Datové toky a bezpečnost
1. **Ingest:** NIS → export dokumentů hospitalizace (stejný XML formát jako dataset, nebo FHIR DocumentReference).
   Real-time: po každém novém dekurzu přepočet signálů (alert), po propuštění finální návrh stupně.
2. **Zpracování:** parser → pravidla → (volitelně) lokální LLM → ensemble → návrh + důkazy + nejistota.
3. **Revize:** lékař v dashboardu potvrdí, opraví (s důvodem) nebo označí jako nejasné → audit log.
4. **Výstup:** FHIR Bundle (Condition, Observation CDC, DetectedIssue, Provenance) → NIS / registr / REDCap.
- **Data neopouští nemocnici.** Žádné volání cloudových API (v konfiguraci `KMZ_LLM_PROVIDER=ollama|vllm`).
- **Pseudonymizace** pro výzkumné exporty (REDCap, CCI statistiky).
- **Audit:** kdo, kdy, co, verze modelu a pravidel (hash YAML), důvod opravy. FHIR `Provenance` (author = Device, verifier = lékař).
- **Přístup:** SSO + role (lékař, výzkumný tým, admin pravidel). Změna pravidel jen pro roli „admin pravidel“,
  verzovaná v gitu a s 4-eyes schválením.
- **Prompt injection:** klinický text je data, ne instrukce. LLM nemá nástroje ani přístup k síti; výstup je jen JSON
  podle schématu a citace se ověřují proti zdroji (`verify_quote`).

## 4. Regulace (stručně)
- **Podpůrný nástroj (clinical decision support), ne diagnostika.** Primární použití = **kvalita péče a výzkum/registr**
  (retrospektivní klasifikace), nikoli léčebné rozhodnutí. Alerty jsou informativní, vypínatelné, s důkazem.
- **GDPR:** zpracování v rámci nemocnice, účel = kvalita péče/registr; DPIA před pilotem (`gdprgard-compliance:dpia`).
- **EU AI Act / MDR:** při použití čistě pro kvalitu a výzkum mimo léčebné rozhodnutí se pravděpodobně nejedná o
  zdravotnický prostředek; pokud by alerty ovlivňovaly léčbu, je nutné posoudit MDR (třída IIa) a AI Act (high-risk).
  Doporučení: pilot jako výzkumný/kvalitativní nástroj (`eu-ai-governance:classify-ai-risk` pro slide).

## 5. Nasazení – krok za krokem (pilot na 1 oddělení, ~4 týdny)
| Týden | Krok |
|---|---|
| 1 | VM v síti FNB, Docker Compose (Core + Postgres + web), napojení na export z NIS (dávkově 1× denně) |
| 2 | GPU server + vLLM s vybraným modelem, validace na historických případech (retrospektivně, s labely registru) |
| 3 | Pilot: 2–3 lékaři revidují návrhy; měříme čas/případ, shodu, podíl oprav, předstih alertů |
| 4 | FHIR integrace (IRIS/HAPI), REDCap export, vyhodnocení, rozhodnutí o rozšíření |

**Metriky pilotu:** čas na klasifikaci 1 hospitalizace (dnes ručně: čtení desítek stran) · shoda s lékařem ·
podíl případů k revizi · předstih alertů v hodinách · počet „mezi řádky“ nálezů (nedokumentované komplikace).

## 6. Docker Compose (návrh – připraví role C)
```yaml
services:
  core:   { build: ./backend, env_file: /etc/kmz.env, ports: ["8000:8000"], depends_on: [db, llm] }
  llm:    { image: vllm/vllm-openai, command: ["--model", "<model-z-interniho-registru>"], deploy: { resources: { reservations: { devices: [{capabilities: [gpu]}] } } } }
  db:     { image: postgres:16, volumes: ["pg:/var/lib/postgresql/data"] }
  web:    { image: nginx, volumes: ["./web/out:/usr/share/nginx/html:ro"] }
volumes: { pg: {} }
```
(vLLM se v KMZ volá přes vlastní provider; Ollama je podporovaná už teď: `KMZ_LLM_PROVIDER=ollama`.)
