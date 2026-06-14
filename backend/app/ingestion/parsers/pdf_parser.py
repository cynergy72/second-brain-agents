from __future__ import annotations

from pathlib import Path


def parse_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    parts = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            parts.append(text)
    out = "\n\n".join(parts).strip()
    if not out:
        raise ValueError("PDF text extraction failed (no extractable text; may be scanned)")
    return out
