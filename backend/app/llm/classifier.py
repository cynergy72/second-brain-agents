"""LLM document classification → DocumentMetadata."""
from __future__ import annotations

import json

from app.ingestion import taxonomy
from app.llm import ollama_client
from app.schemas.models import DocumentMetadata

SYSTEM = "너는 Teradata/AI 컨설턴트의 개인 지식베이스 문서 분류 에이전트다. 항상 유효한 JSON만 반환한다."

PROMPT_TEMPLATE = """다음 문서를 분석해서 아래 스키마에 맞는 JSON만 반환하라. 설명이나 코드블록 없이 JSON 객체만 출력한다.

category 와 sub_category 는 반드시 아래 분류 체계 중에서 고른다.
category 는 분류 체계의 대분류 이름(예: 04_AI_Agent)을 그대로 쓰고,
sub_category 는 그 대분류에 속한 세부 항목 이름 중 하나를 그대로 쓴다.
어디에도 맞지 않으면 category 를 "99_Unsorted" 로 한다.

분류 체계:
{taxonomy}

스키마:
{{
  "title": "문서를 대표하는 한 줄 제목",
  "category": "위 분류 체계의 대분류 이름",
  "sub_category": "해당 대분류의 세부 항목 이름",
  "summary": "2~3문장 요약",
  "keywords": ["핵심", "키워드", "목록"],
  "entities": ["고유명사", "제품", "기술명"],
  "document_type": "technical_note | architecture_note | meeting_note | sales | sql | code | research | personal | other",
  "importance": 1,
  "language": "ko | en | ..."
}}

importance는 1(낮음)~5(높음) 정수.

문서:
{document_text}
"""

MAX_DOC_CHARS = 12000


def classify_with_llm(document_text: str) -> DocumentMetadata:
    text = document_text.strip()
    if len(text) > MAX_DOC_CHARS:
        text = text[:MAX_DOC_CHARS]
    prompt = PROMPT_TEMPLATE.format(taxonomy=taxonomy.prompt_block(), document_text=text)

    raw = ollama_client.generate(prompt, system=SYSTEM, json_mode=True)
    data = _parse_json(raw)
    if data is None:
        # one retry without json_mode, tolerant extraction
        raw = ollama_client.generate(prompt, system=SYSTEM)
        data = _parse_json(raw)
    if data is None:
        return _fallback(text)
    return _coerce(data, text)


def _parse_json(raw: str) -> dict | None:
    raw = raw.strip()
    try:
        v = json.loads(raw)
        return v if isinstance(v, dict) else None
    except json.JSONDecodeError:
        pass
    start, end = raw.find("{"), raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            v = json.loads(raw[start : end + 1])
            return v if isinstance(v, dict) else None
        except json.JSONDecodeError:
            return None
    return None


def _coerce(data: dict, text: str) -> DocumentMetadata:
    def as_list(v) -> list[str]:
        if isinstance(v, list):
            return [str(x) for x in v][:20]
        if isinstance(v, str) and v:
            return [s.strip() for s in v.split(",") if s.strip()]
        return []

    try:
        importance = int(data.get("importance", 3))
    except (TypeError, ValueError):
        importance = 3
    importance = min(5, max(1, importance))

    folder, sub = taxonomy.resolve(data.get("category"), data.get("sub_category"))

    return DocumentMetadata(
        title=str(data.get("title") or text[:60]).strip(),
        category=folder,
        sub_category=sub or "",
        summary=str(data.get("summary") or "").strip(),
        keywords=as_list(data.get("keywords")),
        entities=as_list(data.get("entities")),
        document_type=str(data.get("document_type") or "other").strip(),
        importance=importance,
        language=str(data.get("language") or "ko").strip(),
    )


def _fallback(text: str) -> DocumentMetadata:
    return DocumentMetadata(
        title=text[:60].strip() or "Untitled",
        category=taxonomy.UNSORTED,
        summary=text[:200].strip(),
        document_type="other",
        importance=3,
        language="ko",
    )
