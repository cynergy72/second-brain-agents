"""Extract Facts, Decisions, Tasks, and Risks from documents."""
from __future__ import annotations

import json
import re

from app.llm import ollama_client
from app.schemas.models import DocumentMetadata

SYSTEM = "너는 개인 세컨드브레인의 지식 항목 추출 에이전트다. 항상 유효한 JSON만 반환한다."

PROMPT_TEMPLATE = """다음 문서에서 세컨드브레인에 저장할 핵심 항목을 추출하라.

반드시 JSON 객체만 반환한다.

스키마:
{{
  "items": [
    {{
      "item_type": "FACT | DECISION | TASK | RISK",
      "title": "짧은 제목",
      "description": "맥락 설명",
      "status": "open | done | tracking | accepted",
      "priority": 1,
      "owner": "담당자 또는 빈 문자열",
      "due_date": "YYYY-MM-DD 또는 null",
      "evidence": "문서 내 근거 문장"
    }}
  ]
}}

규칙:
- FACT: 중요한 사실, 수치, 구성값, 전제
- DECISION: 결정된 사항, 선택한 방향
- TASK: 해야 할 일, 후속 조치, 액션 아이템
- RISK: 리스크, 이슈, 제약, 우려
- 중요 항목만 최대 12개 추출한다.
- priority는 1(낮음)~5(높음) 정수.

문서 제목: {title}
문서 요약: {summary}

문서:
{document_text}
"""

MAX_DOC_CHARS = 10000


def extract_items(document_text: str, meta: DocumentMetadata) -> list[dict]:
    text = document_text.strip()
    if not text:
        return []
    prompt = PROMPT_TEMPLATE.format(
        title=meta.title,
        summary=meta.summary,
        document_text=text[:MAX_DOC_CHARS],
    )
    try:
        raw = ollama_client.generate(prompt, system=SYSTEM, json_mode=True)
        data = _parse_json(raw)
        if data is None:
            raw = ollama_client.generate(prompt, system=SYSTEM)
            data = _parse_json(raw)
        items = data.get("items") if isinstance(data, dict) else None
        if isinstance(items, list):
            coerced = [_coerce(item) for item in items if isinstance(item, dict)]
            return [item for item in coerced if item["title"]][:12]
    except Exception as e:
        print(f"[items] extractor fallback: {e}")
    return _fallback(text)


def _parse_json(raw: str) -> dict | None:
    raw = raw.strip()
    try:
        v = json.loads(raw)
        return v if isinstance(v, dict) else None
    except json.JSONDecodeError:
        pass
    start, end = raw.find("{"), raw.rfind("}")
    if start >= 0 and end > start:
        try:
            v = json.loads(raw[start : end + 1])
            return v if isinstance(v, dict) else None
        except json.JSONDecodeError:
            return None
    return None


def _coerce(item: dict) -> dict:
    kind = str(item.get("item_type") or "FACT").upper()
    if kind not in {"FACT", "DECISION", "TASK", "RISK"}:
        kind = "FACT"
    try:
        priority = min(5, max(1, int(item.get("priority", 3))))
    except (TypeError, ValueError):
        priority = 3
    return {
        "item_type": kind,
        "title": str(item.get("title") or "").strip()[:500],
        "description": str(item.get("description") or "").strip(),
        "status": str(item.get("status") or _default_status(kind)).strip(),
        "priority": priority,
        "owner": str(item.get("owner") or "").strip(),
        "due_date": item.get("due_date") or None,
        "evidence": str(item.get("evidence") or "").strip(),
    }


def _fallback(text: str) -> list[dict]:
    patterns = [
        ("TASK", r"(TODO|Action Item|해야 한다|필요하다|진행해야|확인 필요)[^\n。.!?]*"),
        ("RISK", r"(Risk|Issue|리스크|위험|우려|제약|문제)[^\n。.!?]*"),
        ("DECISION", r"(Decision|결정|선정|채택|합의)[^\n。.!?]*"),
    ]
    items: list[dict] = []
    for kind, pattern in patterns:
        for m in re.finditer(pattern, text, flags=re.IGNORECASE):
            sentence = m.group(0).strip()
            if sentence:
                items.append(
                    {
                        "item_type": kind,
                        "title": sentence[:120],
                        "description": sentence,
                        "status": _default_status(kind),
                        "priority": 3,
                        "owner": "",
                        "due_date": None,
                        "evidence": sentence,
                    }
                )
            if len(items) >= 8:
                return items
    return items


def _default_status(kind: str) -> str:
    return {"TASK": "open", "RISK": "tracking", "DECISION": "accepted"}.get(kind, "open")
