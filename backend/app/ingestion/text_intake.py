"""Save pasted text as a markdown note in inbox/ so the normal pipeline ingests it."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from app.config import get_settings
from app.ingestion import pipeline


def _slug(title: str) -> str:
    # Keep word chars (incl. Korean) and spaces/hyphens; collapse to underscores.
    s = re.sub(r"[^\w\s\-]", "", title, flags=re.UNICODE).strip()
    s = re.sub(r"[\s\-]+", "_", s)
    return s[:80]


def save_text_note(title: str | None, text: str, project_folder: str | None = None) -> Path:
    """Write the note as <slug>.md. Into a project folder (certain project tagging)
    when given, otherwise inbox/ (topic auto-classification). The watcher picks it up."""
    s = get_settings()
    s.ensure_dirs()

    base = _slug(title) if title else ""
    if not base:
        base = f"note_{datetime.now():%Y%m%d_%H%M%S}"

    body = f"# {title}\n\n{text}" if title else text
    if not body.endswith("\n"):
        body += "\n"

    target_dir = s.sb_projects / project_folder if project_folder else s.sb_inbox
    target_dir.mkdir(parents=True, exist_ok=True)
    dest = pipeline._unique(target_dir / f"{base}.md")
    dest.write_text(body, encoding="utf-8")
    return dest
