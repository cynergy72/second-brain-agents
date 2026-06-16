"""Create Second Brain tables and seed categories. Safe to run repeatedly."""
from __future__ import annotations

from pathlib import Path

from app.db import teradata

DDL_DIR = Path(__file__).resolve().parent / "ddl"

# Teradata error codes that mean "already exists" / harmless re-run.
_IGNORABLE = ("3803",)  # 3803: Table already exists


def _split_statements(sql: str) -> list[str]:
    out, buf = [], []
    for line in sql.splitlines():
        if line.strip().startswith("--"):
            continue
        buf.append(line)
        if line.rstrip().endswith(";"):
            stmt = "\n".join(buf).strip().rstrip(";").strip()
            if stmt:
                out.append(stmt)
            buf = []
    tail = "\n".join(buf).strip().rstrip(";").strip()
    if tail:
        out.append(tail)
    return out


def _run_file(name: str) -> None:
    sql = (DDL_DIR / name).read_text(encoding="utf-8")
    for stmt in _split_statements(sql):
        try:
            teradata.execute(stmt)
            label = stmt.split("(", 1)[0].strip().replace("\n", " ")[:60]
            print(f"  ok: {label}")
        except Exception as e:
            msg = str(e)
            if any(code in msg for code in _IGNORABLE):
                label = stmt.split("(", 1)[0].strip().replace("\n", " ")[:60]
                print(f"  skip (exists): {label}")
            else:
                raise


def _seed_categories() -> None:
    """Seed top-level library taxonomy folders as categories."""
    from app.ingestion import taxonomy

    for name, subs in taxonomy.TAXONOMY.items():
        descr = ", ".join(subs)[:1000]
        teradata.execute(
            "INSERT INTO SB_DocumentCategory (CategoryName, Description, IsActive) "
            "SELECT ?, ?, 1 FROM (SELECT 1 AS d) t "
            "WHERE NOT EXISTS (SELECT 1 FROM SB_DocumentCategory c WHERE c.CategoryName = ?)",
            [name, descr, name],
        )


def _alter(sql: str, label: str) -> None:
    try:
        teradata.execute(sql)
        print(f"  migrate: {label}")
    except Exception as e:
        msg = str(e)
        if "already" in msg.lower() or "3803" in msg or "5305" in msg or "3558" in msg:
            print(f"  migrate: {label} already present")
        else:
            raise


def _migrate() -> None:
    """Idempotent column additions for existing installs."""
    _alter(
        "ALTER TABLE SB_Document ADD StoredPath VARCHAR(1000) CHARACTER SET UNICODE",
        "SB_Document.StoredPath",
    )
    _alter("ALTER TABLE SB_Document ADD ProjectId BIGINT", "SB_Document.ProjectId")
    _alter(
        "CREATE MULTISET TABLE SB_LinkSuggestion ("
        "SuggestionId BIGINT GENERATED ALWAYS AS IDENTITY, "
        "FromType VARCHAR(30) CHARACTER SET UNICODE NOT NULL, "
        "FromId BIGINT NOT NULL, "
        "ToType VARCHAR(30) CHARACTER SET UNICODE NOT NULL, "
        "ToId BIGINT NOT NULL, "
        "SuggestedRelation VARCHAR(100) CHARACTER SET UNICODE, "
        "Reason VARCHAR(2000) CHARACTER SET UNICODE, "
        "Evidence VARCHAR(2000) CHARACTER SET UNICODE, "
        "Confidence FLOAT, "
        "SuggestionStatus VARCHAR(30) CHARACTER SET UNICODE, "
        "CreatedAt TIMESTAMP(6), "
        "UpdatedAt TIMESTAMP(6)"
        ") PRIMARY INDEX (FromType, FromId)",
        "SB_LinkSuggestion",
    )


def main() -> None:
    print(f"Teradata: {teradata.ping()}")
    print("Applying schema.sql ...")
    _run_file("schema.sql")
    print("Running migrations ...")
    _migrate()
    print("Seeding categories ...")
    _seed_categories()
    rows = teradata.fetch_all("SELECT CategoryName FROM SB_DocumentCategory ORDER BY CategoryId")
    print("Categories:", [r[0] for r in rows])
    print("Done.")


if __name__ == "__main__":
    main()
