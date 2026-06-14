"use client";

import { useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { Send, Sparkles, FileText, ChevronDown } from "lucide-react";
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
  "MCP Hub와 Context Fabric는 어떻게 연결되나?",
  "Teradata Vector Store 기반 Second Brain 설계 요약해줘",
  "RAG 파이프라인의 단계는?",
];

export default function ChatPage() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [category, setCategory] = useState<string | undefined>();
  const [projectId, setProjectId] = useState<number | "">("");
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
          if (ev === "sources") {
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

  const empty = turns.length === 0;

  return (
    <div className="mx-auto flex h-full max-w-3xl flex-col">
      <div ref={scrollRef} className="flex-1 space-y-6 overflow-y-auto pb-4">
        {empty && (
          <div className="flex h-full flex-col items-center justify-center gap-5 text-center">
            <span className="grid h-14 w-14 place-items-center rounded-2xl bg-[var(--accent-soft)]">
              <Sparkles className="text-[var(--accent)]" />
            </span>
            <div>
              <h2 className="text-xl font-semibold">무엇이든 물어보세요</h2>
              <p className="mt-1 text-sm text-muted">저장된 지식에서 근거를 찾아 답변합니다.</p>
            </div>
            <div className="flex flex-wrap justify-center gap-2">
              {SUGGESTIONS.map((s) => (
                <Chip key={s} onClick={() => send(s)}>
                  {s}
                </Chip>
              ))}
            </div>
          </div>
        )}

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
            </div>
          </motion.div>
        ))}
      </div>

      <div className="pt-2">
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
                  📂 {p.name}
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
        <div className="card flex items-end gap-2 p-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                send(input);
              }
            }}
            rows={1}
            placeholder="질문을 입력하세요…  (Enter 전송 · Shift+Enter 줄바꿈)"
            className="max-h-32 flex-1 resize-none bg-transparent px-3 py-2 text-sm outline-none placeholder:text-muted"
          />
          <button
            onClick={() => send(input)}
            disabled={busy || !input.trim()}
            className="grid h-9 w-9 place-items-center rounded-xl bg-[var(--accent)] text-white transition-opacity disabled:opacity-40"
          >
            <Send size={16} />
          </button>
        </div>
      </div>
    </div>
  );
}

function SourceList({ sources }: { sources: SourceCard[] }) {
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
                  key={s.chunk_id}
                  onClick={() => setViewing(s)}
                  className="card flex max-w-xs items-start gap-2 px-3 py-2 text-left text-xs transition-colors hover:border-[var(--accent)]"
                  title="원본 보기"
                >
                  <FileText size={13} className="mt-0.5 shrink-0 text-[var(--accent)]" />
                  <div className="min-w-0">
                    <div className="truncate font-medium">
                      [{idx + 1}] {s.title ?? "문서"}
                    </div>
                    <div className="text-[10px] text-muted">
                      {s.category} · score {s.score}
                    </div>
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
            documentId={viewing.document_id}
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
