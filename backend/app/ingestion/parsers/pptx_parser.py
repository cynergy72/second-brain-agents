from __future__ import annotations

from pathlib import Path


def parse_pptx(path: Path) -> str:
    from pptx import Presentation

    prs = Presentation(str(path))
    parts: list[str] = []
    for i, slide in enumerate(prs.slides, start=1):
        slide_parts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    text = "".join(run.text for run in para.runs).strip()
                    if text:
                        slide_parts.append(text)
        if slide_parts:
            parts.append(f"# Slide {i}\n" + "\n".join(slide_parts))
    out = "\n\n".join(parts).strip()
    if not out:
        raise ValueError("PPTX text extraction failed (no text on slides)")
    return out
