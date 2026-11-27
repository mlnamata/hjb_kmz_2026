# Harmonogram (48 h) – ověřit deadline odevzdání a délku pitche u organizátorů!

| Kdy | A – MODEL | B – KLINICKÁ LOGIKA | C – BACKEND + RPi | D – WEB + PITCH |
|---|---|---|---|---|
| **Pá 13–15** | setup, LLM smoke test na 5 případech | otázky mentorce, pravidla dle odpovědí | RPi setup.sh, tunel | Vercel deploy, projít UI |
| **Pá 15–20** | eval na celých labelech, matice | alerty: předstih > 0 h, falešné < 10 % | cache startu, URL do STATUS | UI polish, EKG, replay |
| **Pá 20** | ✅ **MVP end-to-end** (Vercel ↔ RPi), všichni ověří | | | |
| **Pá 20–24** | lokální LLM (Ollama) na 30 případech | FHIR validace | backup.sh, monitoring | přehled oddělení (CCI) |
| **Noc** | spát ≥ 4 h na střídačku (rozbitý main ráno = horší než chybějící feature) | | | |
| **So 8–12** | LLM shrnutí hospitalizace (5 vět s citacemi) | robustnost jiný obor (s A) | docker-compose on-prem | prezentace v1 |
| **So odp.** | ⚠️ **30min změna od klinika**: B vede, ostatní stop a pomáhají (`docs/09_ZMENA_30MIN.md`) | | | |
| **So 14–20** | čísla do slidů | návrhy pravidel z oprav | stabilita, logy | demo skript, video |
| **So 20** | 🧊 **feature freeze**: jen bugfixy, texty, čísla | | | |
| **Ne ráno** | generálka 2×, backup branch, záložní video, nabité RPi + powerbanka | | | |

Pravidelně: každé 2 h `./scripts/backup.sh` (C), každý commit přes `./scripts/sync.sh`, STATUS aktualizovat po každém milníku.
