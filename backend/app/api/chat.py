from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse

from app.llm import rag
from app.schemas.models import ChatRequest

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
async def chat(req: ChatRequest):
    """Stream RAG answer: first a 'sources' event, then 'token' events, then 'done'."""
    sources = await asyncio.to_thread(
        rag.retrieve,
        req.message,
        top_k=req.top_k,
        category=req.category,
        project_id=req.project_id,
    )

    async def gen():
        yield {
            "event": "sources",
            "data": json.dumps([s.model_dump() for s in sources], ensure_ascii=False),
        }
        loop = asyncio.get_event_loop()
        it = await asyncio.to_thread(lambda: iter(rag.stream_answer(req.message, sources)))
        while True:
            token = await asyncio.to_thread(lambda: next(it, None))
            if token is None:
                break
            yield {"event": "token", "data": json.dumps({"t": token}, ensure_ascii=False)}
        yield {"event": "done", "data": "{}"}

    return EventSourceResponse(gen())
