from __future__ import annotations

from fastapi import APIRouter

from app.repositories import item_repo

router = APIRouter(prefix="/api/items", tags=["items"])


@router.get("")
def list_items(
    item_type: str | None = None,
    status: str | None = None,
    project_id: int | None = None,
    limit: int = 100,
):
    return item_repo.list_items(
        item_type=item_type,
        status=status,
        project_id=project_id,
        limit=limit,
    )


@router.get("/briefing")
def briefing(project_id: int | None = None):
    return item_repo.briefing(project_id=project_id)


@router.patch("/{item_id}")
def update_item(item_id: int, payload: dict):
    item_repo.update_item(item_id, payload)
    return {"status": "ok"}
