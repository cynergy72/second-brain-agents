from __future__ import annotations

from pathlib import Path


def parse_docx(path: Path) -> str:
    import docx

    doc = docx.Document(str(path))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    out = "\n".join(parts).strip()
    if not out:
        raise ValueError("DOCX text extraction failed (empty document)")
    return out
