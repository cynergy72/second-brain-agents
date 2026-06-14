from __future__ import annotations

import asyncio
from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.skills import generate as gen
from app.skills import registry, renderer

router = APIRouter(prefix="/api/skills", tags=["skills"])


@router.get("")
def list_skills():
    return [s.model_dump() for s in registry.list_skills()]


@router.get("/{skill_id}")
def get_skill(skill_id: str):
    skill = registry.get_skill(skill_id)
    if not skill:
        raise HTTPException(404, "Skill not found")
    return skill.model_dump()


@router.post("/{skill_id}/generate")
async def generate(skill_id: str, params: dict):
    """KB-fill the skill's outputs; returns editable structured JSON (no file yet)."""
    skill = registry.get_skill(skill_id)
    if not skill:
        raise HTTPException(404, "Skill not found")
    result = await asyncio.to_thread(gen.generate, skill, params or {})
    return result.model_dump()


@router.post("/{skill_id}/render")
def render_xlsx(skill_id: str, payload: dict):
    """Render (possibly user-edited) outputs into a downloadable .xlsx."""
    skill = registry.get_skill(skill_id)
    if not skill:
        raise HTTPException(404, "Skill not found")
    title = (payload.get("title") or skill.name).strip()
    outputs = payload.get("outputs") or skill.outputs
    data = renderer.render(title, outputs)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    fname = f"{title}_{stamp}.xlsx"
    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(fname)}",
    }
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=headers,
    )
