"""Teradata connection helpers.

teradatasql connections are not thread-safe to share, so we open a short-lived
connection per unit of work. A small context manager keeps call sites clean.
"""
from __future__ import annotations

import contextlib
from collections.abc import Iterator
from typing import Any

import teradatasql

from app.config import get_settings


def _connect() -> teradatasql.TeradataConnection:
    s = get_settings()
    return teradatasql.connect(
        host=s.td_host,
        user=s.td_user,
        password=s.td_password,
        # database sets the default schema for unqualified object names
        database=s.td_database,
    )


@contextlib.contextmanager
def get_connection() -> Iterator[teradatasql.TeradataConnection]:
    conn = _connect()
    try:
        yield conn
    finally:
        conn.close()


@contextlib.contextmanager
def get_cursor(commit: bool = True) -> Iterator[Any]:
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            yield cur
            if commit:
                conn.commit()
        except Exception:
            with contextlib.suppress(Exception):
                conn.rollback()
            raise
        finally:
            cur.close()


def execute(sql: str, params: Any | None = None, *, commit: bool = True) -> None:
    with get_cursor(commit=commit) as cur:
        cur.execute(sql, params)


def fetch_all(sql: str, params: Any | None = None) -> list[tuple]:
    with get_cursor(commit=False) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def fetch_one(sql: str, params: Any | None = None) -> tuple | None:
    with get_cursor(commit=False) as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def ping() -> str:
    """Return server timestamp to verify connectivity."""
    row = fetch_one("SELECT CURRENT_TIMESTAMP")
    return str(row[0]) if row else ""
