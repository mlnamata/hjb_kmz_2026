@AGENTS.md

# Doplněk pro Claude Code
- Pravidla, nástroje a pracovní cyklus jsou v `AGENTS.md` (importováno výše). **R.U.Ch. a `gh` jsou povinné.**
- Svou roli a úkoly najdeš v `zadani/` a `gh issue list --label role:<A|B|C|D|E|F|G|H>`.
- R.U.Ch. skill: `node .ruch/ruch.mjs skill --project` (nainstaluje skill do `.claude/skills/ruch`), nebo
  Claude Code plugin `/plugin marketplace add mlnamata/RUCh`.
- Skills podle role: `docs/10_SKILLS.md` – hlavně `claude-api` (A), `frontend-design` + `uxkin:no-ui-slop` + `dataviz` (D),
  `anthropic-skills:pptx` (E), `code-review` / `securitymaxxing:*` (C), `graphify` (všichni).
- Běžíš v Claude Code na webu (cloud)? Host R.U.Ch. hubu a tunel RPi musí být povolené v síťovém nastavení prostředí.
