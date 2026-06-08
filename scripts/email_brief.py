"""
Email the latest morning brief via SMTP.

Reads:
- Brief path from argv[1] (or today's auto-resolved path)
- SMTP creds from env: SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS
- Recipient/from/subject from config/morning-brief.yaml

Used by the 6am GitHub Actions cron. Skips silently if SMTP env is unset
so local runs don't fail when creds aren't configured.
"""
from __future__ import annotations

import os
import smtplib
import sys
from datetime import date
from email.message import EmailMessage
from pathlib import Path

import yaml

from workspace_paths import find_workspace_root, resolve_config_dir


def load_brief_config(workspace_root: Path) -> dict:
    config_dir = resolve_config_dir(workspace_root)
    for name in ("morning-brief.yaml", "morning-brief.example.yaml"):
        path = config_dir / name
        if path.is_file():
            with path.open("r", encoding="utf-8-sig") as handle:
                return yaml.safe_load(handle) or {}
    return {}


def resolve_brief_path(workspace_root: Path, override: str | None) -> Path:
    if override:
        return Path(override)
    today = date.today()
    return (
        workspace_root
        / "briefings"
        / today.strftime("%Y-%m")
        / f"{today.isoformat()}.md"
    )


def main() -> int:
    workspace_root = find_workspace_root(Path(__file__).resolve().parent)
    config = load_brief_config(workspace_root)
    email_cfg = config.get("email") or {}

    if not email_cfg:
        print("email: disabled (no email block in morning-brief config)", file=sys.stderr)
        return 0

    host = os.environ.get("SMTP_HOST")
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER")
    password = (os.environ.get("SMTP_PASS") or "").replace(" ", "")

    if not (host and user and password):
        print("email: SMTP env not set (SMTP_HOST/SMTP_USER/SMTP_PASS) — skipping", file=sys.stderr)
        return 0

    override = sys.argv[1] if len(sys.argv) > 1 else None
    brief_path = resolve_brief_path(workspace_root, override)
    if not brief_path.is_file():
        print(f"email: brief not found at {brief_path}", file=sys.stderr)
        return 1

    body = brief_path.read_text(encoding="utf-8")
    today = date.today().isoformat()
    subject_prefix = email_cfg.get("subject_prefix", "Morning Brief")

    msg = EmailMessage()
    msg["Subject"] = f"{subject_prefix} — {today}"
    msg["From"] = email_cfg.get("from") or user
    msg["To"] = email_cfg["to"]
    msg.set_content(body)

    with smtplib.SMTP(host, port) as smtp:
        smtp.starttls()
        smtp.login(user, password)
        smtp.send_message(msg)

    print(f"email: sent {brief_path.name} -> {msg['To']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
