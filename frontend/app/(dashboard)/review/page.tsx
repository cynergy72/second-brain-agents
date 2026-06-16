"use client";

import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ArchiveX, CheckCircle2, Clock, FileText, FolderTree, NotebookText } from "lucide-react";
import { api } from "@/lib/api";
import { fmtTime } from "@/lib/utils";

export default function ReviewPage() {
  const router = useRouter();
  const { data } = useQuery({ queryKey: ["daily-review"], queryFn: api.dailyReview });

  const attention = data?.attention;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div>
        <h2 className="text-base font-semibold">데일리 리뷰</h2>
        <p className="text-sm text-muted">오늘 다시 봐야 할 지식, 작업, 빈 곳을 한 번에 점검합니다.</p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        <Metric icon={<ArchiveX size={16} />} label="실패 항목" value={attention?.failed ?? 0} onClick={() => router.push("/failed")} />
        <Metric icon={<FolderTree size={16} />} label="미분류" value={attention?.unsorted ?? 0} onClick={() => router.push("/documents?category=99_Unsorted")} />
        <Metric icon={<CheckCircle2 size={16} />} label="열린 작업" value={attention?.open_tasks ?? 0} onClick={() => router.push("/tasks")} />
        <Metric icon={<AlertTriangle size={16} />} label="추적 리스크" value={attention?.tracking_risks ?? 0} onClick={() => router.push("/tasks")} />
        <Metric icon={<NotebookText size={16} />} label="위키 노트" value={attention?.wiki_notes ?? 0} onClick={() => router.push("/wiki")} />
      </div>

      <div className="grid gap-5 lg:grid-cols-[1fr_360px]">
        <section className="overflow-hidden rounded-xl border border-border bg-surface">
          <div className="flex items-center gap-2 border-b border-border px-4 py-3">
            <FileText size={15} className="text-[var(--accent)]" />
            <h3 className="text-sm font-semibold">최근 들어온 문서</h3>
          </div>
          <div className="divide-y divide-border">
            {(data?.recent_documents ?? []).map((doc) => (
              <button
                key={doc.document_id}
                onClick={() => router.push(`/documents?category=${encodeURIComponent(doc.category ?? "")}`)}
                className="grid w-full grid-cols-[1fr_120px_70px] gap-3 px-4 py-3 text-left text-sm transition-colors hover:bg-surface-2"
              >
                <span className="truncate font-medium">{doc.title || "Untitled"}</span>
                <span className="truncate text-xs text-muted">{doc.category || "-"}</span>
                <span className="text-xs text-muted">P{doc.importance ?? 3}</span>
              </button>
            ))}
            {(!data || data.recent_documents.length === 0) && (
              <div className="px-4 py-10 text-center text-sm text-muted">최근 문서가 없습니다.</div>
            )}
          </div>
        </section>

        <section className="overflow-hidden rounded-xl border border-border bg-surface">
          <div className="flex items-center gap-2 border-b border-border px-4 py-3">
            <Clock size={15} className="text-[var(--accent)]" />
            <h3 className="text-sm font-semibold">오래된 지식 영역</h3>
          </div>
          <div className="divide-y divide-border">
            {(data?.stale_categories ?? []).map((cat) => (
              <button
                key={cat.category ?? "unknown"}
                onClick={() => router.push(`/documents?category=${encodeURIComponent(cat.category ?? "")}`)}
                className="flex w-full items-center gap-3 px-4 py-3 text-left transition-colors hover:bg-surface-2"
              >
                <span className="min-w-0 flex-1 truncate text-sm font-medium">{cat.category || "기타"}</span>
                <span className="text-xs text-muted">{cat.doc_count} docs</span>
                <span className="text-xs" style={{ color: "var(--warn)" }}>
                  {cat.days_since ?? "-"}일
                </span>
              </button>
            ))}
            {(!data || data.stale_categories.length === 0) && (
              <div className="px-4 py-10 text-center text-sm text-muted">오래 방치된 영역이 없습니다.</div>
            )}
          </div>
        </section>
      </div>

      <section className="overflow-hidden rounded-xl border border-border bg-surface">
        <div className="flex items-center gap-2 border-b border-border px-4 py-3">
          <CheckCircle2 size={15} className="text-[var(--accent)]" />
          <h3 className="text-sm font-semibold">우선 확인할 작업/리스크</h3>
        </div>
        <div className="divide-y divide-border">
          {(data?.open_items ?? []).map((item) => (
            <div key={item.item_id} className="grid grid-cols-[100px_1fr_80px_110px] gap-3 px-4 py-3 text-sm">
              <span className="text-xs font-medium text-muted">{item.item_type}</span>
              <span className="truncate font-medium">{item.title}</span>
              <span className="text-xs text-muted">P{item.priority ?? 3}</span>
              <span className="text-xs text-muted">{fmtTime(item.updated_at)}</span>
            </div>
          ))}
          {(!data || data.open_items.length === 0) && (
            <div className="px-4 py-10 text-center text-sm text-muted">열린 작업이나 리스크가 없습니다.</div>
          )}
        </div>
      </section>
    </div>
  );
}

function Metric({
  icon,
  label,
  value,
  onClick,
}: {
  icon: React.ReactNode;
  label: string;
  value: number;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className="flex items-center gap-3 rounded-xl border border-border bg-surface px-4 py-3 text-left transition-colors hover:bg-surface-2"
    >
      <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-[var(--accent-soft)] text-[var(--accent)]">
        {icon}
      </span>
      <span className="min-w-0">
        <span className="block text-xl font-semibold tabular-nums">{value}</span>
        <span className="block truncate text-xs text-muted">{label}</span>
      </span>
    </button>
  );
}
