"""Data access for SB_Project and project↔document links."""
from __future__ import annotations

import re
from datetime import datetime, timezone

from app.config import get_settings
from app.db import teradata


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def slug_folder(name: str) -> str:
    s = re.sub(r"[^\w\s\-]", "", name, flags=re.UNICODE).strip()
    s = re.sub(r"[\s\-]+", "_", s)
    return s[:120] or "project"


def _ensure_folder(folder_name: str) -> None:
    (get_settings().sb_projects / folder_name).mkdir(parents=True, exist_ok=True)


def create_project(
    name: str, customer: str | None = None, status: str = "active", description: str | None = None
) -> int:
    folder = slug_folder(name)
    existing = find_by_folder(folder)
    if existing is not None:
        return existing
    teradata.execute(
        "INSERT INTO SB_Project (ProjectName, Customer, Status, Description, FolderName, "
        "Color, CreatedAt, UpdatedAt) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [name[:300], (customer or "")[:300], status[:30], (description or "")[:4000],
         folder[:300], "#7c6cff", _now(), _now()],
    )
    _ensure_folder(folder)
    row = teradata.fetch_one("SELECT MAX(ProjectId) FROM SB_Project WHERE FolderName = ?", [folder])
    return int(row[0])


def find_by_folder(folder_name: str) -> int | None:
    row = teradata.fetch_one(
        "SELECT ProjectId FROM SB_Project WHERE FolderName = ?", [folder_name]
    )
    return int(row[0]) if row else None


def get_or_create_by_folder(folder_name: str) -> int:
    """Used by the projects watcher when a file appears in a folder."""
    pid = find_by_folder(folder_name)
    if pid is not None:
        return pid
    teradata.execute(
        "INSERT INTO SB_Project (ProjectName, Status, FolderName, Color, CreatedAt, UpdatedAt) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        [folder_name[:300], "active", folder_name[:300], "#7c6cff", _now(), _now()],
    )
    _ensure_folder(folder_name)
    row = teradata.fetch_one(
        "SELECT MAX(ProjectId) FROM SB_Project WHERE FolderName = ?", [folder_name]
    )
    return int(row[0])


def folder_name(project_id: int) -> str | None:
    row = teradata.fetch_one("SELECT FolderName FROM SB_Project WHERE ProjectId = ?", [project_id])
    return row[0] if row else None


def list_projects() -> list[dict]:
    rows = teradata.fetch_all(
        "SELECT p.ProjectId, p.ProjectName, p.Customer, p.Status, p.Description, p.FolderName, "
        "p.Color, p.UpdatedAt, "
        "(SELECT COUNT(*) FROM SB_Document d WHERE d.ProjectId = p.ProjectId), "
        "(SELECT MAX(d2.CreatedAt) FROM SB_Document d2 WHERE d2.ProjectId = p.ProjectId) "
        "FROM SB_Project p ORDER BY p.UpdatedAt DESC"
    )
    return [_row(r) for r in rows]


def get_project(project_id: int) -> dict | None:
    row = teradata.fetch_one(
        "SELECT p.ProjectId, p.ProjectName, p.Customer, p.Status, p.Description, p.FolderName, "
        "p.Color, p.UpdatedAt, "
        "(SELECT COUNT(*) FROM SB_Document d WHERE d.ProjectId = p.ProjectId), "
        "(SELECT MAX(d2.CreatedAt) FROM SB_Document d2 WHERE d2.ProjectId = p.ProjectId) "
        "FROM SB_Project p WHERE p.ProjectId = ?",
        [project_id],
    )
    return _row(row) if row else None


def update_project(project_id: int, fields: dict) -> None:
    allowed = {"ProjectName": "name", "Customer": "customer", "Status": "status",
               "Description": "description"}
    sets, params = [], []
    for col, key in allowed.items():
        if key in fields and fields[key] is not None:
            sets.append(f"{col} = ?")
            params.append(str(fields[key]))
    if not sets:
        return
    sets.append("UpdatedAt = ?")
    params.append(_now())
    params.append(project_id)
    teradata.execute(f"UPDATE SB_Project SET {', '.join(sets)} WHERE ProjectId = ?", params)


def touch(project_id: int) -> None:
    teradata.execute("UPDATE SB_Project SET UpdatedAt = ? WHERE ProjectId = ?", [_now(), project_id])


def assign_document(document_id: int, project_id: int | None) -> None:
    teradata.execute(
        "UPDATE SB_Document SET ProjectId = ? WHERE DocumentId = ?", [project_id, document_id]
    )


def documents(project_id: int) -> list[dict]:
    rows = teradata.fetch_all(
        "SELECT DocumentId, DocTitle, Category, SubCategory, DocumentType, Importance, "
        "StoredPath, CreatedAt FROM SB_Document WHERE ProjectId = ? "
        "ORDER BY Category, CreatedAt DESC",
        [project_id],
    )
    return [
        {
            "document_id": int(r[0]), "title": r[1], "category": r[2], "sub_category": r[3],
            "document_type": r[4], "importance": int(r[5]) if r[5] is not None else None,
            "stored_path": r[6], "created_at": r[7],
        }
        for r in rows
    ]


def _row(r: tuple) -> dict:
    return {
        "project_id": int(r[0]), "name": r[1], "customer": r[2], "status": r[3],
        "description": r[4], "folder_name": r[5], "color": r[6], "updated_at": r[7],
        "doc_count": int(r[8]) if r[8] is not None else 0, "last_activity": r[9],
    }
