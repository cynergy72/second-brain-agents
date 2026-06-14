"""bge-m3 embeddings via Ollama."""
from __future__ import annotations

import httpx

from app.config import get_settings


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    s = get_settings()
    with httpx.Client(timeout=180) as client:
        r = client.post(
            f"{s.ollama_base_url}/api/embed",
            json={"model": s.ollama_embed_model, "input": texts},
        )
        r.raise_for_status()
        return r.json().get("embeddings", [])


def embed_text(text: str) -> list[float]:
    out = embed_texts([text])
    return out[0] if out else []
