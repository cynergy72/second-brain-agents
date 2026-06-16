from __future__ import annotations

from fastapi import APIRouter

from app.repositories import review_repo

router = APIRouter(prefix="/api/review", tags=["review"])


@router.get("/daily")
def daily_review():
    return review_repo.daily_review()


@router.get("/graph")
def knowledge_graph():
    return review_repo.graph()
