"""Retrieval-augmented answer generation."""
from __future__ import annotations

from collections.abc import Iterator

from app.llm import ollama_client, vector_search
from app.schemas.models import SourceCard

SYSTEM = (
    "너는 사용자의 개인 지식베이스(Second Brain) 어시스턴트다. "
    "제공된 참고 문서에 근거해서만 답하고, 모르면 모른다고 말한다. "
    "답변은 한국어로 명확하고 간결하게 작성한다."
)


def build_prompt(question: str, sources: list[SourceCard]) -> str:
    if sources:
        ctx = "\n\n".join(
            f"[{i + 1}] (유형: {s.source_type} / 출처: {s.title or '지식'} / "
            f"{s.category or '-'})\n{s.snippet}"
            for i, s in enumerate(sources)
        )
    else:
        ctx = "(관련 문서를 찾지 못함)"
    return (
        f"참고 문서:\n{ctx}\n\n"
        f"질문: {question}\n\n"
        "위 참고 문서를 근거로 답하라. 근거가 된 문서를 [번호]로 인용하라."
    )


def retrieve(
    question: str,
    *,
    top_k: int = 6,
    category: str | None = None,
    project_id: int | None = None,
) -> list[SourceCard]:
    return vector_search.search(question, top_k=top_k, category=category, project_id=project_id)


def stream_answer(
    question: str, sources: list[SourceCard]
) -> Iterator[str]:
    prompt = build_prompt(question, sources)
    yield from ollama_client.stream_generate(prompt, system=SYSTEM)
