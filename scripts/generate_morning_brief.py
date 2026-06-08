"""
Morning Brief generator.

Wraps the existing market/macro fetchers and renders an English,
voice-tuned briefing into briefings/YYYY-MM/YYYY-MM-DD.md.

Run interactively from Claude Code (`/morning-brief`) for the full
news-augmented version, or via the 6am GitHub Actions cron for the
data-only "alarm clock" version that gets emailed.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date, datetime
from io import StringIO
from pathlib import Path
from typing import Any

import yaml
from dotenv import dotenv_values

from workspace_paths import (
    find_workspace_root,
    resolve_config_dir,
    resolve_env_path,
)


MORNING_BRIEF_CONFIG_CANDIDATES = ("morning-brief.yaml", "morning-brief.example.yaml")
TEMPLATE_NAME = "morning-brief-template.md"
OUTPUT_DIRNAME = "briefings"


def log(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def load_env_file(env_path: Path) -> None:
    if not env_path.is_file():
        return
    raw_text = env_path.read_text(encoding="utf-8-sig")
    parsed = dotenv_values(stream=StringIO(raw_text))
    for key, value in parsed.items():
        if value is not None and key not in os.environ:
            os.environ[key] = value


def load_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    with path.open("r", encoding="utf-8-sig") as handle:
        payload = yaml.safe_load(handle) or {}
    return payload if isinstance(payload, dict) else {}


def resolve_brief_config(config_dir: Path) -> dict[str, Any]:
    for name in MORNING_BRIEF_CONFIG_CANDIDATES:
        path = config_dir / name
        if path.is_file():
            return load_yaml(path)
    return {}


def run_json_script(workspace_root: Path, script_name: str) -> dict[str, Any]:
    script_path = workspace_root / "scripts" / script_name
    try:
        completed = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=workspace_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
    except subprocess.CalledProcessError as exc:
        log(f"{script_name} failed: {exc.stderr.strip() or exc}")
        return {}
    if completed.stderr.strip():
        log(completed.stderr.strip())
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        log(f"{script_name} produced non-JSON output: {exc}")
        return {}


def fmt_pct(value: Any) -> str:
    if value is None:
        return "—"
    try:
        return f"{float(value):+.2f}%"
    except (TypeError, ValueError):
        return "—"


def fmt_price(value: Any, prefix: str = "") -> str:
    if value is None:
        return "—"
    try:
        return f"{prefix}{float(value):,.2f}"
    except (TypeError, ValueError):
        return "—"


def market_read(macro: dict[str, Any]) -> str:
    sentiment = macro.get("sentiment") or "unknown"
    vix = (macro.get("macro") or {}).get("VIX") or {}
    vix_price = vix.get("price")
    spy = (macro.get("macro") or {}).get("SPY") or {}
    spy_change = spy.get("change_pct")

    parts: list[str] = []
    if isinstance(spy_change, (int, float)):
        direction = "bid" if spy_change > 0 else "offered" if spy_change < 0 else "flat"
        parts.append(f"S&P {direction} {fmt_pct(spy_change)}")
    if isinstance(vix_price, (int, float)):
        if vix_price < 15:
            vol_note = "vol calm"
        elif vix_price < 20:
            vol_note = "vol normal"
        elif vix_price < 25:
            vol_note = "vol elevated"
        else:
            vol_note = "vol stressed"
        parts.append(f"VIX {vix_price:.1f} ({vol_note})")
    parts.append(f"tape reads {sentiment.replace(',', ' /')}")
    return "; ".join(parts) + "."


def render_market_table(
    macro_payload: dict[str, Any], tape_tickers: list[dict[str, str]]
) -> str:
    macro = macro_payload.get("macro") or {}
    rows = ["| Asset | Last | Δ |", "|---|---|---|"]
    for entry in tape_tickers:
        symbol = entry.get("symbol")
        label = entry.get("label") or symbol
        quote = macro.get(symbol) or {}
        prefix = "$" if symbol == "BTC" else ""
        rows.append(
            f"| {label} | {fmt_price(quote.get('price'), prefix=prefix)} | "
            f"{fmt_pct(quote.get('change_pct'))} |"
        )
    return "\n".join(rows)


def render_movers(market_payload: dict[str, Any]) -> str:
    movers = (market_payload.get("movers") or [])[:8]
    if not movers:
        return "_No watchlist names crossed the move threshold overnight._"
    lines = []
    for mover in movers:
        ticker = mover.get("ticker", "?")
        name = mover.get("name", "")
        change = fmt_pct(mover.get("changesPercentage"))
        category = mover.get("category", "")
        lines.append(f"- **{ticker}** {change} — {name} ({category}). _why: TBD_")
    return "\n".join(lines)


def render_earnings_line(market_payload: dict[str, Any]) -> str:
    earnings = market_payload.get("earnings") or []
    upcoming = [e for e in earnings if e.get("eps") is None][:5]
    if not upcoming:
        return "nothing on the watchlist."
    return ", ".join(e.get("ticker", "?") for e in upcoming) + "."


def render_rep_candidates(
    market_payload: dict[str, Any], count: int
) -> str:
    movers = market_payload.get("movers") or []
    quotes = market_payload.get("quotes") or []
    seen = {m.get("ticker") for m in movers}
    candidates = sorted(
        [
            q for q in quotes
            if q.get("ticker") not in seen
            and q.get("changesPercentage") is not None
        ],
        key=lambda q: abs(float(q["changesPercentage"])),
        reverse=True,
    )[:count]
    if not candidates and not movers:
        return "_Nothing screaming today. Skim WSJ for names you don't recognize._"
    lines = []
    for item in (movers[:count] + candidates)[:count]:
        ticker = item.get("ticker", "?")
        name = item.get("name", "")
        change = fmt_pct(item.get("changesPercentage"))
        lines.append(f"- `{ticker}` ({name}) {change} — consider `/dw-import`")
    return "\n".join(lines) or "_Nothing today._"


def render_reading_list(items: list[str]) -> str:
    if not items:
        return "- (configure `reading_list` in `config/morning-brief.yaml`)"
    return "\n".join(f"- {entry}" for entry in items)


def render_themes(themes: list[str]) -> str:
    if not themes:
        return "_(configure `themes` in `config/morning-brief.yaml`)_"
    return "\n".join(f"- {entry}" for entry in themes)


def render_macro_calendar(_: dict[str, Any]) -> str:
    return "fill in via WebSearch (CPI/PPI/FOMC/jobs/PMIs). _TBD_"


def first_line(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return text.strip()


def build_brief(
    workspace_root: Path,
    brief_config: dict[str, Any],
    template_text: str,
    market_data: dict[str, Any],
    macro_data: dict[str, Any],
) -> Path:
    today = date.today()
    weekday = today.strftime("%A")
    out_dir = workspace_root / OUTPUT_DIRNAME / today.strftime("%Y-%m")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{today.isoformat()}.md"

    tape_tickers = brief_config.get("tape_tickers") or []
    rep_count = int(brief_config.get("rep_candidate_count", 5))
    voice = brief_config.get("voice") or "Skip fluff. What moved, what to read."

    context = {
        "DATE": today.isoformat(),
        "WEEKDAY": weekday,
        "VOICE_NOTE": first_line(voice),
        "MARKET_TABLE": render_market_table(macro_data, tape_tickers),
        "MARKET_READ": market_read(macro_data),
        "MOVERS_BLOCK": render_movers(market_data),
        "EARNINGS_LINE": render_earnings_line(market_data),
        "MACRO_CALENDAR": render_macro_calendar(market_data),
        "READING_LIST": render_reading_list(brief_config.get("reading_list") or []),
        "REP_CANDIDATES": render_rep_candidates(market_data, rep_count),
        "THEMES_BLOCK": render_themes(brief_config.get("themes") or []),
        "GENERATED_AT": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    }

    rendered = template_text
    for key, value in context.items():
        rendered = rendered.replace("{" + key + "}", str(value))
    out_path.write_text(rendered.rstrip() + "\n", encoding="utf-8")
    return out_path


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    workspace_root = find_workspace_root(script_dir)
    config_dir = resolve_config_dir(workspace_root)
    load_env_file(resolve_env_path(config_dir))
    brief_config = resolve_brief_config(config_dir)

    template_path = workspace_root / "templates" / TEMPLATE_NAME
    template_text = template_path.read_text(encoding="utf-8-sig")

    market_data = run_json_script(workspace_root, "fetch_market_data.py")
    macro_data = run_json_script(workspace_root, "fetch_macro_data.py")

    brief_path = build_brief(
        workspace_root, brief_config, template_text, market_data, macro_data
    )
    print(json.dumps({"brief_path": str(brief_path)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
