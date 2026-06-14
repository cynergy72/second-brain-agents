# 스킬 작성 가이드

새 스킬은 **이 폴더에 `<skill_id>/` 디렉터리를 하나 추가**하면 끝입니다.
서버 재배포·코드 수정 없이 `GET /api/skills`와 웹 UI의 **Templates** 메뉴에 자동 등장합니다.

```text
backend/skills/<skill_id>/
├─ skill.json   # 메타데이터 + 입력 파라미터 + 출력 양식(skeleton)
└─ SKILL.md     # LLM이 런타임에 읽는 지시문 (값 채우는 규칙)
```

- `SKILL.md`는 생성 시 LLM 프롬프트에 그대로 들어갑니다(동적). 표를 어떻게 채울지 서술합니다.
- `skill.json`의 `outputs`는 표의 **기본 구조(skeleton)**입니다. LLM이 이 구조의 값을 채웁니다.
  LLM이 구조를 망가뜨리면(행이 줄면) 자동으로 skeleton으로 되돌립니다(수동 보완 가능).

## skill.json 필드

```jsonc
{
  "id": "my_skill",
  "name": "표시 이름",
  "description": "설명",
  "category": "03_System_Config",   // RAG 검색을 이 카테고리로 한정 (선택)
  "icon": "table",
  "params": [                        // 사용자 입력 폼
    { "key": "system_name", "label": "이름", "required": true },
    { "key": "notes", "label": "메모", "multiline": true }
  ],
  "outputs": [ /* 아래 3가지 출력 타입 중 하나 이상 */ ]
}
```

## 출력 타입

### 1) `grid` — 범용(권장). 코드 없이 어떤 표든 표현
셀 단위로 병합·색·정렬을 선언합니다.

```jsonc
{
  "type": "grid",
  "title": "제목",
  "column_widths": [12, 46, 14],
  "rows": [
    { "cells": [
      { "v": "단계", "fill": "blue", "bold": true, "align": "center" },
      { "v": "작업", "fill": "blue", "bold": true, "align": "center" },
      { "v": "담당", "fill": "blue", "bold": true, "align": "center" }
    ]},
    { "cells": [
      { "v": "사전 준비", "rowspan": 2, "fill": "teal", "bold": true, "align": "center" },
      { "v": "사양 확인" }, { "v": "인프라" }
    ]},
    { "cells": [ { "v": "백업 수립" }, { "v": "DBA" } ]}
  ]
}
```
셀 속성: `v`(값), `rowspan`, `colspan`, `align`(left/center/right), `bold`,
`fill`(색 프리셋: `blue teal brown orange olive gray lightblue green`).

### 2) `bom_table` — 하드웨어 BOM 표 (구분/P/N/Description/수량, 노드별 병합)
### 3) `matrix` — 지표 × 구성안 비교 매트릭스

> `bom_table`/`matrix`는 전용 서식이 보장되는 정형 타입입니다.
> 비정형·새 양식은 `grid`로 자유롭게 정의하세요.

## 예시
- `system_config/` — bom_table + matrix (정형 시스템 구성 자료)
- `migration_checklist/` — grid 단일 (체크리스트, 코드 0줄로 정의)
