"""Hybrid in-app retrieval over document chunks and wiki notes.

Embeddings are stored as JSON in Teradata (SB_DocumentChunk.Embedding). For a
personal-scale Second Brain we load document chunks into memory and rank with
cosine similarity. Phase 3 adds lexical scoring and wiki notes so RAG can search
both archived source documents and user-curated knowledge.
"""
from __future__ import annotations

import math
import re
import threading
from collections import Counter

from app.embeddings.bge_m3 import embed_text
from app.repositories import document_repo, note_repo
from app.schemas.models import SourceCard

_lock = threading.Lock()
_cache: dict[str, list[dict]] | None = None
_TOKEN_RE = re.compile(r"[0-9A-Za-z가-힣_]{2,}")


def invalidate() -> None:
    global _cache
    with _lock:
        _cache = None


def _load() -> dict[str, list[dict]]:
    global _cache
    with _lock:
        if _cache is None:
            _cache = {
                "documents": document_repo.iter_all_chunk_embeddings(),
                "notes": note_repo.iter_searchable_notes(),
            }
        return _cache


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _tokens(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text or "")]


def _lexical_score(query_terms: Counter[str], text: str, *, title: str | None = None) -> float:
    if not query_terms:
        return 0.0
    text_terms = Counter(_tokens(text))
    title_terms = Counter(_tokens(title or ""))
    if not text_terms and not title_terms:
        return 0.0
    matched = 0.0
    total = sum(query_terms.values())
    for term, q_count in query_terms.items():
        text_hit = min(text_terms.get(term, 0), q_count)
        title_hit = min(title_terms.get(term, 0), q_count)
        matched += text_hit + (title_hit * 2.5)
    return min(1.0, matched / max(total, 1))


def _snippet(text: str, query_terms: Counter[str], limit: int = 520) -> str:
    clean = " ".join((text or "").split())
    if len(clean) <= limit:
        return clean
    lowered = clean.lower()
    positions = [lowered.find(t) for t in query_terms if lowered.find(t) >= 0]
    start = max(0, min(positions) - 120) if positions else 0
    end = min(len(clean), start + limit)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(clean) else ""
    return prefix + clean[start:end] + suffix


def search(
    query: str,
    *,
    top_k: int = 6,
    category: str | None = None,
    project_id: int | None = None,
) -> list[SourceCard]:
    cache = _load()
    rows = cache["documents"]
    notes = cache["notes"]
    query_terms = Counter(_tokens(query))
    qv = embed_text(query) if rows else []
    scored: list[tuple[float, SourceCard]] = []

    for row in rows:
        if category and row.get("category") != category:
            continue
        if project_id is not None and row.get("project_id") != project_id:
            continue
        semantic = _cosine(qv, row["embedding"]) if qv else 0.0
        lexical = _lexical_score(query_terms, row["text"], title=row.get("title"))
        score = (semantic * 0.72) + (lexical * 0.28)
        scored.append(
            (
                score,
                SourceCard(
                    source_type="document",
                    document_id=row["document_id"],
                    chunk_id=row["chunk_id"],
                    title=row.get("title"),
                    category=row.get("category"),
                    snippet=_snippet(row["text"], query_terms),
                    score=round(float(score), 4),
                    match_reason=f"semantic {semantic:.2f} · keyword {lexical:.2f}",
                ),
            )
        )

    for note in notes:
        if project_id is not None and note.get("project_id") != project_id:
            continue
        text = "\n".join(
            str(part or "")
            for part in (
                note.get("title"),
                note.get("summary"),
                " ".join(note.get("keywords") or []),
                note.get("body"),
            )
        )
        lexical = _lexical_score(query_terms, text, title=note.get("title"))
        if lexical <= 0:
            continue
        score = 0.68 + (lexical * 0.32)
        scored.append(
            (
                score,
                SourceCard(
                    source_type="note",
                    note_id=note["note_id"],
                    title=note.get("title"),
                    category="Wiki",
                    snippet=_snippet(note.get("body") or note.get("summary") or "", query_terms),
                    score=round(float(score), 4),
                    match_reason=f"wiki keyword {lexical:.2f}",
                ),
            )
        )

    scored.sort(key=lambda t: t[0], reverse=True)
    return [card for _, card in scored[:top_k]]
