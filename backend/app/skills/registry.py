"""Discover skills from backend/skills/<id>/ folders (skill.json + instructions.md)."""
from __future__ import annotations

import json
from pathlib import Path

from app.skills.models import SkillDef

SKILLS_DIR = Path(__file__).resolve().parent.parent.parent / "skills"


def _load_one(folder: Path) -> SkillDef | None:
    cfg = folder / "skill.json"
    if not cfg.exists():
        return None
    data = json.loads(cfg.read_text(encoding="utf-8"))
    # Primary: SKILL.md (Claude Skills convention). Fallback: instructions.md.
    instructions = ""
    for name in ("SKILL.md", "instructions.md"):
        md = folder / name
        if md.exists():
            instructions = md.read_text(encoding="utf-8")
            break
    data["instructions"] = instructions
    return SkillDef(**data)


def list_skills() -> list[SkillDef]:
    out: list[SkillDef] = []
    if not SKILLS_DIR.exists():
        return out
    for folder in sorted(SKILLS_DIR.iterdir()):
        if folder.is_dir():
            skill = _load_one(folder)
            if skill:
                out.append(skill)
    return out


def get_skill(skill_id: str) -> SkillDef | None:
    folder = SKILLS_DIR / skill_id
    return _load_one(folder) if folder.is_dir() else None
