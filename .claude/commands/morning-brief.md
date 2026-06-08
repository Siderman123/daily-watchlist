---
description: Generate an English morning brief tuned for getting back into markets (WSJ / Bloomberg / Morning Brew style)
---

Generate today's morning brief.

This is the **learning-mode** complement to `/dw-today`: terse, English, macro-aware, and oriented toward "what should I read this morning?" rather than full watchlist coverage.

## Workflow

### Step 1: Read config

Read these files:
- `config/morning-brief.yaml` (falls back to `morning-brief.example.yaml`)
- `config/daily-watchlist.yaml`
- `config/daily-watchlist-watchlist.md`
- `templates/morning-brief-template.md`

The `voice` field in `morning-brief.yaml` is the **style guide for this brief**. Apply it throughout. If `daily-watchlist.yaml` has `reporting.secondary_verify: true`, all WebSearch claims must be verified against a second source.

### Step 2: Generate the skeleton

Run:

```bash
python scripts/generate_morning_brief.py
```

This writes `briefings/YYYY-MM/YYYY-MM-DD.md` with the data layer filled in (tape, movers, earnings on deck, rep-list candidates). News + context fields are placeholders.

### Step 3: Fill in with WebSearch

Work the brief top-to-bottom. Be **terse** — the voice file is the rule. Aim for 90-second read.

**Movers (`_why: TBD_` lines):**
- For each ticker in "What Moved Overnight," search `"{ticker} {name} stock news today"` and replace `_why: TBD_` with a one-clause reason. No fluff, no "investors are watching." Just the cause.

**Macro calendar (`_TBD_`):**
- Search for today's US macro releases (CPI / PPI / jobs / FOMC / PMI / retail sales). One line: `[release] — [time ET] — [consensus]`. If nothing major, write `light data day.`

**Themes:**
- For each theme in config, surface one headline that actually moved the theme today. If nothing happened, skip the theme — don't pad.

**Rep List Candidates:**
- Look at the auto-generated candidates. For each, add one clause: why it's worth tracking ("CEO change", "guidance cut", "AI exposure", etc.). If a candidate is just noise, delete it.

**Reading List:**
- Leave the static reading list as-is. Optionally, append one bonus item: the single best Substack/FT/podcast that hits today's biggest story.

### Step 4: Secondary verification (if enabled)

For each WebSearch-derived claim, check:
1. Source credibility
2. Recency (today or yesterday)
3. Claim consistency vs source text

If a claim can't be verified, mark it `⚠️ unverified`.

### Step 5: Write back

Save to `briefings/YYYY-MM/YYYY-MM-DD.md`. The 6am scheduled run writes the same file, so running `/morning-brief` later in the day **overwrites with the enriched version** — that's intended.

## Tone rules (non-negotiable)

- No "investors are bracing." No "all eyes on." No "uncertainty looms."
- Active verbs. Numbers. Causes.
- If you don't know why something moved, write `unclear — read [source]`. Don't guess.
- Connect ticker moves to macro drivers when the link is real (rates → REITs, oil → energy names, etc.). Don't force connections.
