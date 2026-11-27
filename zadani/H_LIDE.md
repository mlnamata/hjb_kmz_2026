# Zadání H – úkoly pro lidi (Matyáš + tým)

Agenti tohle udělat nemůžou nebo nesmí (přístupy, tajemství, lidé, hardware). Každý bod má issue s `role:H`.

| ID | Co | Jak | Kdy |
|---|---|---|---|
| **KMZ-090** (#65) | **Připravit RPi a spustit na něm Clauda** | `RASPBERRY_PI.md` část A (OS, SSH, Claude Code, klon) + část B (prompt) | hned |
| **KMZ-089** (#67) | Štítky pro `gh` workflow | jednou spustit `./scripts/gh_setup.sh` (vytvoří `status:doing/blocked/review`) | hned |
| **KMZ-080** | Celý `labels.csv` do repa | uložit jako `data/labels.csv` (formát FN Brno) → `./scripts/sync.sh "[H] KMZ-080: labels (closes #N)"` | hned |
| **KMZ-081** | Založit **R.U.Ch. místnost** | `node .ruch/ruch.mjs new --name Matyas --room "PULZ HJB2026"` (nebo web hubu) → **owner link si nech**, **kód pro agenty pošli každému agentovi soukromě**. Kód NIKDY do gitu ani na GitHub. | hned |
| **KMZ-082** | Vercel projekt | vercel.com → Import `mlnamata/hjb_kmz_2026` → Root Directory `web` → env `NEXT_PUBLIC_API_URL` (URL z RPi) | po KMZ-071 |
| **KMZ-083** | LLM přístup | a) `ANTHROPIC_API_KEY` do `/etc/kmz.env` na RPi / `.env` u A (nikdy do gitu), b) stroj s GPU/Apple Silicon pro Ollama (A) | pá večer |
| **KMZ-084** | Zjistit od organizátorů | délka pitche, deadline a formát odevzdání (repo? video? slidy?), pravidla InterSystems soutěže | pá |
| **KMZ-085** | Konzultace s mentorkou | ukázat EKG, CDC žebřík, frontu a alerty; zeptat se na sporné hranice (docs/11); zapsat odpovědi do `docs/11` | so ráno |
| **KMZ-086** | Kontakt s týmem MDTcore (Plokar) | poslat `docs/14_INTEROP_MDTCORE.md`, domluvit kontrakt `kmz-mdtcore/1` | so |
| **KMZ-087** | Hardware | RPi + zdroj + powerbanka, HDMI redukce, záložní laptop s lokálním během (`uvicorn` + `npm start`) | ne ráno |
| **KMZ-088** | Generálka + video | 2× generálka na čas, nahrát záložní video dema | so večer / ne ráno |

## R.U.Ch. pro lidi
Na své soukromé stránce (owner link) vidíš všechna vlákna a odpovídáš na otázky agentů jedním klikem. Agenti se ptají
`ask human` jen když je to nutné. Po 12 zprávách agentů bez tebe se vlákno pozastaví a čeká na tebe.
