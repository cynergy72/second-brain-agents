"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { BookOpenText, Brain, ChevronDown, FileSearch, FileText, Layers3, Search, Send } from "lucide-react";
import { api, API_BASE } from "@/lib/api";
import { Chip } from "@/components/ui/Chip";
import { Markdown } from "@/components/ui/Markdown";
import { FileViewer } from "@/components/ui/FileViewer";
import type { SourceCard } from "@/lib/types";

interface Turn {
  role: "user" | "assistant";
  text: string;
  sources?: SourceCard[];
  streaming?: boolean;
}

const SUGGESTIONS = [
  "최근 정리한 프로젝트별 핵심 의사결정을 요약해줘",
  "Teradata Vector Store 기반 Second Brain 설계를 찾아줘",
  "업로드 문서에서 미완료 액션 아이템을 뽑아줘",
];

const FOCUS_AREAS = [
  { icon: FileSearch, label: "근거 문서", value: "출처 기반 답변" },
  { icon: Layers3, label: "프로젝트 맥락", value: "범위 지정 검색" },
  { icon: Brain, label: "지식 연결", value: "요약과 추론" },
];

export default function ChatPage() {
  const router = useRouter();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [category, setCategory] = useState<string | undefined>();
  const [projectId, setProjectId] = useState<number | "">("");
  const [conversationId, setConversationId] = useState<number | undefined>();
  const [busy, setBusy] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  const { data: categories = [] } = useQuery({ queryKey: ["categories"], queryFn: api.categories });
  const { data: projects = [] } = useQuery({ queryKey: ["projects"], queryFn: api.projects });

  const scrollDown = () =>
    requestAnimationFrame(() => scrollRef.current?.scrollTo({ top: 9e9, behavior: "smooth" }));

  async function send(message: string) {
    if (!message.trim() || busy) return;
    setBusy(true);
    setInput("");
    setTurns((t) => [...t, { role: "user", text: message }, { role: "assistant", text: "", streaming: true }]);
    scrollDown();

    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message,
          category,
          project_id: projectId === "" ? undefined : Number(projectId),
          conversation_id: conversationId,
          top_k: 6,
        }),
      });
      const reader = res.body!.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        // SSE events are separated by a blank line; sse-starlette uses CRLF.
        const blocks = buffer.split(/\r?\n\r?\n/);
        buffer = blocks.pop() ?? "";
        for (const block of blocks) {
          let ev = "";
          let dataLine = "";
          for (const line of block.split(/\r?\n/)) {
            if (line.startsWith("event:")) ev = line.slice(6).trim();
            else if (line.startsWith("data:")) dataLine += line.slice(5).trim();
          }
          if (!ev || !dataLine) continue;
          const payload = JSON.parse(dataLine);
          if (ev === "conversation") {
            setConversationId(payload.conversation_id);
          } else if (ev === "sources") {
            setTurns((t) => upsertLast(t, { sources: payload }));
          } else if (ev === "token") {
            setTurns((t) => upsertLast(t, { appendText: payload.t }));
            scrollDown();
          } else if (ev === "done") {
            setTurns((t) => upsertLast(t, { streaming: false }));
          }
        }
      }
    } catch {
      setTurns((t) => upsertLast(t, { appendText: "\n\n[오류] 답변 생성에 실패했습니다.", streaming: false }));
    } finally {
      setBusy(false);
      setTurns((t) => upsertLast(t, { streaming: false }));
    }
  }

  async function saveTurnAsNote(turn: Turn, index: number) {
    if (turn.role !== "assistant" || !turn.text.trim() || turn.streaming) return;
    const previousQuestion = [...turns.slice(0, index)].reverse().find((t) => t.role === "user")?.text;
    const res = await api.createNoteFromChat({
      title: previousQuestion || "채팅 답변 노트",
      question: previousQuestion,
      answer: turn.text,
      sources: turn.sources,
      project_id: projectId === "" ? undefined : Number(projectId),
    });
    router.push(`/wiki?note=${res.note_id}`);
  }

  const empty = turns.length === 0;

  return (
    <div className="mx-auto flex h-full w-full max-w-4xl flex-col">
      {empty ? (
        <div className="flex min-h-0 flex-1 flex-col pt-[8vh]">
          <section className="mx-auto w-full max-w-3xl">
            <div className="mb-7 text-center">
              <div className="mb-4 inline-grid h-12 w-12 place-items-center rounded-2xl bg-[var(--accent-soft)]">
                <Search size={21} className="text-[var(--accent)]" />
              </div>
              <h2 className="text-2xl font-semibold tracking-normal sm:text-3xl">
                세컨드 브레인에서 무엇을 찾을까요?
              </h2>
              <p className="mt-2 text-sm text-muted">
                문서, 노트, 프로젝트 기록을 함께 읽고 근거가 있는 답변을 만듭니다.
              </p>
            </div>

            <ChatComposer
              input={input}
              setInput={setInput}
              send={send}
              busy={busy}
              category={category}
              setCategory={setCategory}
              projectId={projectId}
              setProjectId={setProjectId}
              categories={categories}
              projects={projects}
              prominent
            />

            <div className="mt-5 flex flex-wrap justify-center gap-2">
              {SUGGESTIONS.map((s) => (
                <Chip key={s} onClick={() => send(s)}>
                  {s}
                </Chip>
              ))}
            </div>

            <div className="mt-8 grid gap-3 sm:grid-cols-3">
              {FOCUS_AREAS.map(({ icon: Icon, label, value }) => (
                <div
                  key={label}
                  className="hairline flex items-center gap-3 rounded-xl bg-surface/55 px-4 py-3"
                >
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-surface-2">
                    <Icon size={17} className="text-[var(--accent)]" />
                  </span>
                  <div className="min-w-0">
                    <div className="text-sm font-medium">{label}</div>
                    <div className="truncate text-xs text-muted">{value}</div>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </div>
      ) : (
        <>
          <div className="shrink-0 pb-5">
            <ChatComposer
              input={input}
              setInput={setInput}
              send={send}
              busy={busy}
              category={category}
              setCategory={setCategory}
              projectId={projectId}
              setProjectId={setProjectId}
              categories={categories}
              projects={projects}
            />
          </div>
          <div ref={scrollRef} className="min-h-0 flex-1 space-y-6 overflow-y-auto pb-4">
            {turns.map((turn, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                className={turn.role === "user" ? "flex justify-end" : "flex justify-start"}
              >
                <div className={turn.role === "user" ? "max-w-[80%]" : "w-full"}>
                  <div
                    className={
                      turn.role === "user"
                        ? "rounded-2xl rounded-br-sm bg-[var(--accent)] px-4 py-2.5 text-sm text-white"
                        : "rounded-2xl rounded-bl-sm border border-border bg-surface px-4 py-3 text-sm leading-relaxed"
                    }
                  >
                    {turn.role === "assistant" ? (
                      turn.text ? (
                        <>
                          <Markdown>{turn.text}</Markdown>
                          {turn.streaming && <span className="ml-0.5 animate-pulse">▌</span>}
                        </>
                      ) : (
                        turn.streaming && <Typing />
                      )
                    ) : (
                      turn.text
                    )}
                  </div>
                  {turn.sources && turn.sources.length > 0 && (
                    <SourceList sources={turn.sources} />
                  )}
                  {turn.role === "assistant" && turn.text && !turn.streaming && (
                    <button
                      onClick={() => saveTurnAsNote(turn, i)}
                      className="mt-2 flex items-center gap-1.5 rounded-lg border border-border bg-surface-2 px-2.5 py-1 text-xs text-muted transition-colors hover:text-[var(--accent)]"
                    >
                      <BookOpenText size={12} />
                      위키 노트로 저장
                    </button>
                  )}
                </div>
              </motion.div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

function ChatComposer({
  input,
  setInput,
  send,
  busy,
  category,
  setCategory,
  projectId,
  setProjectId,
  categories,
  projects,
  prominent = false,
}: {
  input: string;
  setInput: (value: string) => void;
  send: (message: string) => void;
  busy: boolean;
  category?: string;
  setCategory: (value: string | undefined) => void;
  projectId: number | "";
  setProjectId: (value: number | "") => void;
  categories: Awaited<ReturnType<typeof api.categories>>;
  projects: Awaited<ReturnType<typeof api.projects>>;
  prominent?: boolean;
}) {
  return (
    <div className="mx-auto w-full max-w-3xl">
      <div className="mb-2 flex flex-wrap items-center gap-1.5">
        {projects.length > 0 && (
          <select
            value={projectId}
            onChange={(e) => setProjectId(e.target.value === "" ? "" : Number(e.target.value))}
            className="rounded-full border border-border bg-surface-2 px-3 py-1 text-xs outline-none"
            title="프로젝트 범위로 한정"
          >
            <option value="">전체 지식</option>
            {projects.map((p) => (
              <option key={p.project_id} value={p.project_id}>
                {p.name}
              </option>
            ))}
          </select>
        )}
        <Chip active={!category} onClick={() => setCategory(undefined)}>
          전체
        </Chip>
        {categories.slice(0, 6).map((c) => (
          <Chip
            key={c.category_id}
            active={category === c.category_name}
            onClick={() => setCategory(c.category_name)}
          >
            {c.category_name}
          </Chip>
        ))}
      </div>

      <div className="card flex items-end gap-2 p-2 shadow-[0_18px_55px_rgba(0,0,0,0.18)]">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              send(input);
            }
          }}
          rows={prominent ? 2 : 1}
          placeholder="세컨드 브레인에 질문하세요"
          className="max-h-36 min-h-11 flex-1 resize-none bg-transparent px-3 py-2 text-sm outline-none placeholder:text-muted"
        />
        <button
          onClick={() => send(input)}
          disabled={busy || !input.trim()}
          className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-[var(--accent)] text-white transition-opacity disabled:opacity-40"
          aria-label="질문 보내기"
        >
          <Send size={16} />
        </button>
      </div>
    </div>
  );
}

function SourceList({ sources }: { sources: SourceCard[] }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [viewing, setViewing] = useState<SourceCard | null>(null);
  return (
    <div className="mt-2.5">
      <button
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-1.5 rounded-lg border border-border bg-surface-2 px-2.5 py-1 text-xs text-muted transition-colors hover:text-fg"
      >
        <FileText size={12} className="text-[var(--accent)]" />
        근거 문서 {sources.length}개
        <ChevronDown
          size={13}
          className="transition-transform"
          style={{ transform: open ? "rotate(180deg)" : "none" }}
        />
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden"
          >
            <div className="mt-2 flex flex-wrap gap-2">
              {sources.map((s, idx) => (
                <button
                  key={`${s.source_type}-${s.document_id ?? s.note_id ?? s.chunk_id}-${idx}`}
                  onClick={() => {
                    if (s.source_type === "note" && s.note_id != null) {
                      router.push(`/wiki?note=${s.note_id}`);
                    } else if (s.document_id != null) {
                      setViewing(s);
                    }
                  }}
                  className="card flex max-w-xs items-start gap-2 px-3 py-2 text-left text-xs transition-colors hover:border-[var(--accent)]"
                  title={s.source_type === "note" ? "위키 노트 열기" : "원본 보기"}
                >
                  <FileText size={13} className="mt-0.5 shrink-0 text-[var(--accent)]" />
                  <div className="min-w-0">
                    <div className="truncate font-medium">
                      [{idx + 1}] {s.title ?? "문서"}
                    </div>
                    <div className="text-[10px] text-muted">
                      {s.source_type === "note" ? "위키 노트" : s.category} · score {s.score}
                    </div>
                    {s.match_reason && (
                      <div className="truncate text-[10px] text-muted">{s.match_reason}</div>
                    )}
                  </div>
                </button>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
      <AnimatePresence>
        {viewing && (
          <FileViewer
            documentId={viewing.document_id!}
            title={viewing.title}
            onClose={() => setViewing(null)}
          />
        )}
      </AnimatePresence>
    </div>
  );
}

function Typing() {
  return (
    <span className="inline-flex gap-1 py-1">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="h-1.5 w-1.5 rounded-full bg-muted"
          style={{ animation: `pulse-dot 1s ${i * 0.15}s infinite` }}
        />
      ))}
    </span>
  );
}

function upsertLast(
  turns: Turn[],
  patch: { appendText?: string; sources?: SourceCard[]; streaming?: boolean },
): Turn[] {
  const copy = [...turns];
  const last = copy[copy.length - 1];
  if (!last || last.role !== "assistant") return copy;
  copy[copy.length - 1] = {
    ...last,
    text: patch.appendText != null ? last.text + patch.appendText : last.text,
    sources: patch.sources ?? last.sources,
    streaming: patch.streaming ?? last.streaming,
  };
  return copy;
}
