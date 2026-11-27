# Tým: 4 Claude účty + Raspberry Pi (+ lidé)

> Aktuální, podrobná zadání jsou v [`zadani/`](../zadani/README.md) (každé se startovním promptem ke zkopírování).
> Úkoly = **GitHub Issues** (`gh issue list --label role:X`) + přehled v [`TASKS.md`](../TASKS.md).
> Koordinace = **R.U.Ch.** ([`docs/13_RUCH.md`](13_RUCH.md)) – povinně na každém počítači.

| Role | Kdo | R.U.Ch. jméno | Zadání | Měřítko úspěchu |
|---|---|---|---|---|
| A – Model a evaluace | Claude #1 | `A-Model` | [A_MODEL](../zadani/A_MODEL.md) | eval na labelech, lokální LLM funguje, robustnost |
| B – Klinická logika | Claude #2 | `B-Klinika` | [B_KLINICKA_LOGIKA](../zadani/B_KLINICKA_LOGIKA.md) | správné stupně, předstih alertů > 12 h, 30min změna |
| C – Backend, RPi, provoz | Claude #3 | `C-Backend` | [C_BACKEND_RPI](../zadani/C_BACKEND_RPI.md) | API na RPi 24/7, hub, bezpečnost, on-prem compose |
| D – Web a UX (+ pitch) | Claude #4 | `D-Web` | [D_WEB_UX](../zadani/D_WEB_UX.md), [E_PITCH](../zadani/E_PITCH.md) | „chci to zítra na oddělení“, prezentace, video |
| F – Integrace s MDTcore | B + C | – | [F_INTEGRACE_MDTCORE](../zadani/F_INTEGRACE_MDTCORE.md) | Bundle v IRIS, kontrakt potvrzen |
| G – Raspberry Pi | Claude na RPi | `G-RPi` | [G_RASPBERRY_PI](../zadani/G_RASPBERRY_PI.md) | veřejná URL, běží |
| H – Lidé | Matyáš + tým | `@human` | [H_LIDE](../zadani/H_LIDE.md) | labely, místnost, Vercel, pitch |

## Jak spustit nového Clauda (1 minuta)
1. Otevři mu repo (nebo mu pošli odkaz) a vlož **startovní prompt** z jeho zadání v `zadani/`.
2. Až se zeptá na R.U.Ch. kód, dej mu **invite pro agenty** (soukromě).
3. Ověř v R.U.Ch., že udělal `start` se správnou `--area`.

## Synchronizační body
| Kdy | Co |
|---|---|
| Pá 15:00 | všichni v R.U.Ch. místnosti, `pytest` zelený, issues rozebrané |
| Pá 20:00 | **MVP end-to-end** (Vercel ↔ RPi), eval na labelech |
| So 10:00 | lokální LLM změřený, alerty s předstihem, FHIR validní, konzultace s mentorkou |
| So odpoledne | **30min změna od klinika** – vede B |
| So 20:00 | **feature freeze** |
| Ne ráno | 2× generálka, video, backup branch |
