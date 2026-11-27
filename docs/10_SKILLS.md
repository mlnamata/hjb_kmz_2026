# Skills a nástroje (pro všechny Claude instance)

Skills z Matyášova účtu (jsou-li dostupné i v ostatních účtech; pokud ne, řiď se popisem):

| Skill | Kdo | Na co |
|---|---|---|
| `claude-api` | A | **vždy** před psaním/změnou LLM kódu (model ID, structured outputs, caching, batches) |
| `anthropic-skills:orchestrace-modelu` | všichni | koordinace více modelů/agentů (Matyášův skill) |
| `anthropic-skills:dovymysleni-zadani`, `anthropic-skills:doptani-pri-nejasnosti` | všichni | dotáhnout zadání, ptát se mentorky |
| `frontend-design:frontend-design`, `uxkin:no-ui-slop` | D | UI, které nevypadá jako „AI slop“ |
| `vectorlab-ux-skills:*` (spacing, typography, loaders, empty-states, errors, verbs, keyboard, viewports) | D | detailní UX pravidla |
| `a11y-enforcer:a11y-check`, `a11y-enforcer:contrast` | D | přístupnost a kontrast (projektor!) |
| `dataviz` | D, A | grafy, matice záměn, rozložení stupňů, CCI v čase |
| `design-skills:design-critique`, `website-design:web-review` | D | review dashboardu před pitchem |
| `anthropic-skills:pptx` | D | prezentace (.pptx) |
| `engineering:testing-strategy`, `code-review`, `simplify` | B, C | testy, review před velkým pushem |
| `securitymaxxing:llm` | A | prompt injection v klinickém textu, bezpečné zpracování výstupu LLM |
| `securitymaxxing:ship-check` | C | před veřejným demem (CORS, config zápis, tajemství) |
| `gdprgard-compliance:dpia` | D (slide) | DPIA pro on-prem nasazení |
| `eu-ai-governance:classify-ai-risk` | D (slide) | klasifikace dle AI Act (podpůrný nástroj) |
| `run` | všichni | spustit app a udělat screenshot (ověření změn) |
| `graphify` | volitelně | knowledge graph dokumentace / kódu (Matyášův CLAUDE.md) |
| `anthropic-skills:deep-research` | A | literatura k CDC + LLM, pokud bude potřeba |

## Externí nástroje
- **Ollama** (lokální LLM, `KMZ_LLM_PROVIDER=ollama`), **vLLM** (produkce on-prem).
- **HL7 FHIR validator** / HAPI FHIR / **InterSystems IRIS for Health Community** (Docker) pro validaci Bundle.
- **Cloudflare quick tunnel** / **Tailscale Funnel** (veřejná URL pro RPi).
- **Playwright** (je předinstalovaný v Claude Code cloud prostředí) pro screenshoty a e2e test webu.
