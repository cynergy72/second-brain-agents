from __future__ import annotations

from collections import OrderedDict

from fastapi import APIRouter, HTTPException

from app.repositories import item_repo, project_repo

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("")
def list_projects():
    return project_repo.list_projects()


@router.post("")
def create_project(payload: dict):
    name = (payload.get("name") or "").strip()
    if not name:
        raise HTTPException(400, "name required")
    pid = project_repo.create_project(
        name,
        customer=payload.get("customer"),
        status=payload.get("status") or "active",
        description=payload.get("description"),
    )
    return {"project_id": pid, "folder_name": project_repo.folder_name(pid)}


@router.get("/{project_id}")
def get_project(project_id: int):
    proj = project_repo.get_project(project_id)
    if not proj:
        raise HTTPException(404, "Project not found")
    docs = project_repo.documents(project_id)
    # group linked documents by topic category (project keeps the topic dimension)
    grouped: "OrderedDict[str, list]" = OrderedDict()
    for d in docs:
        grouped.setdefault(d["category"] or "기타", []).append(d)
    return {
        "project": proj,
        "documents_by_category": [{"category": k, "documents": v} for k, v in grouped.items()],
        "document_count": len(docs),
        "briefing": item_repo.briefing(project_id),
    }


@router.patch("/{project_id}")
def update_project(project_id: int, payload: dict):
    project_repo.update_project(project_id, payload)
    return {"status": "ok"}


@router.post("/{project_id}/assign/{document_id}")
def assign_document(project_id: int, document_id: int):
    project_repo.assign_document(document_id, project_id)
    project_repo.touch(project_id)
    return {"status": "ok"}
