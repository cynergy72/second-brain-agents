from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    """LLM-produced classification for an ingested document."""

    title: str = ""
    category: str = ""
    sub_category: str = ""
    summary: str = ""
    keywords: list[str] = Field(default_factory=list)
    entities: list[str] = Field(default_factory=list)
    document_type: str = ""
    importance: int = 3
    language: str = "ko"


class IngestionFile(BaseModel):
    file_id: int
    original_file_name: str | None = None
    file_path: str | None = None
    file_hash: str | None = None
    file_extension: str | None = None
    file_size_bytes: int | None = None
    ingestion_status: str | None = None
    detected_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
    # joined from SB_Document when available
    category: str | None = None
    title: str | None = None


class IngestionStep(BaseModel):
    step_name: str
    step_status: str
    log_message: str | None = None
    created_at: datetime | None = None


class DocumentSummary(BaseModel):
    document_id: int
    file_id: int | None = None
    title: str | None = None
    category: str | None = None
    sub_category: str | None = None
    summary: str | None = None
    keywords: list[str] = Field(default_factory=list)
    entities: list[str] = Field(default_factory=list)
    document_type: str | None = None
    importance: int | None = None
    language: str | None = None
    status: str | None = None
    chunk_count: int | None = None
    stored_path: str | None = None
    created_at: datetime | None = None


class Category(BaseModel):
    category_id: int
    category_name: str
    parent_category_id: int | None = None
    description: str | None = None
    is_active: bool = True
    document_count: int | None = None


class ChatRequest(BaseModel):
    message: str
    category: str | None = None
    project_id: int | None = None
    top_k: int = 6


class SourceCard(BaseModel):
    document_id: int
    chunk_id: int
    title: str | None = None
    category: str | None = None
    snippet: str
    score: float


class Stats(BaseModel):
    total_documents: int
    total_chunks: int
    today_ingested: int
    processing: int
    failed: int
    completed: int
