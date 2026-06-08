# Daily Watchlist Protocols

This file is the source protocol for the Daily Watchlist workflow.
Hypothesis Tracker is bundled in this repository as the thesis/evidence layer.

The installer does not copy this file wholesale into the target workspace.
Instead, it appends a short `CLAUDE.md` hint that points Claude Code to:

- `./.claude/commands/dw-today.md`
- `./.claude/commands/dw-import.md`
- `./.claude/commands/ht-new.md`
- `./.claude/commands/ht-status.md`
- `./.claude/commands/ht-trade.md`
- `./.claude/commands/morning-brief.md`
- `./.claude/skills/dw-today.md`
- `./.claude/skills/dw-import.md`
- `./.claude/skills/ht-new.md`
- `./.claude/skills/ht-status.md`
- `./.claude/skills/ht-trade.md`
- `./skills/morning-brief.md`
- `./config/daily-watchlist.yaml`
- `./config/morning-brief.yaml`
- `./config/daily-watchlist-watchlist.md`
- `./config/hypothesis-tracker.yaml`
- `./config/hypothesis-tracker.rules.md`
- `./templates/daily-watchlist-report-template.md`

Recommended commands:

- `/dw-today`
- `/dw-import`
- `/ht-new`
- `/ht-status`
- `/ht-trade`
- `/morning-brief` — English, learning-mode briefing (WSJ/Bloomberg/Morning Brew style). Also runs unattended at 6am via `.github/workflows/morning-brief.yml`.

Compatibility aliases may still exist inside the skills, but they should not be the default recommendation in shared docs or injected workspace hints because they are more likely to conflict with other systems.
