"""Data access for wiki-style notes and knowledge links."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from app.db import teradata
from app.schemas.models import KnowledgeLink, LinkSuggestion, NoteDetail, NoteSummary

_WIKI_LINK_RE = re.compile(r"\[\[([^\[\]\n]{1,200})\]\]")
_SUGGESTION_TABLE_READY = False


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


def _ensure_suggestion_table() -> None:
    global _SUGGESTION_TABLE_READY
    if _SUGGESTION_TABLE_READY:
        return
    try:
        teradata.execute(
            "CREATE MULTISET TABLE SB_LinkSuggestion ("
            "SuggestionId BIGINT GENERATED ALWAYS AS IDENTITY, "
            "FromType VARCHAR(30) CHARACTER SET UNICODE NOT NULL, "
            "FromId BIGINT NOT NULL, "
            "ToType VARCHAR(30) CHARACTER SET UNICODE NOT NULL, "
            "ToId BIGINT NOT NULL, "
            "SuggestedRelation VARCHAR(100) CHARACTER SET UNICODE, "
            "Reason VARCHAR(2000) CHARACTER SET UNICODE, "
            "Evidence VARCHAR(2000) CHARACTER SET UNICODE, "
            "Confidence FLOAT, "
            "SuggestionStatus VARCHAR(30) CHARACTER SET UNICODE, "
            "CreatedAt TIMESTAMP(6), "
            "UpdatedAt TIMESTAMP(6)"
            ") PRIMARY INDEX (FromType, FromId)"
        )
    except Exception as e:
        msg = str(e)
        if "3803" not in msg and "already" not in msg.lower():
            raise
    _SUGGESTION_TABLE_READY = True


def create_note(
    *,
    title: str,
    body: str,
    summary: str | None = None,
    keywords: list[str] | None = None,
    project_id: int | None = None,
    source_document_id: int | None = None,
) -> int:
    now = _now()
    teradata.execute(
        "INSERT INTO SB_Note "
        "(NoteTitle, NoteBody, NoteSummary, NoteKeywords, ProjectId, SourceDocumentId, NoteStatus, CreatedAt, UpdatedAt) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            title[:500],
            body,
            (summary or "")[:4000],
            json.dumps(keywords or [], ensure_ascii=False)[:2000],
            project_id,
            source_document_id,
            "active",
            now,
            now,
        ],
    )
    row = teradata.fetch_one("SELECT MAX(NoteId) FROM SB_Note WHERE NoteTitle = ?", [title[:500]])
    note_id = int(row[0])
    sync_wiki_links(note_id, body)
    if source_document_id is not None:
        create_link(
            from_type="note",
            from_id=note_id,
            to_type="document",
            to_id=source_document_id,
            relation="source",
        )
    return note_id


def list_notes(
    *,
    search: str | None = None,
    project_id: int | None = None,
    status: str | None = None,
    limit: int = 60,
    offset: int = 0,
) -> list[NoteSummary]:
    where = ["NoteStatus = ?" if status else "NoteStatus <> 'deleted'"]
    params: list[object] = [status] if status else []
    if project_id is not None:
        where.append("ProjectId = ?")
        params.append(project_id)
    if search:
        where.append("(NoteTitle LIKE ? OR NoteSummary LIKE ?)")
        q = f"%{search}%"
        params.extend([q, q])
    clause = "WHERE " + " AND ".join(where)
    sql = (
        "SELECT NoteId, NoteTitle, NoteSummary, NoteKeywords, ProjectId, SourceDocumentId, "
        "NoteStatus, CreatedAt, UpdatedAt "
        f"FROM SB_Note {clause} "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY UpdatedAt DESC) BETWEEN ? AND ?"
    )
    params.extend([offset + 1, offset + limit])
    return [_row_to_summary(r) for r in teradata.fetch_all(sql, params)]


def get_note(note_id: int, *, include_deleted: bool = False) -> NoteDetail | None:
    status_clause = "" if include_deleted else " AND NoteStatus <> 'deleted'"
    row = teradata.fetch_one(
        "SELECT NoteId, NoteTitle, NoteBody, NoteSummary, NoteKeywords, ProjectId, SourceDocumentId, "
        f"NoteStatus, CreatedAt, UpdatedAt FROM SB_Note WHERE NoteId = ?{status_clause}",
        [note_id],
    )
    if not row:
        return None
    note = NoteDetail(
        note_id=int(row[0]),
        title=row[1],
        body=str(row[2] or ""),
        summary=row[3],
        keywords=_loads(row[4]),
        project_id=int(row[5]) if row[5] is not None else None,
        source_document_id=int(row[6]) if row[6] is not None else None,
        status=row[7],
        created_at=row[8],
        updated_at=row[9],
        outgoing_links=list_links("note", int(row[0])),
        backlinks=list_backlinks("note", int(row[0])),
    )
    return note


def update_note(note_id: int, fields: dict) -> None:
    allowed = {
        "title": "NoteTitle",
        "body": "NoteBody",
        "summary": "NoteSummary",
        "project_id": "ProjectId",
        "source_document_id": "SourceDocumentId",
    }
    sets: list[str] = []
    params: list[object] = []
    for key, col in allowed.items():
        if key in fields:
            value = fields[key]
            if key == "title" and value is not None:
                value = str(value)[:500]
            elif key == "summary" and value is not None:
                value = str(value)[:4000]
            sets.append(f"{col} = ?")
            params.append(value)
    if "keywords" in fields:
        sets.append("NoteKeywords = ?")
        params.append(json.dumps(fields["keywords"] or [], ensure_ascii=False)[:2000])
    if not sets:
        return
    sets.append("UpdatedAt = ?")
    params.extend([_now(), note_id])
    teradata.execute(f"UPDATE SB_Note SET {', '.join(sets)} WHERE NoteId = ?", params)
    if "body" in fields:
        sync_wiki_links(note_id, str(fields.get("body") or ""))


def delete_note(note_id: int) -> None:
    teradata.execute(
        "UPDATE SB_Note SET NoteStatus = 'deleted', UpdatedAt = ? WHERE NoteId = ?", [_now(), note_id]
    )


def restore_note(note_id: int) -> None:
    teradata.execute(
        "UPDATE SB_Note SET NoteStatus = 'active', UpdatedAt = ? WHERE NoteId = ?",
        [_now(), note_id],
    )


def permanently_delete_note(note_id: int) -> None:
    teradata.execute(
        "DELETE FROM SB_KnowledgeLink "
        "WHERE (FromType = 'note' AND FromId = ?) OR (ToType = 'note' AND ToId = ?)",
        [note_id, note_id],
    )
    _ensure_suggestion_table()
    teradata.execute(
        "DELETE FROM SB_LinkSuggestion "
        "WHERE (FromType = 'note' AND FromId = ?) OR (ToType = 'note' AND ToId = ?)",
        [note_id, note_id],
    )
    teradata.execute("DELETE FROM SB_Note WHERE NoteId = ?", [note_id])


def create_link(
    *,
    from_type: str,
    from_id: int,
    to_type: str,
    to_id: int,
    relation: str = "related",
    weight: float = 1.0,
) -> int:
    existing = teradata.fetch_one(
        "SELECT LinkId FROM SB_KnowledgeLink "
        "WHERE FromType = ? AND FromId = ? AND ToType = ? AND ToId = ? AND LinkRelation = ?",
        [from_type[:30], from_id, to_type[:30], to_id, relation[:100]],
    )
    if existing:
        return int(existing[0])
    teradata.execute(
        "INSERT INTO SB_KnowledgeLink "
        "(FromType, FromId, ToType, ToId, LinkRelation, LinkWeight, CreatedAt) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            from_type[:30],
            from_id,
            to_type[:30],
            to_id,
            relation[:100],
            float(weight),
            _now(),
        ],
    )
    row = teradata.fetch_one(
        "SELECT MAX(LinkId) FROM SB_KnowledgeLink WHERE FromType = ? AND FromId = ?",
        [from_type[:30], from_id],
    )
    return int(row[0])


def list_links(from_type: str, from_id: int) -> list[KnowledgeLink]:
    rows = teradata.fetch_all(
        "SELECT LinkId, FromType, FromId, ToType, ToId, LinkRelation, LinkWeight, CreatedAt "
        "FROM SB_KnowledgeLink WHERE FromType = ? AND FromId = ? ORDER BY CreatedAt DESC",
        [from_type, from_id],
    )
    return [_row_to_link(r) for r in rows]


def list_backlinks(to_type: str, to_id: int) -> list[KnowledgeLink]:
    rows = teradata.fetch_all(
        "SELECT LinkId, FromType, FromId, ToType, ToId, LinkRelation, LinkWeight, CreatedAt "
        "FROM SB_KnowledgeLink WHERE ToType = ? AND ToId = ? ORDER BY CreatedAt DESC",
        [to_type, to_id],
    )
    return [_row_to_link(r) for r in rows]


def delete_link(link_id: int) -> None:
    teradata.execute("DELETE FROM SB_KnowledgeLink WHERE LinkId = ?", [link_id])


def list_link_suggestions(
    from_type: str,
    from_id: int,
    *,
    status: str | None = "pending",
) -> list[LinkSuggestion]:
    _ensure_suggestion_table()
    where = ["FromType = ?", "FromId = ?"]
    params: list[object] = [from_type, from_id]
    if status:
        where.append("SuggestionStatus = ?")
        params.append(status)
    sql = (
        "SELECT SuggestionId, FromType, FromId, ToType, ToId, SuggestedRelation, "
        "Reason, Evidence, Confidence, SuggestionStatus, CreatedAt, UpdatedAt "
        "FROM SB_LinkSuggestion WHERE "
        + " AND ".join(where)
        + " ORDER BY Confidence DESC, UpdatedAt DESC"
    )
    return [_row_to_suggestion(r) for r in teradata.fetch_all(sql, params)]


def create_link_suggestions(from_type: str, from_id: int, suggestions: list[dict]) -> list[LinkSuggestion]:
    _ensure_suggestion_table()
    now = _now()
    for suggestion in suggestions:
        to_type = str(suggestion.get("to_type") or "")[:30]
        to_id = suggestion.get("to_id")
        if to_type not in {"document", "note", "project"} or to_id is None:
            continue
        to_id = int(to_id)
        if to_type == from_type and to_id == from_id:
            continue
        existing_link = teradata.fetch_one(
            "SELECT LinkId FROM SB_KnowledgeLink "
            "WHERE FromType = ? AND FromId = ? AND ToType = ? AND ToId = ?",
            [from_type, from_id, to_type, to_id],
        )
        if existing_link:
            continue
        existing_suggestion = teradata.fetch_one(
            "SELECT SuggestionId FROM SB_LinkSuggestion "
            "WHERE FromType = ? AND FromId = ? AND ToType = ? AND ToId = ? "
            "AND SuggestionStatus IN ('pending', 'accepted', 'rejected')",
            [from_type, from_id, to_type, to_id],
        )
        if existing_suggestion:
            continue
        teradata.execute(
            "INSERT INTO SB_LinkSuggestion "
            "(FromType, FromId, ToType, ToId, SuggestedRelation, Reason, Evidence, "
            "Confidence, SuggestionStatus, CreatedAt, UpdatedAt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                from_type[:30],
                from_id,
                to_type,
                to_id,
                str(suggestion.get("relation") or "related")[:100],
                str(suggestion.get("reason") or "")[:2000],
                str(suggestion.get("evidence") or "")[:2000],
                float(suggestion.get("confidence") or 0.5),
                "pending",
                now,
                now,
            ],
        )
    return list_link_suggestions(from_type, from_id)


def update_link_suggestion_status(suggestion_id: int, status: str) -> LinkSuggestion | None:
    _ensure_suggestion_table()
    if status not in {"accepted", "rejected"}:
        raise ValueError("unsupported suggestion status")
    suggestion = get_link_suggestion(suggestion_id)
    if not suggestion:
        return None
    if status == "accepted":
        create_link(
            from_type=suggestion.from_type,
            from_id=suggestion.from_id,
            to_type=suggestion.to_type,
            to_id=suggestion.to_id,
            relation=suggestion.suggested_relation or "related",
            weight=float(suggestion.confidence or 1.0),
        )
    teradata.execute(
        "UPDATE SB_LinkSuggestion SET SuggestionStatus = ?, UpdatedAt = ? WHERE SuggestionId = ?",
        [status, _now(), suggestion_id],
    )
    return get_link_suggestion(suggestion_id)


def get_link_suggestion(suggestion_id: int) -> LinkSuggestion | None:
    _ensure_suggestion_table()
    row = teradata.fetch_one(
        "SELECT SuggestionId, FromType, FromId, ToType, ToId, SuggestedRelation, "
        "Reason, Evidence, Confidence, SuggestionStatus, CreatedAt, UpdatedAt "
        "FROM SB_LinkSuggestion WHERE SuggestionId = ?",
        [suggestion_id],
    )
    return _row_to_suggestion(row) if row else None


def iter_searchable_notes() -> list[dict]:
    rows = teradata.fetch_all(
        "SELECT NoteId, NoteTitle, NoteBody, NoteSummary, NoteKeywords, ProjectId, UpdatedAt "
        "FROM SB_Note WHERE NoteStatus <> 'deleted'"
    )
    out = []
    for r in rows:
        out.append(
            {
                "note_id": int(r[0]),
                "title": r[1],
                "body": str(r[2] or ""),
                "summary": r[3],
                "keywords": _loads(r[4]),
                "project_id": int(r[5]) if r[5] is not None else None,
                "updated_at": r[6],
            }
        )
    return out


def find_note_by_title(title: str) -> NoteSummary | None:
    row = teradata.fetch_one(
        "SELECT NoteId, NoteTitle, NoteSummary, NoteKeywords, ProjectId, SourceDocumentId, "
        "NoteStatus, CreatedAt, UpdatedAt FROM SB_Note "
        "WHERE NoteTitle = ? AND NoteStatus <> 'deleted' "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY UpdatedAt DESC) = 1",
        [title[:500]],
    )
    return _row_to_summary(row) if row else None


def sync_wiki_links(note_id: int, body: str) -> None:
    """Replace auto-managed [[note title]] links for a note."""
    teradata.execute(
        "DELETE FROM SB_KnowledgeLink WHERE FromType = 'note' AND FromId = ? AND LinkRelation = 'wiki'",
        [note_id],
    )
    titles = []
    seen = set()
    for raw in _WIKI_LINK_RE.findall(body or ""):
        title = raw.strip()
        if title and title not in seen:
            titles.append(title)
            seen.add(title)
    for title in titles:
        target = find_note_by_title(title)
        if target and target.note_id != note_id:
            create_link(
                from_type="note",
                from_id=note_id,
                to_type="note",
                to_id=target.note_id,
                relation="wiki",
            )


def _row_to_summary(r: tuple) -> NoteSummary:
    return NoteSummary(
        note_id=int(r[0]),
        title=r[1],
        summary=r[2],
        keywords=_loads(r[3]),
        project_id=int(r[4]) if r[4] is not None else None,
        source_document_id=int(r[5]) if r[5] is not None else None,
        status=r[6],
        created_at=r[7],
        updated_at=r[8],
    )


def _row_to_link(r: tuple) -> KnowledgeLink:
    from_type, from_id, to_type, to_id = r[1], int(r[2]), r[3], int(r[4])
    return KnowledgeLink(
        link_id=int(r[0]),
        from_type=from_type,
        from_id=from_id,
        from_title=_object_title(from_type, from_id),
        to_type=to_type,
        to_id=to_id,
        to_title=_object_title(to_type, to_id),
        relation=r[5],
        weight=float(r[6]) if r[6] is not None else None,
        created_at=r[7],
    )


def _row_to_suggestion(r: tuple) -> LinkSuggestion:
    from_type, from_id, to_type, to_id = r[1], int(r[2]), r[3], int(r[4])
    return LinkSuggestion(
        suggestion_id=int(r[0]),
        from_type=from_type,
        from_id=from_id,
        from_title=_object_title(from_type, from_id),
        to_type=to_type,
        to_id=to_id,
        to_title=_object_title(to_type, to_id),
        suggested_relation=r[5],
        reason=r[6],
        evidence=r[7],
        confidence=float(r[8]) if r[8] is not None else None,
        status=r[9],
        created_at=r[10],
        updated_at=r[11],
    )


def _object_title(obj_type: str, obj_id: int) -> str | None:
    if obj_type == "note":
        row = teradata.fetch_one("SELECT NoteTitle FROM SB_Note WHERE NoteId = ?", [obj_id])
    elif obj_type == "document":
        row = teradata.fetch_one("SELECT DocTitle FROM SB_Document WHERE DocumentId = ?", [obj_id])
    elif obj_type == "project":
        row = teradata.fetch_one("SELECT ProjectName FROM SB_Project WHERE ProjectId = ?", [obj_id])
    else:
        return None
    return str(row[0]) if row and row[0] is not None else None
