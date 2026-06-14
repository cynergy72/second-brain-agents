"""Aggregations for the Knowledge Map dashboard (coverage, freshness, attention)."""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone

from app.db import teradata
from app.ingestion import taxonomy


def _days_since(ts) -> int | None:
    if ts is None:
        return None
    if isinstance(ts, str):
        try:
            ts = datetime.fromisoformat(ts)
        except ValueError:
            return None
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    base = ts.replace(tzinfo=None) if ts.tzinfo else ts
    return max(0, (now - base).days)


def knowledge_map() -> dict:
    # per-category aggregates
    cat_rows = teradata.fetch_all(
        "SELECT Category, COUNT(*), MAX(CreatedAt), AVG(CAST(Importance AS FLOAT)) "
        "FROM SB_Document GROUP BY Category"
    )
    cat_stats = {
        r[0]: {"count": int(r[1]), "last": r[2], "avg_imp": float(r[3]) if r[3] is not None else None}
        for r in cat_rows
    }

    sub_rows = teradata.fetch_all(
        "SELECT Category, SubCategory, COUNT(*) FROM SB_Document GROUP BY Category, SubCategory"
    )
    sub_counts: dict[tuple[str, str], int] = {}
    for r in sub_rows:
        sub_counts[(r[0] or "", r[1] or "")] = int(r[2])

    # keyword tally per category
    kw_rows = teradata.fetch_all("SELECT Category, Keywords FROM SB_Document")
    kw_by_cat: dict[str, Counter] = {}
    for cat, kw in kw_rows:
        if not kw:
            continue
        try:
            words = json.loads(kw)
        except (json.JSONDecodeError, TypeError):
            continue
        kw_by_cat.setdefault(cat or "", Counter()).update(w for w in words if w)

    # build category entries from the canonical taxonomy (so empty subcats = gaps)
    categories: list[dict] = []
    ordered = list(taxonomy.TAXONOMY.keys()) + [taxonomy.UNSORTED]
    for cat in ordered:
        subs = taxonomy.TAXONOMY.get(cat, [])
        sub_entries = [
            {"name": s, "count": sub_counts.get((cat, s), 0), "empty": sub_counts.get((cat, s), 0) == 0}
            for s in subs
        ]
        # subcategories that exist in data but not in taxonomy (e.g. unsorted/legacy)
        extra = sorted(
            {sc for (c, sc) in sub_counts if c == cat and sc and sc not in subs}
        )
        for sc in extra:
            sub_entries.append({"name": sc, "count": sub_counts.get((cat, sc), 0), "empty": False})

        st = cat_stats.get(cat, {})
        filled = sum(1 for s in sub_entries if s["count"] > 0)
        categories.append(
            {
                "name": cat,
                "doc_count": st.get("count", 0),
                "last_updated": st.get("last"),
                "days_since": _days_since(st.get("last")),
                "avg_importance": round(st.get("avg_imp"), 1) if st.get("avg_imp") else None,
                "subcategories": sub_entries,
                "coverage": {"filled": filled, "total": max(len(subs), len(sub_entries))},
                "top_keywords": [[w, c] for w, c in kw_by_cat.get(cat, Counter()).most_common(6)],
            }
        )

    # legacy categories present in data but not in taxonomy
    known = set(ordered)
    for cat, st in cat_stats.items():
        if cat and cat not in known:
            categories.append(
                {
                    "name": cat,
                    "doc_count": st["count"],
                    "last_updated": st["last"],
                    "days_since": _days_since(st["last"]),
                    "avg_importance": round(st["avg_imp"], 1) if st["avg_imp"] else None,
                    "subcategories": [],
                    "coverage": {"filled": 0, "total": 0},
                    "top_keywords": [[w, c] for w, c in kw_by_cat.get(cat, Counter()).most_common(6)],
                    "legacy": True,
                }
            )

    recent = [
        {"document_id": int(r[0]), "title": r[1], "category": r[2], "created_at": r[3]}
        for r in teradata.fetch_all(
            "SELECT DocumentId, DocTitle, Category, CreatedAt FROM SB_Document "
            "QUALIFY ROW_NUMBER() OVER (ORDER BY CreatedAt DESC) <= 8"
        )
    ]

    def scalar(sql: str) -> int:
        row = teradata.fetch_one(sql)
        return int(row[0]) if row and row[0] is not None else 0

    totals = {
        "documents": scalar("SELECT COUNT(*) FROM SB_Document"),
        "chunks": scalar("SELECT COUNT(*) FROM SB_DocumentChunk"),
        "categories": sum(1 for c in categories if c["doc_count"] > 0),
    }
    attention = {
        "unsorted": scalar("SELECT COUNT(*) FROM SB_Document WHERE Category = '99_Unsorted'"),
        "failed": scalar("SELECT COUNT(*) FROM SB_IngestionFile WHERE IngestionStatus = 'FAILED'"),
    }

    return {"totals": totals, "attention": attention, "categories": categories, "recent": recent}
