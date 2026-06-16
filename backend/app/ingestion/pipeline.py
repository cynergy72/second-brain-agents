"""End-to-end processing for a single file in the processing/ directory."""
from __future__ import annotations

import shutil
from pathlib import Path

from app.config import get_settings
from app.embeddings.bge_m3 import embed_texts
from app.ingestion import events
from app.ingestion.chunking import count_tokens, split_into_chunks
from app.ingestion.hashing import calculate_file_hash
from app.ingestion import taxonomy
from app.ingestion.parsers import SUPPORTED, UnsupportedFileType, extract_text
from app.llm import vector_search
from app.llm.classifier import classify_with_llm
from app.llm.item_extractor import extract_items
from app.repositories import document_repo, ingestion_repo, item_repo


def _emit(file_id: int, status: str, step: str | None = None, message: str | None = None) -> None:
    events.publish(
        {"type": "file", "file_id": file_id, "status": status, "step": step, "message": message}
    )


class DuplicateFile(Exception):
    pass


def process_file(
    file_id: int,
    processing_path: Path,
    *,
    project_id: int | None = None,
    in_place: bool = False,
) -> dict:
    """Run the full pipeline. Raises on failure (caller moves file to failed/).

    When `in_place` (project files), the original is left where it is — extracted
    and indexed but not moved into the topic library. `project_id` tags membership.
    """
    s = get_settings()
    ingestion_repo.set_status(file_id, "PROCESSING", started=True)
    _emit(file_id, "PROCESSING", "start")

    # 1. hash + duplicate check
    file_hash = calculate_file_hash(processing_path)
    existing = ingestion_repo.find_by_hash(file_hash)
    if existing is not None:
        ingestion_repo.set_status(file_id, "DUPLICATED", file_hash=file_hash, completed=True)
        ingestion_repo.log_step(file_id, "hash", "DUPLICATED", f"matches FileId {existing}")
        _emit(file_id, "DUPLICATED", "hash")
        raise DuplicateFile(str(existing))
    ingestion_repo.set_status(file_id, "PROCESSING", file_hash=file_hash)
    ingestion_repo.log_step(file_id, "hash", "OK", file_hash)
    _emit(file_id, "PROCESSING", "hash")

    # 2. extract text
    if processing_path.suffix.lower() not in SUPPORTED:
        raise UnsupportedFileType(processing_path.suffix)
    text = extract_text(processing_path)
    ingestion_repo.log_step(file_id, "parse", "OK", f"{len(text)} chars")
    _emit(file_id, "PROCESSING", "parse")

    # 3. classify
    meta = classify_with_llm(text)
    ingestion_repo.log_step(file_id, "classify", "OK", f"{meta.category} / {meta.title}")
    _emit(file_id, "PROCESSING", "classify", meta.category)

    # 4. chunk
    chunks = split_into_chunks(text)
    if not chunks:
        raise ValueError("No content chunks produced")
    ingestion_repo.log_step(file_id, "chunk", "OK", f"{len(chunks)} chunks")
    _emit(file_id, "PROCESSING", "chunk", f"{len(chunks)} chunks")

    # 5. embed (batched)
    embeddings = embed_texts(chunks)
    if len(embeddings) != len(chunks):
        raise ValueError("Embedding count mismatch")
    ingestion_repo.log_step(file_id, "embed", "OK", f"{len(embeddings)} vectors")
    _emit(file_id, "PROCESSING", "embed")

    # 6. determine stored path + persist document + chunks
    if in_place:
        # project file: leave it where it is; record its path under projects/
        try:
            stored_rel = str(processing_path.relative_to(s.sb_projects))
        except ValueError:
            stored_rel = processing_path.name
        dest_path = processing_path
    else:
        rel_dir = taxonomy.relpath(meta.category, meta.sub_category)
        dest_dir = s.sb_library / rel_dir
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = _unique(dest_dir / processing_path.name)
        stored_rel = str(dest_path.relative_to(s.sb_library))

    document_id = document_repo.create_document(
        file_id, meta, len(chunks), stored_rel, project_id=project_id
    )
    for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
        document_repo.add_chunk(document_id, file_id, i, chunk, emb, count_tokens(chunk))
    ingestion_repo.log_step(file_id, "save", "OK", f"DocumentId {document_id}")
    try:
        items = extract_items(text, meta)
        item_repo.replace_document_items(document_id, project_id, items)
        ingestion_repo.log_step(file_id, "extract_items", "OK", f"{len(items)} items")
    except Exception as e:
        ingestion_repo.log_step(file_id, "extract_items", "WARN", str(e)[:4000])
    vector_search.invalidate()

    # 7. file the original into the organized library (skip for in-place project files)
    if not in_place:
        shutil.move(str(processing_path), str(dest_path))
        ingestion_repo.log_step(file_id, "store", "OK", stored_rel)
    else:
        ingestion_repo.log_step(file_id, "store", "OK", f"in place: {stored_rel}")

    ingestion_repo.set_status(file_id, "COMPLETED", completed=True)
    _emit(file_id, "COMPLETED", "store", meta.category)
    return {
        "document_id": document_id,
        "category": meta.category,
        "stored_path": stored_rel,
        "title": meta.title,
    }


def archive(processing_path: Path) -> None:
    s = get_settings()
    dest = s.sb_archive / processing_path.name
    shutil.move(str(processing_path), str(_unique(dest)))


def move_to_failed(processing_path: Path) -> None:
    s = get_settings()
    if processing_path.exists():
        dest = s.sb_failed / processing_path.name
        shutil.move(str(processing_path), str(_unique(dest)))


def _unique(dest: Path) -> Path:
    if not dest.exists():
        return dest
    stem, suffix = dest.stem, dest.suffix
    i = 1
    while True:
        cand = dest.with_name(f"{stem}__{i}{suffix}")
        if not cand.exists():
            return cand
        i += 1
