"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Circle, Filter, ListTodo } from "lucide-react";
import { api } from "@/lib/api";
import { fmtTime } from "@/lib/utils";
import type { KnowledgeItem } from "@/lib/types";

export default function TasksPage() {
  const qc = useQueryClient();
  const { data: items = [] } = useQuery({
    queryKey: ["items", "tasks"],
    queryFn: async () => {
      const [tasks, risks] = await Promise.all([
        api.items({ item_type: "TASK", limit: 120 }),
        api.items({ item_type: "RISK", limit: 120 }),
      ]);
      return [...tasks, ...risks].sort((a, b) => (b.updated_at ?? "").localeCompare(a.updated_at ?? ""));
    },
  });
  const update = useMutation({
    mutationFn: ({ id, status }: { id: number; status: string }) => api.updateItem(id, { status }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["items"] }),
  });

  const open = items.filter((item) => item.status !== "done");
  const done = items.filter((item) => item.status === "done");

  return (
    <div className="mx-auto max-w-6xl space-y-5">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold">작업과 리스크</h2>
          <p className="text-sm text-muted">수집 문서에서 자동 추출된 액션 아이템과 추적 리스크입니다.</p>
        </div>
        <div className="flex items-center gap-2 rounded-lg border border-border bg-surface-2 px-3 py-2 text-xs text-muted">
          <Filter size={13} />
          미완료 {open.length} · 완료 {done.length}
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-border bg-surface">
        <div className="grid grid-cols-[32px_92px_1fr_90px_130px] gap-3 border-b border-border px-4 py-2 text-xs font-medium text-muted">
          <span />
          <span>유형</span>
          <span>내용</span>
          <span>중요도</span>
          <span>상태</span>
        </div>
        {items.length === 0 ? (
          <div className="px-4 py-12 text-center text-sm text-muted">아직 추출된 작업이나 리스크가 없습니다.</div>
        ) : (
          items.map((item) => (
            <TaskRow
              key={item.item_id}
              item={item}
              onDone={() => update.mutate({ id: item.item_id, status: item.status === "done" ? "open" : "done" })}
            />
          ))
        )}
      </div>
    </div>
  );
}

function TaskRow({ item, onDone }: { item: KnowledgeItem; onDone: () => void }) {
  const done = item.status === "done";
  return (
    <div className="grid grid-cols-[32px_92px_1fr_90px_130px] gap-3 border-b border-border px-4 py-3 text-sm last:border-b-0">
      <button onClick={onDone} className="mt-0.5 text-muted hover:text-[var(--accent)]">
        {done ? <CheckCircle2 size={17} /> : <Circle size={17} />}
      </button>
      <div className="flex items-center gap-1.5 text-xs font-medium">
        {item.item_type === "RISK" ? (
          <AlertTriangle size={14} style={{ color: "var(--warn)" }} />
        ) : (
          <ListTodo size={14} className="text-[var(--accent)]" />
        )}
        {item.item_type}
      </div>
      <div className="min-w-0">
        <div className={done ? "line-clamp-1 text-muted line-through" : "line-clamp-1 font-medium"}>
          {item.title}
        </div>
        <div className="mt-0.5 line-clamp-2 text-xs leading-relaxed text-muted">
          {item.description || item.evidence || "설명 없음"}
        </div>
        <div className="mt-1 text-[10px] text-muted">{fmtTime(item.updated_at ?? item.created_at)}</div>
      </div>
      <div className="text-xs text-muted">P{item.priority ?? 3}</div>
      <div className="text-xs text-muted">{item.status || "open"}</div>
    </div>
  );
}
