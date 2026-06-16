from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.repositories import conversation_repo

router = APIRouter(prefix="/api", tags=["conversations"])


@router.get("/conversations")
def list_conversations(limit: int = 40, offset: int = 0):
    return conversation_repo.list_conversations(limit=limit, offset=offset)


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: int):
    conversation = conversation_repo.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(404, "Conversation not found")
    return conversation
