"""Render filled skill outputs into a styled .xlsx matching the standard forms."""
from __future__ import annotations

import io
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from app.skills.models import BomTable, Grid, Matrix, parse_outputs

# ---- style tokens (approximating the reference forms) ------------------------
BLUE = "2E75B6"
ORANGE = "F8CBAD"
TEAL = "548687"
BROWN = "B45F06"
LIGHT_BLUE = "B4C6E7"
GRAY = "D9D9D9"
OLIVE = "C9C200"
WHITE = "FFFFFF"

THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)


def _fill(hex_color: str) -> PatternFill:
    return PatternFill(fill_type="solid", fgColor=hex_color)


# Named color presets usable from SKILL.md / skill.json grid cells.
# value = (fill hex, white font?)
PRESETS: dict[str, tuple[str, bool]] = {
    "blue": (BLUE, True),
    "teal": (TEAL, True),
    "brown": (BROWN, True),
    "orange": (ORANGE, False),
    "olive": (OLIVE, False),
    "gray": (GRAY, False),
    "lightblue": (LIGHT_BLUE, False),
    "green": ("C6E0B4", False),
    "yellow": ("FFFF00", False),
    "palegreen": ("E2F0D9", False),
    "gold": ("FFD966", False),
    "applianceOrange": ("F47C25", True),
    "applianceTeal": ("55B4B1", True),
    "vmHeader": ("D0CECE", False),
    "vmTotal": ("FFC000", False),
}

FONT_COLORS = {
    "red": "FF0000",
    "black": "000000",
    "white": WHITE,
}


def _sheet_title(used: set[str], title: str) -> str:
    base = re.sub(r"[:\\/?*\[\]]", " ", title or "Sheet").strip()[:28] or "Sheet"
    name, i = base, 1
    while name in used:
        name = f"{base[:25]}_{i}"
        i += 1
    used.add(name)
    return name


def render(title: str, raw_outputs: list[dict]) -> bytes:
    outputs = parse_outputs(raw_outputs)
    wb = Workbook()
    wb.remove(wb.active)
    used: set[str] = set()
    for out in outputs:
        ws = wb.create_sheet(_sheet_title(used, out.title or out.type))
        if isinstance(out, BomTable):
            _render_bom(ws, out)
        elif isinstance(out, Matrix):
            _render_matrix(ws, out)
        elif isinstance(out, Grid):
            _render_grid(ws, out)
    if not wb.sheetnames:
        wb.create_sheet("Empty")
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _render_bom(ws: Worksheet, t: BomTable) -> None:
    cols = t.columns or ["구분", "P/N", "Description", "수량"]
    widths = [16, 18, 56, 9]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # header
    for c, name in enumerate(cols, start=1):
        cell = ws.cell(row=1, column=c, value=name)
        cell.fill = _fill(BLUE)
        cell.font = Font(color=WHITE, bold=True)
        cell.alignment = CENTER
        cell.border = BORDER

    r = 2
    for g in t.groups:
        rows = g.rows or [None]
        start = r
        for row in rows:
            label_cell = ws.cell(row=r, column=1)
            pn = ws.cell(row=r, column=2, value=(row.pn if row else ""))
            desc = ws.cell(row=r, column=3, value=(row.desc if row else ""))
            qty_cell = ws.cell(row=r, column=4)
            for cell in (label_cell, pn, desc, qty_cell):
                cell.border = BORDER
            pn.alignment = CENTER
            desc.alignment = LEFT
            if row and row.highlight:
                desc.fill = _fill(ORANGE)
            if row and row.bold:
                pn.font = Font(bold=True)
                desc.font = Font(bold=True)
            r += 1
        end = r - 1
        # merge 구분 + 수량 across the group
        if end >= start:
            if end > start:
                ws.merge_cells(start_row=start, start_column=1, end_row=end, end_column=1)
                ws.merge_cells(start_row=start, start_column=4, end_row=end, end_column=4)
            lab = ws.cell(row=start, column=1, value=g.label)
            qty = ws.cell(row=start, column=4, value=g.qty)
            lab.alignment = CENTER
            qty.alignment = CENTER
            lab.font = Font(bold=g.bold)
            qty.font = Font(bold=True)
            lab.border = BORDER
            qty.border = BORDER


_ALIGN = {
    "left": Alignment(horizontal="left", vertical="center", wrap_text=True),
    "center": CENTER,
    "right": Alignment(horizontal="right", vertical="center", wrap_text=True),
}


def _render_grid(ws: Worksheet, g: Grid) -> None:
    """Render a fully declarative grid: cells with colspan/rowspan/fill/align/bold.

    A layout map tracks cells occupied by earlier rowspans so each new cell lands
    in the next free column — this lets any table shape be defined purely in data.
    """
    for i, w in enumerate(g.column_widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    occupied: set[tuple[int, int]] = set()
    for r_idx, row in enumerate(g.rows, start=1):
        col = 1
        for cell in row.cells:
            while (r_idx, col) in occupied:
                col += 1
            rs, cs = max(1, cell.rowspan), max(1, cell.colspan)
            c = ws.cell(row=r_idx, column=col, value=cell.v)
            c.alignment = _ALIGN.get(cell.align, LEFT)
            white = False
            if cell.fill and cell.fill in PRESETS:
                hexc, white = PRESETS[cell.fill]
                c.fill = _fill(hexc)
            font_color = _font_color(cell.font_color) or (WHITE if white else None)
            c.font = Font(bold=cell.bold, color=font_color)
            c.border = BORDER
            if rs > 1 or cs > 1:
                ws.merge_cells(
                    start_row=r_idx, start_column=col,
                    end_row=r_idx + rs - 1, end_column=col + cs - 1,
                )
            for dr in range(rs):
                for dc in range(cs):
                    occupied.add((r_idx + dr, col + dc))
                    # ensure merged-area cells carry borders
                    bc = ws.cell(row=r_idx + dr, column=col + dc)
                    bc.border = BORDER
            col += cs


def _font_color(value: str | None) -> str | None:
    if not value:
        return None
    key = value.strip()
    if not key:
        return None
    preset = FONT_COLORS.get(key.lower())
    if preset:
        return preset
    return key.upper().lstrip("#") if len(key.lstrip("#")) == 6 else None


def _render_matrix(ws: Worksheet, m: Matrix) -> None:
    ws.column_dimensions["A"].width = 24
    n = len(m.configs)
    for c in range(2, 2 + n):
        ws.column_dimensions[get_column_letter(c)].width = 30

    # row 1: axis label + config titles (brown header)
    a = ws.cell(row=1, column=1, value=m.axis_label)
    a.fill = _fill(LIGHT_BLUE)
    a.font = Font(bold=True)
    a.alignment = CENTER
    a.border = BORDER
    for i, cfg in enumerate(m.configs):
        cell = ws.cell(row=1, column=2 + i, value=cfg.title)
        cell.fill = _fill(BROWN)
        cell.font = Font(color=WHITE, bold=True)
        cell.alignment = CENTER
        cell.border = BORDER

    # row 2: tier subheader (gray)
    ws.cell(row=2, column=1).border = BORDER
    for i, cfg in enumerate(m.configs):
        cell = ws.cell(row=2, column=2 + i, value=cfg.tier)
        cell.fill = _fill(GRAY)
        cell.alignment = CENTER
        cell.border = BORDER

    # metric rows
    r = 3
    for metric in m.metrics:
        label = ws.cell(row=r, column=1, value=metric)
        label.fill = _fill(TEAL)
        label.font = Font(color=WHITE, bold=True)
        label.alignment = LEFT
        label.border = BORDER
        for i, cfg in enumerate(m.configs):
            cell = ws.cell(row=r, column=2 + i, value=cfg.values.get(metric, ""))
            cell.alignment = LEFT
            cell.border = BORDER
            if metric in cfg.highlight:
                cell.fill = _fill(OLIVE)
        r += 1
