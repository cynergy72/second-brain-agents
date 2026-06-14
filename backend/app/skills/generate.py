"""Fill a skill's skeleton outputs using KB context + params via the LLM."""
from __future__ import annotations

import json

from app.llm import ollama_client, vector_search
from app.skills.models import GenerateResult, SkillDef

SYSTEM = "너는 시스템 구성 자료를 만드는 어시스턴트다. 항상 유효한 JSON만 반환한다."


def _kb_context(skill: SkillDef, params: dict) -> str:
    query = " ".join(str(params.get(k, "")) for k in ("system_name", "tcore", "tier")).strip()
    query = query or skill.name
    sources = vector_search.search(query, top_k=6, category=skill.category)
    if not sources:
        return "(관련 참고 문서 없음)"
    return "\n\n".join(f"[{i + 1}] {s.snippet}" for i, s in enumerate(sources))


def _build_prompt(skill: SkillDef, params: dict, context: str) -> str:
    skeleton = json.dumps({"outputs": skill.outputs}, ensure_ascii=False, indent=2)
    param_lines = "\n".join(f"- {k}: {v}" for k, v in params.items() if v)
    return (
        f"{skill.instructions}\n\n"
        f"## 파라미터\n{param_lines or '(없음)'}\n\n"
        f"## 참고 문서\n{context}\n\n"
        f"## Skeleton (이 구조의 값을 채워서 동일 구조로 반환)\n{skeleton}\n"
    )


def _parse(raw: str) -> list[dict] | None:
    raw = raw.strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        obj = json.loads(raw[start : end + 1])
    except json.JSONDecodeError:
        return None
    outs = obj.get("outputs")
    return outs if isinstance(outs, list) and outs else None


def _major_len(o: dict) -> int:
    t = o.get("type")
    if t == "grid":
        return len(o.get("rows", []))
    if t == "matrix":
        return len(o.get("metrics", []))
    return len(o.get("groups", []))  # bom_table


def _reconcile(skeleton: list[dict], llm: list[dict]) -> list[dict]:
    """Keep the LLM output per slot only if it preserves the skeleton's structure;
    otherwise fall back to the skeleton so the full template survives a weak model."""
    out: list[dict] = []
    for i, sk in enumerate(skeleton):
        lo = llm[i] if i < len(llm) else None
        if not lo or lo.get("type") != sk.get("type") or _major_len(lo) < _major_len(sk):
            out.append(sk)
        else:
            out.append(lo)
    out.extend(llm[len(skeleton):])  # allow extra outputs the LLM added
    return out


def generate(skill: SkillDef, params: dict) -> GenerateResult:
    context = _kb_context(skill, params)
    prompt = _build_prompt(skill, params, context)

    outputs: list[dict] | None = None
    try:
        raw = ollama_client.generate(prompt, system=SYSTEM, json_mode=True)
        outputs = _parse(raw)
    except Exception:
        outputs = None

    # Reconcile against the skeleton (or fall back entirely) so structure is intact.
    outputs = _reconcile(skill.outputs, outputs) if outputs else skill.outputs

    title = params.get("system_name") or skill.name
    return GenerateResult(skill_id=skill.id, title=str(title), outputs=outputs)
