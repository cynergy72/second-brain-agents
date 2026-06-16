"""Data access for persisted chat conversations."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from app.db import teradata
from app.schemas.models import ConversationDetail, ConversationSummary, ConversationTurn, SourceCard


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def create_conversation(
    *, title: str, project_id: int | None = None, category: str | None = None
) -> int:
    now = _now()
    teradata.execute(
        "INSERT INTO SB_Conversation (ConversationTitle, ProjectId, ConversationCategory, CreatedAt, UpdatedAt) "
        "VALUES (?, ?, ?, ?, ?)",
        [title[:500], project_id, (category or "")[:200], now, now],
    )
    row = teradata.fetch_one(
        "SELECT MAX(ConversationId) FROM SB_Conversation WHERE ConversationTitle = ?", [title[:500]]
    )
    return int(row[0])


def touch(conversation_id: int) -> None:
    teradata.execute(
        "UPDATE SB_Conversation SET UpdatedAt = ? WHERE ConversationId = ?",
        [_now(), conversation_id],
    )


def add_turn(
    *,
    conversation_id: int,
    role: str,
    message: str,
    sources: list[SourceCard] | None = None,
) -> int:
    teradata.execute(
        "INSERT INTO SB_ConversationTurn (ConversationId, TurnRole, MessageText, SourceJson, CreatedAt) "
        "VALUES (?, ?, ?, ?, ?)",
        [
            conversation_id,
            role[:30],
            message,
            json.dumps([s.model_dump() for s in sources or []], ensure_ascii=False),
            _now(),
        ],
    )
    touch(conversation_id)
    row = teradata.fetch_one(
        "SELECT MAX(TurnId) FROM SB_ConversationTurn WHERE ConversationId = ?",
        [conversation_id],
    )
    return int(row[0])


def list_conversations(limit: int = 40, offset: int = 0) -> list[ConversationSummary]:
    rows = teradata.fetch_all(
        "SELECT ConversationId, ConversationTitle, ProjectId, ConversationCategory, CreatedAt, UpdatedAt "
        "FROM SB_Conversation "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY UpdatedAt DESC) BETWEEN ? AND ?",
        [offset + 1, offset + limit],
    )
    return [_row_to_summary(r) for r in rows]


def get_conversation(conversation_id: int) -> ConversationDetail | None:
    row = teradata.fetch_one(
        "SELECT ConversationId, ConversationTitle, ProjectId, ConversationCategory, CreatedAt, UpdatedAt "
        "FROM SB_Conversation WHERE ConversationId = ?",
        [conversation_id],
    )
    if not row:
        return None
    return ConversationDetail(**_row_to_summary(row).model_dump(), turns=list_turns(conversation_id))


def list_turns(conversation_id: int) -> list[ConversationTurn]:
    rows = teradata.fetch_all(
        "SELECT TurnId, ConversationId, TurnRole, MessageText, SourceJson, CreatedAt "
        "FROM SB_ConversationTurn WHERE ConversationId = ? ORDER BY CreatedAt, TurnId",
        [conversation_id],
    )
    return [_row_to_turn(r) for r in rows]


def _row_to_summary(r: tuple) -> ConversationSummary:
    return ConversationSummary(
        conversation_id=int(r[0]),
        title=r[1],
        project_id=int(r[2]) if r[2] is not None else None,
        category=r[3] or None,
        created_at=r[4],
        updated_at=r[5],
    )


def _row_to_turn(r: tuple) -> ConversationTurn:
    raw_sources = []
    if r[4]:
        try:
            data = json.loads(str(r[4]))
            raw_sources = data if isinstance(data, list) else []
        except json.JSONDecodeError:
            raw_sources = []
    return ConversationTurn(
        turn_id=int(r[0]),
        conversation_id=int(r[1]),
        role=r[2],
        message=str(r[3] or ""),
        sources=raw_sources,
        created_at=r[5],
    )
