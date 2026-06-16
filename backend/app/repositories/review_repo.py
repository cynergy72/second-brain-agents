"""Review and graph aggregations for rediscovery workflows."""
from __future__ import annotations

from datetime import datetime, timezone

from app.db import teradata


def _days_since(ts) -> int | None:
    if ts is None:
        return None
    if isinstance(ts, str):
        try:
            ts = datetime.fromisoformat(ts)
        except ValueError:
            return None
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    base = ts.replace(tzinfo=None) if ts.tzinfo else ts
    return max(0, (now - base).days)


def daily_review() -> dict:
    recent_docs = [
        {
            "document_id": int(r[0]),
            "title": r[1],
            "category": r[2],
            "importance": int(r[3]) if r[3] is not None else None,
            "created_at": r[4],
        }
        for r in teradata.fetch_all(
            "SELECT DocumentId, DocTitle, Category, Importance, CreatedAt FROM SB_Document "
            "QUALIFY ROW_NUMBER() OVER (ORDER BY CreatedAt DESC) <= 10"
        )
    ]
    open_items = [
        {
            "item_id": int(r[0]),
            "item_type": r[1],
            "title": r[2],
            "status": r[3],
            "priority": int(r[4]) if r[4] is not None else None,
            "project_id": int(r[5]) if r[5] is not None else None,
            "updated_at": r[6],
        }
        for r in teradata.fetch_all(
            "SELECT ItemId, ItemType, ItemTitle, ItemStatus, ItemPriority, ProjectId, UpdatedAt "
            "FROM SB_KnowledgeItem WHERE ItemType IN ('TASK','RISK') AND ItemStatus <> 'done' "
            "QUALIFY ROW_NUMBER() OVER (ORDER BY ItemPriority DESC, UpdatedAt DESC) <= 12"
        )
    ]
    stale_categories = [
        {
            "category": r[0],
            "doc_count": int(r[1]),
            "last_updated": r[2],
            "days_since": _days_since(r[2]),
        }
        for r in teradata.fetch_all(
            "SELECT Category, COUNT(*), MAX(CreatedAt) FROM SB_Document "
            "GROUP BY Category HAVING MAX(CreatedAt) < CURRENT_DATE - 45 "
            "QUALIFY ROW_NUMBER() OVER (ORDER BY MAX(CreatedAt)) <= 8"
        )
    ]

    def scalar(sql: str) -> int:
        row = teradata.fetch_one(sql)
        return int(row[0]) if row and row[0] is not None else 0

    attention = {
        "failed": scalar("SELECT COUNT(*) FROM SB_IngestionFile WHERE IngestionStatus = 'FAILED'"),
        "unsorted": scalar("SELECT COUNT(*) FROM SB_Document WHERE Category = '99_Unsorted'"),
        "open_tasks": scalar(
            "SELECT COUNT(*) FROM SB_KnowledgeItem WHERE ItemType = 'TASK' AND ItemStatus <> 'done'"
        ),
        "tracking_risks": scalar(
            "SELECT COUNT(*) FROM SB_KnowledgeItem WHERE ItemType = 'RISK' AND ItemStatus <> 'done'"
        ),
        "wiki_notes": scalar("SELECT COUNT(*) FROM SB_Note WHERE NoteStatus <> 'deleted'"),
    }
    return {
        "attention": attention,
        "recent_documents": recent_docs,
        "open_items": open_items,
        "stale_categories": stale_categories,
    }


def graph() -> dict:
    nodes: dict[str, dict] = {}
    edges: list[dict] = []

    def add_node(node_id: str, label: str | None, kind: str) -> None:
        nodes[node_id] = {"id": node_id, "label": label or node_id, "kind": kind}

    for r in teradata.fetch_all(
        "SELECT NoteId, NoteTitle FROM SB_Note WHERE NoteStatus <> 'deleted' "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY UpdatedAt DESC) <= 80"
    ):
        add_node(f"note:{int(r[0])}", r[1], "note")
    for r in teradata.fetch_all(
        "SELECT DocumentId, DocTitle FROM SB_Document "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY CreatedAt DESC) <= 80"
    ):
        add_node(f"document:{int(r[0])}", r[1], "document")
    for r in teradata.fetch_all(
        "SELECT ProjectId, ProjectName FROM SB_Project "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY UpdatedAt DESC) <= 40"
    ):
        add_node(f"project:{int(r[0])}", r[1], "project")

    for r in teradata.fetch_all(
        "SELECT FromType, FromId, ToType, ToId, LinkRelation FROM SB_KnowledgeLink "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY CreatedAt DESC) <= 200"
    ):
        source = f"{r[0]}:{int(r[1])}"
        target = f"{r[2]}:{int(r[3])}"
        if source in nodes and target in nodes:
            edges.append({"source": source, "target": target, "relation": r[4]})

    for r in teradata.fetch_all(
        "SELECT DocumentId, ProjectId FROM SB_Document WHERE ProjectId IS NOT NULL "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY CreatedAt DESC) <= 160"
    ):
        source = f"project:{int(r[1])}"
        target = f"document:{int(r[0])}"
        if source in nodes and target in nodes:
            edges.append({"source": source, "target": target, "relation": "contains"})

    connected = {e["source"] for e in edges} | {e["target"] for e in edges}
    for node_id, node in nodes.items():
        node["degree"] = sum(1 for edge in edges if edge["source"] == node_id or edge["target"] == node_id)
        node["isolated"] = node_id not in connected

    return {"nodes": list(nodes.values()), "edges": edges}
