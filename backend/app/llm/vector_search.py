"""In-app cosine similarity search over chunk embeddings.

Embeddings are stored as JSON in Teradata (SB_DocumentChunk.Embedding). For a
personal-scale Second Brain we load them into memory and rank with numpy. The
cache is invalidated whenever new chunks are written. This sits behind a small
interface so it can later be swapped for native TD_VECTORDISTANCE.
"""
from __future__ import annotations

import math
import threading

from app.embeddings.bge_m3 import embed_text
from app.repositories import document_repo
from app.schemas.models import SourceCard

_lock = threading.Lock()
_cache: list[dict] | None = None


def invalidate() -> None:
    global _cache
    with _lock:
        _cache = None


def _load() -> list[dict]:
    global _cache
    with _lock:
        if _cache is None:
            _cache = document_repo.iter_all_chunk_embeddings()
        return _cache


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def search(
    query: str,
    *,
    top_k: int = 6,
    category: str | None = None,
    project_id: int | None = None,
) -> list[SourceCard]:
    rows = _load()
    if not rows:
        return []
    qv = embed_text(query)
    if not qv:
        return []
    scored: list[tuple[float, dict]] = []
    for row in rows:
        if category and row.get("category") != category:
            continue
        if project_id is not None and row.get("project_id") != project_id:
            continue
        score = _cosine(qv, row["embedding"])
        scored.append((score, row))
    scored.sort(key=lambda t: t[0], reverse=True)
    out: list[SourceCard] = []
    for score, row in scored[:top_k]:
        snippet = row["text"]
        if len(snippet) > 400:
            snippet = snippet[:400] + "…"
        out.append(
            SourceCard(
                document_id=row["document_id"],
                chunk_id=row["chunk_id"],
                title=row.get("title"),
                category=row.get("category"),
                snippet=snippet,
                score=round(float(score), 4),
            )
        )
    return out
