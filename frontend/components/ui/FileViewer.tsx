"use client";

import { useState } from "react";
import { createPortal } from "react-dom";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { X, Download, FileText, Eye, Code, ExternalLink } from "lucide-react";
import { api } from "@/lib/api";
import { Markdown } from "@/components/ui/Markdown";

const MD_EXTS = new Set([".md", ".markdown"]);

export function FileViewer({
  documentId,
  title,
  onClose,
}: {
  documentId: number;
  title?: string | null;
  onClose: () => void;
}) {
  const [raw, setRaw] = useState(false);
  const { data, isLoading, isError } = useQuery({
    queryKey: ["doc-content", documentId],
    queryFn: () => api.documentContent(documentId),
  });
  const isMd = data?.kind === "text" && data.ext && MD_EXTS.has(data.ext);

  if (typeof window === "undefined") return null;

  // Portal to <body> so the modal escapes the chat message's transformed ancestor
  // (CSS `position: fixed` is relative to a transformed parent, which would
  //  otherwise anchor/clip the popup inside the answer area).
  return createPortal(
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onClick={onClose}
      className="fixed inset-0 z-[60] flex items-center justify-center bg-black/60 p-4"
    >
      <motion.div
        initial={{ opacity: 0, scale: 0.96 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.96 }}
        transition={{ type: "spring", damping: 26, stiffness: 280 }}
        onClick={(e) => e.stopPropagation()}
        className="flex h-[88vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-border bg-surface shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-border px-5 py-3.5">
          <div className="flex min-w-0 items-center gap-2">
            <FileText size={15} className="shrink-0 text-[var(--accent)]" />
            <span className="truncate text-sm font-medium">{data?.name ?? title ?? "원본 파일"}</span>
          </div>
          <div className="flex items-center gap-1">
            {isMd && (
              <div className="mr-1 flex items-center rounded-lg border border-border bg-surface-2 p-0.5 text-xs">
                <button
                  onClick={() => setRaw(false)}
                  className={`flex items-center gap-1 rounded-md px-2 py-1 ${!raw ? "bg-[var(--accent-soft)] text-[var(--accent)]" : "text-muted"}`}
                >
                  <Eye size={12} /> 미리보기
                </button>
                <button
                  onClick={() => setRaw(true)}
                  className={`flex items-center gap-1 rounded-md px-2 py-1 ${raw ? "bg-[var(--accent-soft)] text-[var(--accent)]" : "text-muted"}`}
                >
                  <Code size={12} /> 원본
                </button>
              </div>
            )}
            <a
              href={api.rawUrl(documentId)}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-1 rounded-lg border border-border bg-surface-2 px-2.5 py-1.5 text-xs text-muted hover:text-fg"
              title="새 탭에서 열기"
            >
              <ExternalLink size={13} /> 새 탭
            </a>
            <a
              href={api.downloadUrl(documentId)}
              className="flex items-center gap-1 rounded-lg border border-border bg-surface-2 px-2.5 py-1.5 text-xs text-muted hover:text-fg"
              title="원본 다운로드"
            >
              <Download size={13} /> 다운로드
            </a>
            <button onClick={onClose} className="ml-1 text-muted hover:text-fg">
              <X size={18} />
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {isLoading ? (
            <div className="space-y-3">
              <div className="skeleton h-5 w-1/2 rounded" />
              <div className="skeleton h-32 rounded" />
            </div>
          ) : isError || !data ? (
            <p className="text-sm text-muted">원본 파일을 찾을 수 없습니다.</p>
          ) : data.kind === "binary" && data.ext === ".pdf" ? (
            <iframe
              src={api.rawUrl(documentId)}
              title={data.name}
              className="h-full w-full rounded-lg border border-border"
            />
          ) : data.kind === "binary" ? (
            <div className="flex flex-col items-center gap-3 py-16 text-center">
              <FileText size={28} className="text-muted" />
              <p className="text-sm text-muted">
                <code>{data.ext}</code> 파일은 미리보기를 지원하지 않습니다.
              </p>
              <a
                href={api.downloadUrl(documentId)}
                className="flex items-center gap-1.5 rounded-xl bg-[var(--accent)] px-4 py-2 text-sm font-medium text-white"
              >
                <Download size={15} /> 원본 다운로드
              </a>
            </div>
          ) : isMd && !raw ? (
            <Markdown prose>{data.content ?? ""}</Markdown>
          ) : (
            <pre className="overflow-x-auto whitespace-pre-wrap rounded-lg border border-border bg-bg p-4 text-xs leading-relaxed">
              {data.content}
            </pre>
          )}
        </div>
      </motion.div>
    </motion.div>,
    document.body,
  );
}
