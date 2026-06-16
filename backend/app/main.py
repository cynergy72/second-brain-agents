from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, conversations, documents, ingestion, items, notes, projects, review, skills
from app.config import get_settings
from app.ingestion import events, worker
from app.ingestion.watcher import InboxWatcher

_watcher: InboxWatcher | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _watcher
    settings = get_settings()
    settings.ensure_dirs()
    events.set_loop(asyncio.get_running_loop())
    worker.start()
    worker.scan_inbox()
    worker.scan_projects()
    _watcher = InboxWatcher()
    _watcher.start()
    print(f"[startup] watching {settings.sb_inbox}")
    try:
        yield
    finally:
        if _watcher:
            _watcher.stop()
        worker.stop()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Second Brain API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(ingestion.router)
    app.include_router(documents.router)
    app.include_router(chat.router)
    app.include_router(notes.router)
    app.include_router(conversations.router)
    app.include_router(items.router)
    app.include_router(review.router)
    app.include_router(skills.router)
    app.include_router(projects.router)

    @app.get("/api/health")
    def health():
        from app.db import teradata

        return {"status": "ok", "teradata_time": teradata.ping()}

    return app


app = create_app()
