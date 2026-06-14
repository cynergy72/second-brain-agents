from __future__ import annotations

import mimetypes
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.config import get_settings
from app.db import teradata
from app.repositories import category_repo, document_repo, knowledge_repo
from app.schemas.models import Stats

router = APIRouter(prefix="/api", tags=["documents"])

# Extensions we can show inline as text (others are offered as download).
_TEXT_EXTS = {
    ".md", ".markdown", ".txt", ".sql", ".json", ".yaml", ".yml", ".ini",
    ".conf", ".cfg", ".toml", ".properties", ".xml", ".html", ".htm", ".url", ".csv",
}


def _resolve_original(stored_path: str | None) -> Path | None:
    """Locate the original file under the library or projects root (prevent traversal)."""
    if not stored_path:
        return None
    s = get_settings()
    for base in (s.sb_library, s.sb_projects):
        candidate = (base / stored_path).resolve()
        try:
            candidate.relative_to(base.resolve())
        except ValueError:
            continue
        if candidate.is_file():
            return candidate
    return None


def _read_text(path: Path) -> str:
    for enc in ("utf-8", "utf-8-sig", "cp949", "latin-1"):
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


@router.get("/documents")
def list_documents(search: str | None = None, category: str | None = None,
                   limit: int = 60, offset: int = 0):
    return document_repo.list_documents(
        search=search, category=category, limit=limit, offset=offset
    )


@router.get("/documents/{document_id}")
def get_document(document_id: int):
    doc = document_repo.get_document(document_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    return {"document": doc, "chunks": document_repo.get_chunks(document_id)}


@router.get("/documents/{document_id}/content")
def document_content(document_id: int):
    """Inline content for the original file: text (rendered client-side) or binary marker."""
    doc = document_repo.get_document(document_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    path = _resolve_original(doc.stored_path)
    if not path:
        raise HTTPException(404, "Original file not found")
    ext = path.suffix.lower()
    if ext in _TEXT_EXTS:
        return {"kind": "text", "name": path.name, "ext": ext, "content": _read_text(path)}
    return {"kind": "binary", "name": path.name, "ext": ext}


@router.get("/documents/{document_id}/download")
def document_download(document_id: int):
    doc = document_repo.get_document(document_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    path = _resolve_original(doc.stored_path)
    if not path:
        raise HTTPException(404, "Original file not found")
    media = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    headers = {"Content-Disposition": f"attachment; filename*=UTF-8''{quote(path.name)}"}
    return Response(content=path.read_bytes(), media_type=media, headers=headers)


@router.get("/categories")
def list_categories():
    return category_repo.list_categories()


@router.get("/knowledge-map")
def knowledge_map():
    return knowledge_repo.knowledge_map()


@router.post("/categories")
def create_category(payload: dict):
    name = (payload.get("name") or "").strip()
    if not name:
        raise HTTPException(400, "name required")
    category_repo.create_category(name, payload.get("description"), payload.get("parent_id"))
    return {"status": "ok"}


@router.patch("/categories/{category_id}")
def update_category(category_id: int, payload: dict):
    if "is_active" in payload:
        category_repo.set_active(category_id, bool(payload["is_active"]))
    return {"status": "ok"}


@router.get("/stats", response_model=Stats)
def stats() -> Stats:
    def scalar(sql: str) -> int:
        row = teradata.fetch_one(sql)
        return int(row[0]) if row and row[0] is not None else 0

    return Stats(
        total_documents=scalar("SELECT COUNT(*) FROM SB_Document"),
        total_chunks=scalar("SELECT COUNT(*) FROM SB_DocumentChunk"),
        today_ingested=scalar(
            "SELECT COUNT(*) FROM SB_IngestionFile WHERE CAST(DetectedAt AS DATE) = CURRENT_DATE"
        ),
        processing=scalar(
            "SELECT COUNT(*) FROM SB_IngestionFile WHERE IngestionStatus IN ('PROCESSING','DETECTED')"
        ),
        failed=scalar("SELECT COUNT(*) FROM SB_IngestionFile WHERE IngestionStatus = 'FAILED'"),
        completed=scalar("SELECT COUNT(*) FROM SB_IngestionFile WHERE IngestionStatus = 'COMPLETED'"),
    )
