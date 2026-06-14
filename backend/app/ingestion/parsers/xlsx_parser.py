from __future__ import annotations

from pathlib import Path

# Cap rows/sheets so a huge workbook can't blow up the LLM context or memory.
MAX_ROWS_PER_SHEET = 500
MAX_COLS = 50


def parse_xlsx(path: Path) -> str:
    from openpyxl import load_workbook

    wb = load_workbook(filename=str(path), read_only=True, data_only=True)
    parts: list[str] = []
    try:
        for ws in wb.worksheets:
            rows_text = _sheet_to_text(ws)
            if rows_text:
                parts.append(f"# Sheet: {ws.title}\n{rows_text}")
    finally:
        wb.close()

    out = "\n\n".join(parts).strip()
    if not out:
        raise ValueError("XLSX text extraction failed (no data found)")
    return out


def _sheet_to_text(ws) -> str:
    lines: list[str] = []
    for r, row in enumerate(ws.iter_rows(values_only=True)):
        if r >= MAX_ROWS_PER_SHEET:
            lines.append(f"... ({ws.title} truncated at {MAX_ROWS_PER_SHEET} rows)")
            break
        cells = [_fmt(c) for c in row[:MAX_COLS]]
        if any(cells):
            lines.append(" | ".join(cells).rstrip(" |"))
    return "\n".join(lines)


def _fmt(value) -> str:
    if value is None:
        return ""
    return str(value).strip()
