# STATUS – každý edituje JEN svou sekci (konflikty!)

Formát: `- [x] hotovo`, `- [ ] rozpracováno`, `!! blokuje`, `@X: vzkaz pro roli X`.

## Společné
- R.U.Ch. hub: _doplní C (adresa hubu smí sem, KÓD MÍSTNOSTI NE)_
- Úkoly: GitHub Issues (`gh issue list`), přehled TASKS.md
- Veřejná URL API (RPi): _doplní C_
- Web (Vercel): _doplní D_
- Labely od zadavatele: **ANO** – ukázka `data/labels_sample.csv` (9 řádků, pravidla 9/9). Celý soubor → `data/labels.csv` (!! doplnit)
- Baseline: **zadavatel ji NEPOČÍTÁ** – cílem je dashboard + HITL + on-prem (viz docs/11_OTAZKY_MENTOR.md)

## A – MODEL
- [ ] LLM na 30 případech vs silver
- [ ] few-shot + prompt tuning
- [ ] robustnost (jiná specializace)
- [ ] ensemble predikce 500 (batch)

## B – KLINICKÁ LOGIKA
- [x] pravidla v1 (katalog 29 komplikací + obecné detektory) – 22 testů
- [x] signály v1: zachytí 92 % komplikací ≥ II, falešné alerty 12 % pacientů, medián předstihu ~0–3 h (NUTNO LADIT)
- [x] FHIR Bundle v1 (Patient, Encounter, Procedure, Condition, Observation, DetectedIssue, RiskAssessment, Device, Provenance, DocumentReference)
- [ ] odpovědi mentora -> pravidla
- [ ] validace FHIR

## C – BACKEND + RPi
- [x] FastAPI v1 (fronta, detail, replay, review+audit, FHIR, upload, config hot-reload, feedback.csv)
- [ ] RPi systemd + auto-update + tunel
- [ ] cache predikcí pro rychlý start

## D – WEB + PITCH
- [x] kostra Next.js (fronta, detail, review, fallback demo data)
- [ ] EKG vizualizace + replay
- [ ] prezentace
