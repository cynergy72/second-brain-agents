from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.llm import link_suggester, vector_search
from app.repositories import document_repo, note_repo

router = APIRouter(prefix="/api", tags=["notes"])


@router.get("/notes")
def list_notes(search: str | None = None, project_id: int | None = None,
               status: str | None = None, limit: int = 60, offset: int = 0):
    if status is not None and status not in {"active", "deleted"}:
        raise HTTPException(400, "unsupported note status")
    return note_repo.list_notes(
        search=search,
        project_id=project_id,
        status=status,
        limit=limit,
        offset=offset,
    )


@router.post("/notes")
def create_note(payload: dict):
    title = (payload.get("title") or "").strip()
    body = (payload.get("body") or "").strip()
    if not title:
        raise HTTPException(400, "title required")
    if not body:
        raise HTTPException(400, "body required")
    note_id = note_repo.create_note(
        title=title,
        body=body,
        summary=payload.get("summary"),
        keywords=payload.get("keywords") or [],
        project_id=payload.get("project_id"),
        source_document_id=payload.get("source_document_id"),
    )
    vector_search.invalidate()
    return {"note_id": note_id}


@router.post("/notes/from-document/{document_id}")
def create_note_from_document(document_id: int):
    doc = document_repo.get_document(document_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    chunks = document_repo.get_chunks(document_id)
    body_parts = [
        f"# {doc.title or '문서 노트'}",
        "",
        "## 요약",
        doc.summary or "",
        "",
        "## 원본 문서",
        f"- DocumentId: {doc.document_id}",
        f"- Category: {doc.category or '-'}",
        f"- StoredPath: {doc.stored_path or '-'}",
        "",
        "## 주요 청크",
    ]
    for chunk in chunks[:5]:
        body_parts.append(f"\n### Chunk {chunk['index']}\n{chunk['text'][:1200]}")
    note_id = note_repo.create_note(
        title=doc.title or f"문서 {doc.document_id}",
        body="\n".join(body_parts).strip(),
        summary=doc.summary,
        keywords=doc.keywords,
        project_id=None,
        source_document_id=doc.document_id,
    )
    vector_search.invalidate()
    return {"note_id": note_id}


@router.post("/notes/from-chat")
def create_note_from_chat(payload: dict):
    question = (payload.get("question") or "").strip()
    answer = (payload.get("answer") or "").strip()
    if not answer:
        raise HTTPException(400, "answer required")
    title = (payload.get("title") or question or "채팅 답변 노트").strip()[:500]
    sources = payload.get("sources") or []
    body = [
        f"# {title}",
        "",
        "## 질문",
        question or "-",
        "",
        "## 답변",
        answer,
    ]
    if sources:
        body.extend(["", "## 근거 문서"])
        for i, source in enumerate(sources, 1):
            body.append(
                f"- [{i}] {source.get('title') or '문서'} "
                f"(DocumentId: {source.get('document_id')}, score: {source.get('score')})"
            )
    note_id = note_repo.create_note(
        title=title,
        body="\n".join(body).strip(),
        summary=answer[:800],
        keywords=[],
        project_id=payload.get("project_id"),
    )
    for source in sources:
        document_id = source.get("document_id")
        if document_id is not None:
            note_repo.create_link(
                from_type="note",
                from_id=note_id,
                to_type="document",
                to_id=int(document_id),
                relation="source",
            )
    vector_search.invalidate()
    return {"note_id": note_id}


@router.get("/notes/{note_id}")
def get_note(note_id: int):
    note = note_repo.get_note(note_id, include_deleted=True)
    if not note:
        raise HTTPException(404, "Note not found")
    return note


@router.patch("/notes/{note_id}")
def update_note(note_id: int, payload: dict):
    if not note_repo.get_note(note_id):
        raise HTTPException(404, "Note not found")
    note_repo.update_note(note_id, payload)
    vector_search.invalidate()
    return {"status": "ok"}


@router.delete("/notes/{note_id}")
def delete_note(note_id: int):
    if not note_repo.get_note(note_id):
        raise HTTPException(404, "Note not found")
    note_repo.delete_note(note_id)
    vector_search.invalidate()
    return {"status": "ok"}


@router.post("/notes/{note_id}/restore")
def restore_note(note_id: int):
    note = note_repo.get_note(note_id, include_deleted=True)
    if not note:
        raise HTTPException(404, "Note not found")
    note_repo.restore_note(note_id)
    vector_search.invalidate()
    return {"status": "ok"}


@router.delete("/notes/{note_id}/permanent")
def permanently_delete_note(note_id: int):
    note = note_repo.get_note(note_id, include_deleted=True)
    if not note:
        raise HTTPException(404, "Note not found")
    note_repo.permanently_delete_note(note_id)
    vector_search.invalidate()
    return {"status": "ok"}


@router.get("/notes/{note_id}/link-suggestions")
def list_link_suggestions(note_id: int, status: str | None = "pending"):
    if status is not None and status not in {"pending", "accepted", "rejected"}:
        raise HTTPException(400, "unsupported suggestion status")
    if not note_repo.get_note(note_id, include_deleted=True):
        raise HTTPException(404, "Note not found")
    return note_repo.list_link_suggestions("note", note_id, status=status)


@router.post("/notes/{note_id}/link-suggestions/generate")
def generate_link_suggestions(note_id: int):
    if not note_repo.get_note(note_id):
        raise HTTPException(404, "Note not found")
    suggestions = link_suggester.suggest_for_note(note_id)
    return note_repo.create_link_suggestions("note", note_id, suggestions)


@router.post("/link-suggestions/{suggestion_id}/accept")
def accept_link_suggestion(suggestion_id: int):
    suggestion = note_repo.update_link_suggestion_status(suggestion_id, "accepted")
    if not suggestion:
        raise HTTPException(404, "Suggestion not found")
    vector_search.invalidate()
    return suggestion


@router.post("/link-suggestions/{suggestion_id}/reject")
def reject_link_suggestion(suggestion_id: int):
    suggestion = note_repo.update_link_suggestion_status(suggestion_id, "rejected")
    if not suggestion:
        raise HTTPException(404, "Suggestion not found")
    return suggestion


@router.post("/links")
def create_link(payload: dict):
    required = ("from_type", "from_id", "to_type", "to_id")
    if any(payload.get(k) in (None, "") for k in required):
        raise HTTPException(400, "from_type, from_id, to_type, to_id required")
    link_id = note_repo.create_link(
        from_type=str(payload["from_type"]),
        from_id=int(payload["from_id"]),
        to_type=str(payload["to_type"]),
        to_id=int(payload["to_id"]),
        relation=str(payload.get("relation") or "related"),
        weight=float(payload.get("weight") or 1.0),
    )
    return {"link_id": link_id}


@router.get("/links")
def list_links(from_type: str, from_id: int):
    return note_repo.list_links(from_type, from_id)


@router.get("/backlinks")
def list_backlinks(to_type: str, to_id: int):
    return note_repo.list_backlinks(to_type, to_id)


@router.delete("/links/{link_id}")
def delete_link(link_id: int):
    note_repo.delete_link(link_id)
    return {"status": "ok"}
