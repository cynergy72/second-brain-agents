"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown, FolderInput } from "lucide-react";
import { api } from "@/lib/api";
import { useIngestionStream } from "@/lib/useIngestionStream";
import { KpiCard } from "@/components/ui/KpiCard";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { PipelineStepper } from "@/components/ingestion/PipelineStepper";
import { fmtDuration, fmtTime } from "@/lib/utils";

export default function InboxPage() {
  const qc = useQueryClient();
  const [expanded, setExpanded] = useState<number | null>(null);

  const { data: stats } = useQuery({ queryKey: ["stats"], queryFn: api.stats, refetchInterval: 4000 });
  const { data: files = [] } = useQuery({
    queryKey: ["files"],
    queryFn: () => api.files(),
    refetchInterval: 4000,
  });

  useIngestionStream(() => {
    qc.invalidateQueries({ queryKey: ["files"] });
    qc.invalidateQueries({ queryKey: ["stats"] });
  });

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <KpiCard label="오늘 수집" value={stats?.today_ingested ?? 0} />
        <KpiCard label="처리 중" value={stats?.processing ?? 0} accent="var(--warn)" />
        <KpiCard label="완료" value={stats?.completed ?? 0} accent="var(--ok)" />
        <KpiCard label="실패" value={stats?.failed ?? 0} accent="var(--err)" />
      </div>

      <div className="card overflow-hidden">
        <div className="grid grid-cols-[1.6fr_0.8fr_1fr_0.7fr_0.6fr_0.3fr] gap-3 border-b border-border px-5 py-3 text-[11px] font-medium uppercase tracking-wide text-muted">
          <span>파일명</span>
          <span>상태</span>
          <span>카테고리</span>
          <span>감지</span>
          <span>처리시간</span>
          <span />
        </div>

        <AnimatePresence initial={false}>
          {files.map((f) => {
            const open = expanded === f.file_id;
            return (
              <motion.div
                key={f.file_id}
                layout
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="border-b border-border last:border-0"
              >
                <button
                  onClick={() => setExpanded(open ? null : f.file_id)}
                  className="grid w-full grid-cols-[1.6fr_0.8fr_1fr_0.7fr_0.6fr_0.3fr] items-center gap-3 px-5 py-3.5 text-left text-sm transition-colors hover:bg-surface-2"
                >
                  <span className="truncate font-medium" title={f.original_file_name ?? ""}>
                    {f.original_file_name}
                  </span>
                  <StatusBadge status={f.ingestion_status} />
                  <span className="truncate text-muted">{f.category ?? "—"}</span>
                  <span className="text-muted">{fmtTime(f.detected_at)}</span>
                  <span className="text-muted">{fmtDuration(f.started_at, f.completed_at)}</span>
                  <ChevronDown
                    size={15}
                    className="justify-self-end text-muted transition-transform"
                    style={{ transform: open ? "rotate(180deg)" : "none" }}
                  />
                </button>

                <AnimatePresence>
                  {open && <ExpandedRow fileId={f.file_id} error={f.error_message} />}
                </AnimatePresence>
              </motion.div>
            );
          })}
          {files.length === 0 && (
            <div className="px-5 py-16 text-center text-sm text-muted">
              아직 수집된 파일이 없습니다. <code className="text-fg">inbox/</code> 폴더에 파일을 넣어보세요.
            </div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

function ExpandedRow({ fileId, error }: { fileId: number; error: string | null }) {
  const { data } = useQuery({
    queryKey: ["file", fileId],
    queryFn: () => api.file(fileId),
    refetchInterval: 3000,
  });
  return (
    <motion.div
      initial={{ height: 0, opacity: 0 }}
      animate={{ height: "auto", opacity: 1 }}
      exit={{ height: 0, opacity: 0 }}
      className="overflow-hidden bg-surface-2/40"
    >
      <div className="space-y-3 px-5 py-4">
        <PipelineStepper steps={data?.steps ?? []} />
        {(() => {
          const store = data?.steps?.find((s) => s.step_name === "store");
          if (!store?.log_message) return null;
          const inPlace = store.log_message.startsWith("in place:");
          const rel = inPlace ? store.log_message.replace("in place:", "").trim() : store.log_message;
          const full = inPlace ? `projects/${rel}` : `library/${rel}`;
          return (
            <div className="flex items-center gap-1.5 rounded-lg border border-border bg-surface px-3 py-2">
              <FolderInput size={13} className="shrink-0 text-[var(--accent)]" />
              <span className="text-[11px] text-muted">보관 위치</span>
              <code className="truncate text-[11px] text-fg" title={full}>{full}</code>
            </div>
          );
        })()}
        {error && (
          <div
            className="rounded-lg px-3 py-2 text-xs"
            style={{ background: "color-mix(in srgb, var(--err) 12%, transparent)", color: "var(--err)" }}
          >
            {error}
          </div>
        )}
      </div>
    </motion.div>
  );
}
