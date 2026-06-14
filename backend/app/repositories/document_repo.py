"""Data access for SB_Document and SB_DocumentChunk."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from app.db import teradata
from app.schemas.models import DocumentMetadata, DocumentSummary


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _loads(s: str | None) -> list[str]:
    if not s:
        return []
    try:
        v = json.loads(s)
        return v if isinstance(v, list) else []
    except json.JSONDecodeError:
        return []


def create_document(
    file_id: int,
    meta: DocumentMetadata,
    chunk_count: int,
    stored_path: str | None = None,
    project_id: int | None = None,
) -> int:
    teradata.execute(
        "INSERT INTO SB_Document "
        "(FileId, DocTitle, Category, SubCategory, DocSummary, Keywords, Entities, "
        " DocumentType, Importance, DocLanguage, Status, ChunkCount, StoredPath, ProjectId, "
        " CreatedAt) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            file_id,
            meta.title[:500],
            meta.category[:200],
            meta.sub_category[:200],
            meta.summary[:4000],
            json.dumps(meta.keywords, ensure_ascii=False)[:2000],
            json.dumps(meta.entities, ensure_ascii=False)[:2000],
            meta.document_type[:100],
            int(meta.importance),
            meta.language[:20],
            "indexed",
            chunk_count,
            (stored_path or "")[:1000],
            project_id,
            _now(),
        ],
    )
    row = teradata.fetch_one("SELECT MAX(DocumentId) FROM SB_Document WHERE FileId = ?", [file_id])
    return int(row[0])


def add_chunk(
    document_id: int, file_id: int, index: int, text: str, embedding: list[float], tokens: int
) -> None:
    teradata.execute(
        "INSERT INTO SB_DocumentChunk "
        "(DocumentId, FileId, ChunkIndex, ChunkText, Embedding, TokenCount, CreatedAt) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            document_id,
            file_id,
            index,
            text,
            json.dumps(embedding),
            tokens,
            _now(),
        ],
    )


def list_documents(
    *, search: str | None = None, category: str | None = None, limit: int = 60, offset: int = 0
) -> list[DocumentSummary]:
    where, params = [], []
    if category:
        where.append("Category = ?")
        params.append(category)
    if search:
        where.append("(DocTitle LIKE ? OR DocSummary LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    sql = (
        "SELECT DocumentId, FileId, DocTitle, Category, SubCategory, DocSummary, Keywords, "
        "Entities, DocumentType, Importance, DocLanguage, Status, ChunkCount, StoredPath, CreatedAt "
        f"FROM SB_Document {clause} "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY CreatedAt DESC) BETWEEN ? AND ?"
    )
    params.extend([offset + 1, offset + limit])
    return [_row_to_doc(r) for r in teradata.fetch_all(sql, params)]


def get_document(document_id: int) -> DocumentSummary | None:
    row = teradata.fetch_one(
        "SELECT DocumentId, FileId, DocTitle, Category, SubCategory, DocSummary, Keywords, "
        "Entities, DocumentType, Importance, DocLanguage, Status, ChunkCount, StoredPath, CreatedAt "
        "FROM SB_Document WHERE DocumentId = ?",
        [document_id],
    )
    return _row_to_doc(row) if row else None


def get_chunks(document_id: int) -> list[dict]:
    rows = teradata.fetch_all(
        "SELECT ChunkId, ChunkIndex, ChunkText FROM SB_DocumentChunk "
        "WHERE DocumentId = ? ORDER BY ChunkIndex",
        [document_id],
    )
    return [{"chunk_id": int(r[0]), "index": int(r[1]), "text": str(r[2])} for r in rows]


def iter_all_chunk_embeddings() -> list[dict]:
    """Load all chunk embeddings for in-app similarity search."""
    rows = teradata.fetch_all(
        "SELECT c.ChunkId, c.DocumentId, c.ChunkText, c.Embedding, d.DocTitle, d.Category, "
        "d.ProjectId "
        "FROM SB_DocumentChunk c LEFT JOIN SB_Document d ON d.DocumentId = c.DocumentId"
    )
    out = []
    for r in rows:
        try:
            emb = json.loads(str(r[3]))
        except (json.JSONDecodeError, TypeError):
            continue
        out.append(
            {
                "chunk_id": int(r[0]),
                "document_id": int(r[1]),
                "text": str(r[2]),
                "embedding": emb,
                "title": r[4],
                "category": r[5],
                "project_id": int(r[6]) if r[6] is not None else None,
            }
        )
    return out


def get_by_stored_path(stored_path: str) -> dict | None:
    """Latest document for a stored file path (used to supersede on update)."""
    row = teradata.fetch_one(
        "SELECT DocumentId, FileId FROM SB_Document WHERE StoredPath = ? "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY DocumentId DESC) = 1",
        [stored_path],
    )
    if not row:
        return None
    return {"document_id": int(row[0]), "file_id": int(row[1]) if row[1] is not None else None}


def delete_document(document_id: int) -> None:
    teradata.execute("DELETE FROM SB_DocumentChunk WHERE DocumentId = ?", [document_id])
    teradata.execute("DELETE FROM SB_Document WHERE DocumentId = ?", [document_id])


def _row_to_doc(r: tuple) -> DocumentSummary:
    return DocumentSummary(
        document_id=int(r[0]),
        file_id=int(r[1]) if r[1] is not None else None,
        title=r[2],
        category=r[3],
        sub_category=r[4],
        summary=r[5],
        keywords=_loads(r[6]),
        entities=_loads(r[7]),
        document_type=r[8],
        importance=int(r[9]) if r[9] is not None else None,
        language=r[10],
        status=r[11],
        chunk_count=int(r[12]) if r[12] is not None else None,
        stored_path=r[13],
        created_at=r[14],
    )
