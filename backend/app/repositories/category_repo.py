"""Data access for SB_DocumentCategory."""
from __future__ import annotations

from app.db import teradata
from app.schemas.models import Category


def list_categories() -> list[Category]:
    rows = teradata.fetch_all(
        "SELECT c.CategoryId, c.CategoryName, c.ParentCategoryId, c.Description, c.IsActive, "
        "(SELECT COUNT(*) FROM SB_Document d WHERE d.Category = c.CategoryName) "
        "FROM SB_DocumentCategory c ORDER BY c.CategoryId"
    )
    return [
        Category(
            category_id=int(r[0]),
            category_name=r[1],
            parent_category_id=int(r[2]) if r[2] is not None else None,
            description=r[3],
            is_active=bool(r[4]),
            document_count=int(r[5]) if r[5] is not None else 0,
        )
        for r in rows
    ]


def create_category(name: str, description: str | None, parent_id: int | None) -> None:
    teradata.execute(
        "INSERT INTO SB_DocumentCategory (CategoryName, Description, ParentCategoryId, IsActive) "
        "SELECT ?, ?, ?, 1 FROM (SELECT 1 AS d) t "
        "WHERE NOT EXISTS (SELECT 1 FROM SB_DocumentCategory c WHERE c.CategoryName = ?)",
        [name, description, parent_id, name],
    )


def set_active(category_id: int, active: bool) -> None:
    teradata.execute(
        "UPDATE SB_DocumentCategory SET IsActive = ? WHERE CategoryId = ?",
        [1 if active else 0, category_id],
    )
