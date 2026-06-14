"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { RotateCw, AlertTriangle } from "lucide-react";
import { api } from "@/lib/api";
import { fmtTime } from "@/lib/utils";

export default function FailedPage() {
  const qc = useQueryClient();
  const [toast, setToast] = useState<string | null>(null);

  const { data: files = [], isLoading } = useQuery({
    queryKey: ["files", "FAILED"],
    queryFn: () => api.files({ status: "FAILED" }),
    refetchInterval: 5000,
  });

  const retry = useMutation({
    mutationFn: (id: number) => api.retry(id),
    onSuccess: () => {
      setToast("재처리 큐에 추가했습니다.");
      qc.invalidateQueries({ queryKey: ["files"] });
      setTimeout(() => setToast(null), 2500);
    },
    onError: () => {
      setToast("재처리 실패: 원본 파일을 찾을 수 없습니다.");
      setTimeout(() => setToast(null), 3000);
    },
  });

  return (
    <div className="mx-auto max-w-4xl space-y-4">
      {isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="skeleton h-20 rounded-xl" />
          ))}
        </div>
      ) : files.length === 0 ? (
        <div className="card flex flex-col items-center gap-3 px-5 py-16 text-center">
          <span className="grid h-12 w-12 place-items-center rounded-2xl bg-[var(--accent-soft)]">
            <AlertTriangle size={20} className="text-[var(--ok)]" />
          </span>
          <p className="text-sm text-muted">실패한 파일이 없습니다. 모두 정상 처리되었습니다.</p>
        </div>
      ) : (
        files.map((f) => (
          <motion.div
            key={f.file_id}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            className="card flex items-start gap-4 px-5 py-4"
          >
            <span className="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-lg"
              style={{ background: "color-mix(in srgb, var(--err) 14%, transparent)" }}>
              <AlertTriangle size={16} style={{ color: "var(--err)" }} />
            </span>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <span className="truncate text-sm font-medium">{f.original_file_name}</span>
                <span className="text-[11px] text-muted">· {fmtTime(f.detected_at)}</span>
              </div>
              <p className="mt-1 text-xs leading-relaxed" style={{ color: "var(--err)" }}>
                {f.error_message ?? "알 수 없는 오류"}
              </p>
            </div>
            <button
              onClick={() => retry.mutate(f.file_id)}
              disabled={retry.isPending}
              className="flex shrink-0 items-center gap-1.5 rounded-lg border border-border bg-surface-2 px-3 py-1.5 text-xs font-medium transition-colors hover:text-[var(--accent)] disabled:opacity-50"
            >
              <RotateCw size={13} className={retry.isPending ? "animate-spin" : ""} />
              재처리
            </button>
          </motion.div>
        ))
      )}

      {toast && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="fixed bottom-6 left-1/2 -translate-x-1/2 rounded-xl border border-border bg-surface px-4 py-2.5 text-sm shadow-lg"
        >
          {toast}
        </motion.div>
      )}
    </div>
  );
}
