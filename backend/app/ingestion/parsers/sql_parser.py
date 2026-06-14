"""SQL-aware extraction.

SQL is indexed statement-by-statement so retrieval returns whole DDL/DML units
(not arbitrary token windows). Each statement is annotated with its object
(`-- TABLE schema.name`) so a query like "fss db config 테이블 구조" matches.
The original .sql file is left untouched; this text is only for embedding.
"""
from __future__ import annotations

import re
from pathlib import Path

_OBJ = re.compile(
    r"\b(CREATE|REPLACE|ALTER|DROP)\s+"
    r"(?:OR\s+REPLACE\s+)?"
    r"(?:MULTISET\s+|SET\s+|VOLATILE\s+|GLOBAL\s+TEMPORARY\s+)*"
    r"(TABLE|VIEW|PROCEDURE|MACRO|FUNCTION|DATABASE|USER|INDEX|TRIGGER)\s+"
    r'([\w".]+)',
    re.IGNORECASE,
)
_INSERT = re.compile(r"\bINSERT\s+INTO\s+([\w\".]+)", re.IGNORECASE)


def _read(path: Path) -> str:
    for enc in ("utf-8", "utf-8-sig", "cp949", "latin-1"):
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def _object_label(stmt: str) -> str | None:
    m = _OBJ.search(stmt)
    if m:
        return f"{m.group(2).upper()} {m.group(3)}"
    m2 = _INSERT.search(stmt)
    if m2:
        return f"INSERT INTO {m2.group(1)}"
    return None


def parse_sql(path: Path) -> str:
    raw = _read(path)
    # Split on statement terminators. Naive but fine for DDL/config scripts;
    # oversized statements are token-split downstream by the chunker.
    statements = [s.strip() for s in raw.split(";")]
    parts: list[str] = [f"-- SQL source: {path.name}"]
    for stmt in statements:
        if not stmt:
            continue
        label = _object_label(stmt)
        body = stmt if stmt.endswith(";") else stmt + ";"
        parts.append(f"-- {label}\n{body}" if label else body)
    out = "\n\n".join(parts).strip()
    if not out:
        raise ValueError("SQL file is empty")
    return out
