"""Thin Ollama HTTP client (sync + streaming)."""
from __future__ import annotations

import json
from collections.abc import Iterator

import httpx

from app.config import get_settings


def generate(prompt: str, *, system: str | None = None, json_mode: bool = False) -> str:
    s = get_settings()
    payload: dict = {
        "model": s.ollama_llm_model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.2},
    }
    if system:
        payload["system"] = system
    if json_mode:
        payload["format"] = "json"
    with httpx.Client(timeout=180) as client:
        r = client.post(f"{s.ollama_base_url}/api/generate", json=payload)
        r.raise_for_status()
        return r.json().get("response", "")


def stream_generate(prompt: str, *, system: str | None = None) -> Iterator[str]:
    s = get_settings()
    payload: dict = {
        "model": s.ollama_llm_model,
        "prompt": prompt,
        "stream": True,
        "options": {"temperature": 0.3},
    }
    if system:
        payload["system"] = system
    with httpx.Client(timeout=300) as client:
        with client.stream("POST", f"{s.ollama_base_url}/api/generate", json=payload) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                token = obj.get("response", "")
                if token:
                    yield token
                if obj.get("done"):
                    break
