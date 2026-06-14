"""Work-specific library taxonomy.

Ingested originals are filed into  library/<Category>/<SubCategory>/  using this
tree. The LLM classifier maps each document to one (category, sub_category) pair
from here; unmatched documents land in 99_Unsorted. Edit this dict to grow the
taxonomy — folders are created on startup and the classifier prompt is generated
from it automatically.
"""
from __future__ import annotations

from pathlib import Path

TAXONOMY: dict[str, list[str]] = {
    "01_General": ["Personal_Notes", "Misc"],
    "02_Teradata_Architecture": [
        "Vantage",
        "VantageCloud",
        "IFX",
        "Lakehouse",
        "QueryGrid",
        "Vector_Store",
        "MCP_Server",
    ],
    "03_System_Config": [
        "Hardware_Sizing",
        "TCore_CDS_Config",
        "Network_Storage",
        "HA_DR_Backup",
        "Installation_Guide",
        "Troubleshooting",
    ],
    "04_AI_Agent": [
        "Agent_Architecture",
        "MCP_Hub",
        "Context_Fabric",
        "Semantic_Layer",
        "Vector_Search",
        "Ingestion_Agent",
        "BI_Agent",
        "Code",
    ],
    "05_Sales_Presentation": [
        "Customer_Proposal",
        "Executive_Summary",
        "Architecture_Diagram",
        "Use_Case",
        "Demo_Scenario",
    ],
    "06_Knowledge_Base": [
        "Concepts",
        "Best_Practices",
        "SQL",
        "Email_Templates",
        "Meeting_Notes",
    ],
}

UNSORTED = "99_Unsorted"


def categories() -> list[str]:
    return list(TAXONOMY.keys()) + [UNSORTED]


def _norm(s: str) -> str:
    return (s or "").strip().lower().replace(" ", "_")


def resolve(category: str | None, sub_category: str | None) -> tuple[str, str | None]:
    """Map (possibly fuzzy) LLM output to a valid (folder, subfolder|None)."""
    cnorm = _norm(category or "")
    folder = None
    for name in TAXONOMY:
        if _norm(name) == cnorm or _norm(name.split("_", 1)[-1]) == cnorm:
            folder = name
            break
    if folder is None:
        return UNSORTED, None

    snorm = _norm(sub_category or "")
    for sub in TAXONOMY[folder]:
        if _norm(sub) == snorm:
            return folder, sub
    return folder, None


def relpath(category: str | None, sub_category: str | None) -> Path:
    folder, sub = resolve(category, sub_category)
    return Path(folder) / sub if sub else Path(folder)


def ensure_tree(library_root: Path) -> None:
    for folder, subs in TAXONOMY.items():
        for sub in subs:
            (library_root / folder / sub).mkdir(parents=True, exist_ok=True)
    (library_root / UNSORTED).mkdir(parents=True, exist_ok=True)


def prompt_block() -> str:
    """Render the taxonomy as a constraint list for the classifier prompt."""
    lines = []
    for folder, subs in TAXONOMY.items():
        lines.append(f"- {folder}: {', '.join(subs)}")
    lines.append(f"- {UNSORTED}: (해당 없음일 때만)")
    return "\n".join(lines)
