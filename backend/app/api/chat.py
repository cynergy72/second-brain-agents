from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse

from app.llm import rag
from app.repositories import conversation_repo
from app.schemas.models import ChatRequest

router = APIRouter(prefix="/api", tags=["chat"])


def _create_conversation(req: ChatRequest) -> int | None:
    try:
        return conversation_repo.create_conversation(
            title=req.message[:80],
            project_id=req.project_id,
            category=req.category,
        )
    except Exception as e:
        print(f"[chat] conversation persistence disabled: {e}")
        return None


def _add_turn(conversation_id: int | None, role: str, message: str, sources=None) -> None:
    if conversation_id is None:
        return
    try:
        conversation_repo.add_turn(
            conversation_id=conversation_id,
            role=role,
            message=message,
            sources=sources,
        )
    except Exception as e:
        print(f"[chat] failed to persist {role} turn: {e}")


@router.post("/chat")
async def chat(req: ChatRequest):
    """Stream RAG answer: first a 'sources' event, then 'token' events, then 'done'."""
    conversation_id = req.conversation_id
    if conversation_id is None:
        conversation_id = await asyncio.to_thread(_create_conversation, req)
    await asyncio.to_thread(_add_turn, conversation_id, "user", req.message)

    sources = await asyncio.to_thread(
        rag.retrieve,
        req.message,
        top_k=req.top_k,
        category=req.category,
        project_id=req.project_id,
    )

    async def gen():
        if conversation_id is not None:
            yield {
                "event": "conversation",
                "data": json.dumps({"conversation_id": conversation_id}, ensure_ascii=False),
            }
        yield {
            "event": "sources",
            "data": json.dumps([s.model_dump() for s in sources], ensure_ascii=False),
        }
        it = await asyncio.to_thread(lambda: iter(rag.stream_answer(req.message, sources)))
        answer = ""
        while True:
            token = await asyncio.to_thread(lambda: next(it, None))
            if token is None:
                break
            answer += token
            yield {"event": "token", "data": json.dumps({"t": token}, ensure_ascii=False)}
        await asyncio.to_thread(_add_turn, conversation_id, "assistant", answer, sources)
        yield {"event": "done", "data": "{}"}

    return EventSourceResponse(gen())
