---
name: morning-brief
description: Generate an English morning brief for re-onboarding into finance — WSJ/Bloomberg/Morning Brew style, terse, macro+equities focus
---

# Morning Brief skill

See `.claude/commands/morning-brief.md` for the full workflow.

This skill is the **learning-mode** sibling of `dw-today`. Use it when the user wants a short, scannable, English-language briefing they can read alongside their morning news intake (WSJ, Bloomberg Daybreak, Morning Brew).

Differences vs `dw-today`:
- English output (dw-today is Chinese)
- Terser (target 90-second read, not full report)
- "What to read" + "Add to rep list?" sections oriented at building reading habits
- Designed to also run unattended via the 6am GitHub Actions cron (`.github/workflows/morning-brief.yml`), which emails the data-only version

Voice rules live in `config/morning-brief.yaml` under `voice:` — apply them when filling WebSearch sections.
