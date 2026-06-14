"""Token-aware chunking with overlap, preserving paragraph boundaries."""
from __future__ import annotations

import tiktoken

from app.config import get_settings

_enc = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    return len(_enc.encode(text))


def split_into_chunks(text: str) -> list[str]:
    s = get_settings()
    max_tokens = s.chunk_tokens
    overlap = s.chunk_overlap

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current: list[str] = []
    current_tokens = 0

    for para in paragraphs:
        ptokens = count_tokens(para)
        if ptokens > max_tokens:
            # Flush current, then hard-split the oversized paragraph by tokens.
            if current:
                chunks.append("\n\n".join(current))
                current, current_tokens = [], 0
            chunks.extend(_split_by_tokens(para, max_tokens, overlap))
            continue
        if current_tokens + ptokens > max_tokens and current:
            chunks.append("\n\n".join(current))
            current, current_tokens = _carry_overlap(current, overlap)
        current.append(para)
        current_tokens += ptokens

    if current:
        chunks.append("\n\n".join(current))
    return [c for c in chunks if c.strip()]


def _carry_overlap(paras: list[str], overlap: int) -> tuple[list[str], int]:
    """Keep trailing paragraphs up to `overlap` tokens for context continuity."""
    carried: list[str] = []
    total = 0
    for para in reversed(paras):
        t = count_tokens(para)
        if total + t > overlap:
            break
        carried.insert(0, para)
        total += t
    return carried, total


def _split_by_tokens(text: str, max_tokens: int, overlap: int) -> list[str]:
    tokens = _enc.encode(text)
    out: list[str] = []
    step = max(1, max_tokens - overlap)
    for start in range(0, len(tokens), step):
        window = tokens[start : start + max_tokens]
        out.append(_enc.decode(window))
        if start + max_tokens >= len(tokens):
            break
    return out
