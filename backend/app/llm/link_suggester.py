"""Generate reviewable knowledge-link suggestions for wiki notes."""
from __future__ import annotations

import json

from app.llm import ollama_client, vector_search
from app.repositories import note_repo

SYSTEM = "너는 개인 세컨드브레인의 지식 연결 추천 에이전트다. 항상 유효한 JSON만 반환한다."

PROMPT_TEMPLATE = """다음 위키 노트와 후보 지식 객체들을 비교해 연결 추천을 생성하라.

반드시 JSON 객체만 반환한다.

스키마:
{{
  "suggestions": [
    {{
      "to_type": "document | note",
      "to_id": 123,
      "relation": "source | related | expands | contradicts | prerequisite",
      "reason": "왜 연결해야 하는지 한 문장",
      "evidence": "노트 또는 후보에서 연결 근거가 되는 짧은 표현",
      "confidence": 0.0
    }}
  ]
}}

규칙:
- 정말 관련성이 있는 후보만 추천한다.
- 최대 5개만 추천한다.
- 이미 노트 본문에 직접 언급되었거나 같은 업무/시스템/프로젝트 맥락이면 추천한다.
- confidence는 0.0~1.0 숫자다.
- 후보 목록에 없는 to_type/to_id는 절대 만들지 않는다.

위키 노트:
제목: {title}
본문:
{body}

후보:
{candidates_json}
"""


def suggest_for_note(note_id: int) -> list[dict]:
    note = note_repo.get_note(note_id)
    if not note:
        return []
    query = "\n".join([note.title, note.summary or "", note.body])[:4000]
    candidates = _candidate_rows(query, note_id=note_id)
    if not candidates:
        return []
    suggestions = _llm_select(note.title, note.body, candidates)
    if not suggestions:
        suggestions = _fallback(candidates)
    allowed = {(c["to_type"], c["to_id"]) for c in candidates}
    out = []
    for item in suggestions:
        to_type = str(item.get("to_type") or "")
        try:
            to_id = int(item.get("to_id"))
        except (TypeError, ValueError):
            continue
        if (to_type, to_id) not in allowed:
            continue
        out.append(
            {
                "to_type": to_type,
                "to_id": to_id,
                "relation": _relation(item.get("relation")),
                "reason": str(item.get("reason") or "").strip(),
                "evidence": str(item.get("evidence") or "").strip(),
                "confidence": _confidence(item.get("confidence")),
            }
        )
        if len(out) >= 5:
            break
    return out


def _candidate_rows(query: str, *, note_id: int) -> list[dict]:
    cards = vector_search.search(query, top_k=12)
    out = []
    seen = set()
    for card in cards:
        if card.source_type == "note":
            if card.note_id is None or card.note_id == note_id:
                continue
            key = ("note", card.note_id)
            to_id = card.note_id
        elif card.source_type == "document":
            if card.document_id is None:
                continue
            key = ("document", card.document_id)
            to_id = card.document_id
        else:
            continue
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "to_type": key[0],
                "to_id": int(to_id),
                "title": card.title,
                "category": card.category,
                "snippet": card.snippet[:700],
                "score": card.score,
                "match_reason": card.match_reason,
            }
        )
    return out


def _llm_select(title: str, body: str, candidates: list[dict]) -> list[dict]:
    prompt = PROMPT_TEMPLATE.format(
        title=title,
        body=body[:8000],
        candidates_json=json.dumps(candidates, ensure_ascii=False, indent=2),
    )
    try:
        raw = ollama_client.generate(prompt, system=SYSTEM, json_mode=True)
        data = _parse_json(raw)
        if data is None:
            raw = ollama_client.generate(prompt, system=SYSTEM)
            data = _parse_json(raw)
        suggestions = data.get("suggestions") if isinstance(data, dict) else None
        return [s for s in suggestions if isinstance(s, dict)] if isinstance(suggestions, list) else []
    except Exception as e:
        print(f"[links] suggestion fallback: {e}")
        return []


def _parse_json(raw: str) -> dict | None:
    raw = raw.strip()
    try:
        value = json.loads(raw)
        return value if isinstance(value, dict) else None
    except json.JSONDecodeError:
        pass
    start, end = raw.find("{"), raw.rfind("}")
    if start >= 0 and end > start:
        try:
            value = json.loads(raw[start : end + 1])
            return value if isinstance(value, dict) else None
        except json.JSONDecodeError:
            return None
    return None


def _fallback(candidates: list[dict]) -> list[dict]:
    out = []
    for candidate in candidates[:5]:
        out.append(
            {
                "to_type": candidate["to_type"],
                "to_id": candidate["to_id"],
                "relation": "related",
                "reason": "검색 점수와 키워드가 노트 내용과 겹칩니다.",
                "evidence": candidate.get("snippet") or candidate.get("match_reason") or "",
                "confidence": min(0.75, max(0.35, float(candidate.get("score") or 0.5))),
            }
        )
    return out


def _relation(value: object) -> str:
    relation = str(value or "related").strip()
    return relation if relation in {"source", "related", "expands", "contradicts", "prerequisite"} else "related"


def _confidence(value: object) -> float:
    try:
        return min(1.0, max(0.0, float(value)))
    except (TypeError, ValueError):
        return 0.5
