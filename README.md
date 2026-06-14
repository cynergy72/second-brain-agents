# Second Brain — 자동 수집형 개인 지식 플랫폼

폴더에 파일을 넣기만 하면 자동으로 감지 → 텍스트 추출 → LLM 분류 → 청킹 → 임베딩 →
Teradata 저장 → 웹 채팅에서 검색되는 자동 수집형 지식 베이스.

```
inbox/ 에 파일 저장 → Watcher 감지 → processing/ 이동 → hash→parse→classify→chunk→embed→save→store
                                              → 성공: library/<카테고리>/<서브카테고리>/   실패: failed/
```

처리에 성공하면 원본 파일이 업무 분류 체계에 맞춰 **`library/`** 아래로 자동 정리됩니다
(예: `library/03_System_Config/Hardware_Sizing/tcore_cds_config.md`). 분류 체계는
`backend/app/ingestion/taxonomy.py`에서 정의·수정하며, 폴더는 시작 시 자동 생성됩니다.
LLM이 각 문서를 이 체계의 (카테고리 → 서브카테고리)로 매핑하고, 해당 없으면 `99_Unsorted/`로 보냅니다.

## 스택
- **Backend**: FastAPI + watchdog(디렉토리 감시) + 백그라운드 워커, SSE 실시간 피드
- **AI**: Ollama (분류·RAG 답변) + bge-m3 임베딩(1024-dim)
- **저장소**: Teradata 20 (`SB_Document`, `SB_DocumentChunk`, `SB_IngestionFile`, `SB_IngestionLog`, `SB_DocumentCategory`)
- **Frontend**: Next.js 14 + Tailwind + Framer Motion + lucide-react (다크 우선 UI)

벡터 검색은 임베딩을 CLOB(JSON)으로 저장하고 인앱 코사인 유사도로 랭킹합니다
(`app/llm/vector_search.py`의 인터페이스 뒤에 있어 추후 네이티브 `TD_VECTORDISTANCE`로 교체 가능).

## 실행

### 1. Backend
```bash
cd backend
uv venv --python 3.12 && uv pip install -e .
# .env 에 Teradata/Ollama 접속정보가 설정되어 있어야 함 (.env.example 참고)
.venv/bin/python -m app.db.init_db          # 테이블 생성 + 카테고리 시드 (최초 1회)
.venv/bin/uvicorn app.main:app --port 8077  # API + 워커 + 워처 기동
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev    # http://localhost:3000
```

### 3. 사용
`second-brain/inbox/` 폴더에 `.md`/`.txt`/`.pdf`/`.docx`/`.pptx`/`.xlsx`/`.html`/`.url`/`.sql`/`.json`/`.yaml`/`.ini`/`.conf`/`.cfg`/`.toml`/`.xml` 파일을 넣으면
자동으로 처리되어 **Inbox Monitor**에 실시간 표시되고, **Chat**에서 질문할 수 있습니다.

## 주요 엔드포인트
| Method | Path | 설명 |
|---|---|---|
| GET | `/api/stats` | 대시보드 지표 |
| GET | `/api/ingestion/files` | 수집 파일 목록 |
| GET | `/api/ingestion/files/{id}` | 파일 상세 + 단계 로그 |
| POST | `/api/ingestion/files/{id}/retry` | 실패 파일 재처리 |
| GET | `/api/ingestion/stream` | SSE 실시간 상태 |
| GET | `/api/documents`, `/api/documents/{id}` | 문서 목록/상세 |
| GET | `/api/categories` | 카테고리 + 문서 수 |
| POST | `/api/chat` | SSE RAG 답변 스트리밍 |

## 스킬 기반 자료 생성 (Templates)

특정 주제에 대해 **엑셀 양식을 지식베이스 참조로 자동 채워 생성**합니다. 웹 UI의
**Templates** 메뉴에서 스킬 선택 → 파라미터 입력 → 생성(KB 자동 채움) → 셀 수동 보완 → 엑셀 다운로드.

스킬은 `backend/skills/<id>/` 폴더로 정의하며, 폴더만 추가하면 새 스킬이 자동 등록됩니다(코드 재배포 불필요):
- `skill.json` — 메타데이터 + 입력 파라미터 + 출력 skeleton(표 구조)
- `instructions.md` — LLM 채움 지시문

첫 스킬 `system_config`는 두 가지 표를 생성합니다:
- **하드웨어 BOM 표** (구분/P/N/Description/수량, 노드별 셀 병합·하이라이트)
- **DBMS 사이징 비교 매트릭스** (지표 × 구성안)

엔드포인트: `GET /api/skills`, `POST /api/skills/{id}/generate`(미리보기 JSON), `POST /api/skills/{id}/render`(xlsx 다운로드).

설계 문서: [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md)
