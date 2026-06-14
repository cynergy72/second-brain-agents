"""Data access for SB_IngestionFile and SB_IngestionLog."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from app.db import teradata
from app.schemas.models import IngestionFile, IngestionStep


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def create_file(
    *,
    original_name: str,
    file_path: str,
    file_extension: str,
    file_size: int,
    watch_dir: str,
    status: str = "DETECTED",
) -> int:
    """Insert an ingestion record and return its generated FileId."""
    detected = _now()
    teradata.execute(
        "INSERT INTO SB_IngestionFile "
        "(OriginalFileName, FilePath, FileExtension, FileSizeBytes, WatchDirectory, "
        " IngestionStatus, DetectedAt) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [original_name, file_path, file_extension, file_size, watch_dir, status, detected],
    )
    # Identify the just-inserted row by path + microsecond timestamp (FilePath alone
    # is not unique for project files, which keep a stable in-place path).
    row = teradata.fetch_one(
        "SELECT MAX(FileId) FROM SB_IngestionFile WHERE FilePath = ? AND DetectedAt = ?",
        [file_path, detected],
    )
    return int(row[0])


def set_status(
    file_id: int,
    status: str,
    *,
    file_hash: str | None = None,
    error: str | None = None,
    started: bool = False,
    completed: bool = False,
) -> None:
    sets = ["IngestionStatus = ?"]
    params: list = [status]
    if file_hash is not None:
        sets.append("FileHash = ?")
        params.append(file_hash)
    if error is not None:
        sets.append("ErrorMessage = ?")
        params.append(error[:4000])
    if started:
        sets.append("StartedAt = ?")
        params.append(_now())
    if completed:
        sets.append("CompletedAt = ?")
        params.append(_now())
    params.append(file_id)
    teradata.execute(f"UPDATE SB_IngestionFile SET {', '.join(sets)} WHERE FileId = ?", params)


def hash_for_file(file_id: int) -> str | None:
    row = teradata.fetch_one("SELECT FileHash FROM SB_IngestionFile WHERE FileId = ?", [file_id])
    return row[0] if row else None


def find_by_hash(file_hash: str) -> int | None:
    row = teradata.fetch_one(
        "SELECT FileId FROM SB_IngestionFile "
        "WHERE FileHash = ? AND IngestionStatus = 'COMPLETED'",
        [file_hash],
    )
    return int(row[0]) if row else None


def log_step(file_id: int, step: str, status: str, message: str | None = None) -> None:
    teradata.execute(
        "INSERT INTO SB_IngestionLog (FileId, StepName, StepStatus, LogMessage, CreatedAt) "
        "VALUES (?, ?, ?, ?, ?)",
        [file_id, step, status, (message or "")[:4000], _now()],
    )


def list_files(
    *, status: str | None = None, category: str | None = None, limit: int = 100, offset: int = 0
) -> list[IngestionFile]:
    where, params = [], []
    if status:
        where.append("f.IngestionStatus = ?")
        params.append(status)
    if category:
        where.append("d.Category = ?")
        params.append(category)
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    sql = (
        "SELECT f.FileId, f.OriginalFileName, f.FilePath, f.FileHash, f.FileExtension, "
        "f.FileSizeBytes, f.IngestionStatus, f.DetectedAt, f.StartedAt, f.CompletedAt, "
        "f.ErrorMessage, d.Category, d.DocTitle "
        "FROM SB_IngestionFile f LEFT JOIN SB_Document d ON d.FileId = f.FileId "
        f"{clause} QUALIFY ROW_NUMBER() OVER (ORDER BY f.DetectedAt DESC) "
        "BETWEEN ? AND ?"
    )
    params.extend([offset + 1, offset + limit])
    rows = teradata.fetch_all(sql, params)
    return [_row_to_file(r) for r in rows]


def get_file(file_id: int) -> IngestionFile | None:
    row = teradata.fetch_one(
        "SELECT f.FileId, f.OriginalFileName, f.FilePath, f.FileHash, f.FileExtension, "
        "f.FileSizeBytes, f.IngestionStatus, f.DetectedAt, f.StartedAt, f.CompletedAt, "
        "f.ErrorMessage, d.Category, d.DocTitle "
        "FROM SB_IngestionFile f LEFT JOIN SB_Document d ON d.FileId = f.FileId "
        "WHERE f.FileId = ?",
        [file_id],
    )
    return _row_to_file(row) if row else None


def get_steps(file_id: int) -> list[IngestionStep]:
    rows = teradata.fetch_all(
        "SELECT StepName, StepStatus, LogMessage, CreatedAt FROM SB_IngestionLog "
        "WHERE FileId = ? ORDER BY LogId",
        [file_id],
    )
    return [
        IngestionStep(step_name=r[0], step_status=r[1], log_message=r[2], created_at=r[3])
        for r in rows
    ]


def _row_to_file(r: tuple) -> IngestionFile:
    return IngestionFile(
        file_id=int(r[0]),
        original_file_name=r[1],
        file_path=r[2],
        file_hash=r[3],
        file_extension=r[4],
        file_size_bytes=int(r[5]) if r[5] is not None else None,
        ingestion_status=r[6],
        detected_at=r[7],
        started_at=r[8],
        completed_at=r[9],
        error_message=r[10],
        category=r[11],
        title=r[12],
    )
