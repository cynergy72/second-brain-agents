"""Data access for extracted facts, decisions, tasks, and risks."""
from __future__ import annotations

from datetime import datetime, timezone

from app.db import teradata
from app.schemas.models import KnowledgeItem


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def replace_document_items(document_id: int, project_id: int | None, items: list[dict]) -> None:
    teradata.execute("DELETE FROM SB_KnowledgeItem WHERE DocumentId = ?", [document_id])
    for item in items:
        create_item(
            item_type=str(item.get("item_type") or "FACT"),
            title=str(item.get("title") or "").strip(),
            description=item.get("description"),
            status=item.get("status"),
            priority=item.get("priority"),
            owner=item.get("owner"),
            due_date=item.get("due_date"),
            project_id=project_id,
            document_id=document_id,
            evidence=item.get("evidence"),
        )


def create_item(
    *,
    item_type: str,
    title: str,
    description: str | None = None,
    status: str | None = None,
    priority: int | None = None,
    owner: str | None = None,
    due_date: str | None = None,
    project_id: int | None = None,
    document_id: int | None = None,
    note_id: int | None = None,
    evidence: str | None = None,
) -> int | None:
    if not title:
        return None
    now = _now()
    teradata.execute(
        "INSERT INTO SB_KnowledgeItem "
        "(ItemType, ItemTitle, ItemDescription, ItemStatus, ItemPriority, ItemOwner, ItemDueDate, ProjectId, "
        "DocumentId, NoteId, ItemEvidence, CreatedAt, UpdatedAt) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            item_type[:30].upper(),
            title[:500],
            (description or "")[:4000],
            (status or "open")[:30],
            _priority(priority),
            (owner or "")[:200],
            due_date or None,
            project_id,
            document_id,
            note_id,
            (evidence or "")[:4000],
            now,
            now,
        ],
    )
    row = teradata.fetch_one("SELECT MAX(ItemId) FROM SB_KnowledgeItem WHERE ItemTitle = ?", [title[:500]])
    return int(row[0]) if row else None


def list_items(
    *,
    item_type: str | None = None,
    status: str | None = None,
    project_id: int | None = None,
    limit: int = 100,
) -> list[KnowledgeItem]:
    where, params = [], []
    if item_type:
        where.append("ItemType = ?")
        params.append(item_type.upper())
    if status:
        where.append("ItemStatus = ?")
        params.append(status)
    if project_id is not None:
        where.append("ProjectId = ?")
        params.append(project_id)
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    rows = teradata.fetch_all(
        "SELECT ItemId, ItemType, ItemTitle, ItemDescription, ItemStatus, ItemPriority, ItemOwner, "
        "CAST(ItemDueDate AS VARCHAR(20)), ProjectId, DocumentId, NoteId, ItemEvidence, CreatedAt, UpdatedAt "
        f"FROM SB_KnowledgeItem {clause} "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY UpdatedAt DESC) <= ?",
        params + [limit],
    )
    return [_row(r) for r in rows]


def briefing(project_id: int | None = None) -> dict:
    items = list_items(project_id=project_id, limit=200)
    grouped = {kind: [] for kind in ("FACT", "DECISION", "TASK", "RISK")}
    for item in items:
        grouped.setdefault(item.item_type, []).append(item.model_dump())
    return grouped


def update_item(item_id: int, fields: dict) -> None:
    allowed = {
        "status": "ItemStatus",
        "priority": "ItemPriority",
        "owner": "ItemOwner",
        "due_date": "ItemDueDate",
        "title": "ItemTitle",
        "description": "ItemDescription",
    }
    sets, params = [], []
    for key, col in allowed.items():
        if key in fields:
            sets.append(f"{col} = ?")
            params.append(fields[key])
    if not sets:
        return
    sets.append("UpdatedAt = ?")
    params.extend([_now(), item_id])
    teradata.execute(f"UPDATE SB_KnowledgeItem SET {', '.join(sets)} WHERE ItemId = ?", params)


def _priority(value) -> int:
    try:
        return min(5, max(1, int(value)))
    except (TypeError, ValueError):
        return 3


def _row(r: tuple) -> KnowledgeItem:
    return KnowledgeItem(
        item_id=int(r[0]),
        item_type=r[1],
        title=r[2],
        description=r[3],
        status=r[4],
        priority=int(r[5]) if r[5] is not None else None,
        owner=r[6],
        due_date=r[7],
        project_id=int(r[8]) if r[8] is not None else None,
        document_id=int(r[9]) if r[9] is not None else None,
        note_id=int(r[10]) if r[10] is not None else None,
        evidence=r[11],
        created_at=r[12],
        updated_at=r[13],
    )
