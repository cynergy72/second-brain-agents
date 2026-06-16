"""Pydantic models for skill definitions and their structured Excel outputs."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


# ---- Output shapes (LLM fills these; renderer turns them into xlsx) ----------
class BomRow(BaseModel):
    pn: str = ""
    desc: str = ""
    highlight: bool = False
    bold: bool = False


class BomGroup(BaseModel):
    label: str = ""
    qty: str = ""
    bold: bool = False
    rows: list[BomRow] = Field(default_factory=list)


class BomTable(BaseModel):
    type: Literal["bom_table"] = "bom_table"
    title: str = ""
    columns: list[str] = Field(default_factory=lambda: ["구분", "P/N", "Description", "수량"])
    groups: list[BomGroup] = Field(default_factory=list)


class MatrixConfig(BaseModel):
    title: str = ""
    tier: str = ""
    values: dict[str, str] = Field(default_factory=dict)
    highlight: list[str] = Field(default_factory=list)


class Matrix(BaseModel):
    type: Literal["matrix"] = "matrix"
    title: str = ""
    axis_label: str = "DBMS Version"
    metrics: list[str] = Field(default_factory=list)
    configs: list[MatrixConfig] = Field(default_factory=list)


class GridCell(BaseModel):
    """One cell in a generic declarative grid. Fully data-driven (no code per shape)."""

    v: str = ""
    colspan: int = 1
    rowspan: int = 1
    align: str = "left"  # left | center | right
    bold: bool = False
    fill: str | None = None  # named preset: blue/teal/brown/orange/olive/gray/lightblue/green
    font_color: str | None = None  # named color or hex, e.g. red / FF0000
    wrap: bool = True


class GridRow(BaseModel):
    cells: list[GridCell] = Field(default_factory=list)


class Grid(BaseModel):
    """Generic table: any layout expressible via cells + colspan/rowspan + fills."""

    type: Literal["grid"] = "grid"
    title: str = ""
    column_widths: list[float] = Field(default_factory=list)
    rows: list[GridRow] = Field(default_factory=list)


SkillOutput = BomTable | Matrix | Grid


# ---- Skill definition --------------------------------------------------------
class SkillParam(BaseModel):
    key: str
    label: str
    placeholder: str = ""
    required: bool = False
    multiline: bool = False
    options: list[str] = Field(default_factory=list)


class SkillDef(BaseModel):
    id: str
    name: str
    description: str = ""
    category: str | None = None
    icon: str = "table"
    params: list[SkillParam] = Field(default_factory=list)
    # Skeleton outputs (standard structure with blank/default values).
    outputs: list[dict] = Field(default_factory=list)

    # Loaded from instructions.md
    instructions: str = ""


class GenerateResult(BaseModel):
    skill_id: str
    title: str
    outputs: list[dict]


def parse_outputs(raw: list[dict]) -> list[SkillOutput]:
    parsed: list[SkillOutput] = []
    for o in raw:
        t = o.get("type")
        if t == "matrix":
            parsed.append(Matrix(**o))
        elif t == "grid":
            parsed.append(Grid(**o))
        else:
            parsed.append(BomTable(**o))
    return parsed
