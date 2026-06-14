"""Text extraction dispatch by file extension."""
from __future__ import annotations

from pathlib import Path

# Config / structured-text types read as plain text (project knowledge).
TEXT_LIKE = {
    ".json", ".yaml", ".yml", ".ini", ".conf", ".cfg", ".toml", ".properties", ".xml", ".env"
}

SUPPORTED = {
    ".txt", ".md", ".markdown", ".pdf", ".docx", ".pptx", ".xlsx",
    ".html", ".htm", ".url", ".sql",
} | TEXT_LIKE


class UnsupportedFileType(Exception):
    pass


def extract_text(file_path: str | Path) -> str:
    path = Path(file_path)
    ext = path.suffix.lower()
    if ext in (".txt", ".md", ".markdown") or ext in TEXT_LIKE:
        return _read_text(path)
    if ext == ".sql":
        from .sql_parser import parse_sql

        return parse_sql(path)
    if ext == ".pdf":
        from .pdf_parser import parse_pdf

        return parse_pdf(path)
    if ext == ".docx":
        from .docx_parser import parse_docx

        return parse_docx(path)
    if ext == ".pptx":
        from .pptx_parser import parse_pptx

        return parse_pptx(path)
    if ext == ".xlsx":
        from .xlsx_parser import parse_xlsx

        return parse_xlsx(path)
    if ext in (".html", ".htm"):
        from .html_parser import parse_html

        return parse_html(path)
    if ext == ".url":
        from .html_parser import parse_url_file

        return parse_url_file(path)
    raise UnsupportedFileType(ext)


def _read_text(path: Path) -> str:
    for enc in ("utf-8", "utf-8-sig", "cp949", "latin-1"):
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")
