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
    conversation_id: int | None = None
    top_k: int = 6


class SourceCard(BaseModel):
    source_type: str = "document"
    document_id: int | None = None
    note_id: int | None = None
    chunk_id: int | None = None
    title: str | None = None
    category: str | None = None
    snippet: str
    score: float
    match_reason: str | None = None


class Stats(BaseModel):
    total_documents: int
    total_chunks: int
    today_ingested: int
    processing: int
    failed: int
    completed: int


class NoteSummary(BaseModel):
    note_id: int
    title: str
    summary: str | None = None
    keywords: list[str] = Field(default_factory=list)
    project_id: int | None = None
    source_document_id: int | None = None
    status: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class KnowledgeLink(BaseModel):
    link_id: int
    from_type: str
    from_id: int
    from_title: str | None = None
    to_type: str
    to_id: int
    to_title: str | None = None
    relation: str | None = None
    weight: float | None = None
    created_at: datetime | None = None


class LinkSuggestion(BaseModel):
    suggestion_id: int
    from_type: str
    from_id: int
    from_title: str | None = None
    to_type: str
    to_id: int
    to_title: str | None = None
    suggested_relation: str | None = None
    reason: str | None = None
    evidence: str | None = None
    confidence: float | None = None
    status: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class NoteDetail(NoteSummary):
    body: str = ""
    outgoing_links: list[KnowledgeLink] = Field(default_factory=list)
    backlinks: list[KnowledgeLink] = Field(default_factory=list)


class ConversationSummary(BaseModel):
    conversation_id: int
    title: str | None = None
    project_id: int | None = None
    category: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ConversationTurn(BaseModel):
    turn_id: int
    conversation_id: int
    role: str
    message: str
    sources: list[dict] = Field(default_factory=list)
    created_at: datetime | None = None


class ConversationDetail(ConversationSummary):
    turns: list[ConversationTurn] = Field(default_factory=list)


class KnowledgeItem(BaseModel):
    item_id: int
    item_type: str
    title: str
    description: str | None = None
    status: str | None = None
    priority: int | None = None
    owner: str | None = None
    due_date: str | None = None
    project_id: int | None = None
    document_id: int | None = None
    note_id: int | None = None
    evidence: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
