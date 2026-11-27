# Zadání E – Pitch, prezentace, video (Claude #4 + lidé)

## Startovní prompt
```
Jsi zodpovědný za pitch týmu PULZ (Hack jak Brno 2026, „Komplikace mezi řádky“). Repo: https://github.com/mlnamata/hjb_kmz_2026.
R.U.Ch.: start "pitch" --area "presentation/ docs/07_PREZENTACE.md". Úkoly: gh issue list --label role:E.
Přečti ZADANI.md (§0, §5–§7, §10), docs/07_PREZENTACE.md, docs/00_ZADANI.md (kritéria poroty), docs/01_RESERSE.md (co vyhrávalo).
Skills: anthropic-skills:pptx, dataviz, eu-ai-governance:classify-ai-risk, gdprgard-compliance:dpia.
```

## Cíl
Porota (lékaři) musí po 5 minutách odpovědět „ano, chci to zítra na oddělení“. Příběh pacientky → živé demo → jak to
funguje transparentně → HITL, který se učí → on-prem ve FNB → čísla → co dál.

## Úkoly
- **KMZ-050 Slidy v1** podle `docs/07_PREZENTACE.md` (9 slidů), vizuál výzvy, screenshoty z živého webu, `presentation/PULZ.pptx`.
- **KMZ-051 Čísla:** jen z `results/` a `/stats` (A, B, C). Žádné „TBD“, žádné neověřené číslo.
- **KMZ-052 Demo skript + 2 generálky** na čas (limit ověří lidé, KMZ-084). Kdo mluví, kdo kliká.
- **KMZ-053 Záložní video** 2–3 min (screen recording dema), přehrává se offline z laptopu.
- **KMZ-054 Q&A** – 10 otázek a odpovědí do `docs/07` (jak víte, že je to správně; jiný obor; GDPR; HW; proč ne jen LLM…).
- **KMZ-055 Slide on-prem** – architektura z `docs/12`, HW, lokální LLM, pilot 4 týdny, GDPR/AI Act (podpůrný nástroj).

## Povinné momenty v pitchi (z kritérií)
Klik na citaci → zvýraznění · „AI si není jistá: 0 nebo I?“ → oprava s důvodem → audit · replay → alert dřív než zápis
(číslo předstihu) · změna pravidla za 30 min (pokud proběhla) · RPi na stole („běží to tady, bez cloudu“) · FHIR/MDTcore.
