"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { motion, AnimatePresence } from "framer-motion";
import { NotebookPen, Sparkles, FolderTree } from "lucide-react";
import { api } from "@/lib/api";
import { useIngestionStream } from "@/lib/useIngestionStream";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { fmtTime } from "@/lib/utils";

interface Submitted {
  name: string;
  at: string;
}

export default function NotePage() {
  const qc = useQueryClient();
  const [title, setTitle] = useState("");
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [projectId, setProjectId] = useState<number | "">("");
  const [submitted, setSubmitted] = useState<Submitted[]>([]);

  const { data: projects = [] } = useQuery({ queryKey: ["projects"], queryFn: api.projects });
  // Live ingestion feed refreshes the recent-notes status as they classify.
  const { data: files = [] } = useQuery({
    queryKey: ["files"],
    queryFn: () => api.files(),
    refetchInterval: submitted.length ? 3000 : false,
  });
  useIngestionStream(() => qc.invalidateQueries({ queryKey: ["files"] }));

  async function save() {
    if (!text.trim() || busy) return;
    setBusy(true);
    try {
      const res = await api.ingestText({
        title: title.trim() || undefined,
        text,
        project_id: projectId === "" ? undefined : Number(projectId),
      });
      setSubmitted((s) => [{ name: res.file_name, at: new Date().toISOString() }, ...s].slice(0, 8));
      setTitle("");
      setText("");
    } catch {
      /* surfaced via lack of new row; keep form */
    } finally {
      setBusy(false);
    }
  }

  const recent = submitted
    .map((s) => ({ sub: s, file: files.find((f) => f.original_file_name === s.name) }))
    .filter(Boolean);

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-start gap-3">
        <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-[var(--accent-soft)]">
          <NotebookPen size={18} className="text-[var(--accent)]" />
        </span>
        <div>
          <h2 className="text-base font-semibold">텍스트 메모를 입력하세요</h2>
          <p className="text-sm text-muted">
            저장하면 파일과 동일하게 자동 분류되어 라이브러리에 정리되고, 채팅에서 검색됩니다.
          </p>
        </div>
      </div>

      <div className="card space-y-3 p-4">
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="제목 (선택)"
          className="w-full bg-transparent text-sm font-medium outline-none placeholder:text-muted"
        />
        <div className="h-px bg-border" />
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if ((e.metaKey || e.ctrlKey) && e.key === "Enter") save();
          }}
          rows={12}
          placeholder="여기에 내용을 붙여넣거나 입력하세요…  (⌘↵ 저장)"
          className="w-full resize-y bg-transparent text-sm leading-relaxed outline-none placeholder:text-muted"
        />
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="text-xs text-muted">{text.length.toLocaleString()}자</span>
            <select
              value={projectId}
              onChange={(e) => setProjectId(e.target.value === "" ? "" : Number(e.target.value))}
              className="rounded-lg border border-border bg-surface-2 px-2.5 py-1.5 text-xs outline-none"
              title="프로젝트에 귀속 (선택)"
            >
              <option value="">프로젝트 없음 (자동 분류)</option>
              {projects.map((p) => (
                <option key={p.project_id} value={p.project_id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>
          <button
            onClick={save}
            disabled={busy || !text.trim()}
            className="flex items-center gap-1.5 rounded-xl bg-[var(--accent)] px-4 py-2 text-sm font-medium text-white transition-opacity disabled:opacity-40"
          >
            <Sparkles size={15} />
            {busy ? "저장 중…" : "저장 & 분류"}
          </button>
        </div>
      </div>

      <AnimatePresence>
        {recent.length > 0 && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">
              방금 저장한 메모
            </h3>
            {recent.map(({ sub, file }) => (
              <motion.div
                key={sub.name + sub.at}
                layout
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                className="card flex items-center gap-3 px-4 py-3"
              >
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-medium">{sub.name}</div>
                  {file?.category && (
                    <div className="mt-0.5 flex items-center gap-1.5 text-[11px] text-muted">
                      <FolderTree size={11} className="text-[var(--accent)]" />
                      {file.category}
                    </div>
                  )}
                </div>
                <span className="text-[11px] text-muted">{fmtTime(sub.at)}</span>
                <StatusBadge status={file?.ingestion_status ?? "DETECTED"} />
              </motion.div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
