from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from app.ingestion import events, text_intake, worker
from app.repositories import ingestion_repo

router = APIRouter(prefix="/api/ingestion", tags=["ingestion"])


@router.post("/text")
def ingest_text(payload: dict):
    """Ingest pasted text. If project_id is given, tag it to that project."""
    text = (payload.get("text") or "").strip()
    if not text:
        raise HTTPException(400, "text required")
    title = (payload.get("title") or "").strip() or None
    project_folder = None
    if payload.get("project_id"):
        from app.repositories import project_repo

        project_folder = project_repo.folder_name(int(payload["project_id"]))
    path = text_intake.save_text_note(title, text, project_folder=project_folder)
    return {"status": "queued", "file_name": path.name}


@router.get("/files")
def list_files(status: str | None = None, category: str | None = None,
               limit: int = 100, offset: int = 0):
    return ingestion_repo.list_files(status=status, category=category, limit=limit, offset=offset)


@router.get("/files/{file_id}")
def get_file(file_id: int):
    rec = ingestion_repo.get_file(file_id)
    if not rec:
        raise HTTPException(404, "File not found")
    return {"file": rec, "steps": ingestion_repo.get_steps(file_id)}


@router.post("/files/{file_id}/retry")
def retry_file(file_id: int):
    ok = worker.retry(file_id)
    if not ok:
        raise HTTPException(400, "Cannot retry: original file not found in failed/")
    return {"status": "requeued", "file_id": file_id}


@router.get("/stream")
async def stream():
    queue = events.subscribe()

    async def gen():
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                    yield {"event": "ingestion", "data": json.dumps(event, ensure_ascii=False)}
                except asyncio.TimeoutError:
                    yield {"event": "ping", "data": "{}"}
        finally:
            events.unsubscribe(queue)

    return EventSourceResponse(gen())
