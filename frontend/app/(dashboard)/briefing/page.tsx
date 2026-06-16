"use client";

import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, CheckSquare, ClipboardList, Lightbulb } from "lucide-react";
import { api } from "@/lib/api";
import type { KnowledgeItem } from "@/lib/types";

const SECTIONS = [
  { key: "DECISION", label: "결정사항", icon: CheckSquare },
  { key: "TASK", label: "액션 아이템", icon: ClipboardList },
  { key: "RISK", label: "리스크", icon: AlertTriangle },
  { key: "FACT", label: "핵심 사실", icon: Lightbulb },
] as const;

export default function BriefingPage() {
  const { data } = useQuery({ queryKey: ["briefing"], queryFn: () => api.briefing() });

  return (
    <div className="mx-auto max-w-6xl space-y-5">
      <div>
        <h2 className="text-base font-semibold">브리핑</h2>
        <p className="text-sm text-muted">문서에서 자동 추출한 사실, 결정, 작업, 리스크를 한 곳에서 확인합니다.</p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {SECTIONS.map(({ key, label, icon: Icon }) => (
          <section key={key} className="overflow-hidden rounded-xl border border-border bg-surface">
            <div className="flex items-center gap-2 border-b border-border px-4 py-3">
              <Icon size={15} className="text-[var(--accent)]" />
              <h3 className="text-sm font-semibold">{label}</h3>
              <span className="ml-auto text-xs text-muted">{data?.[key]?.length ?? 0}</span>
            </div>
            <div className="divide-y divide-border">
              {(data?.[key] ?? []).slice(0, 8).map((item) => (
                <BriefItem key={item.item_id} item={item} />
              ))}
              {(!data || data[key].length === 0) && (
                <div className="px-4 py-8 text-center text-sm text-muted">아직 항목이 없습니다.</div>
              )}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}

function BriefItem({ item }: { item: KnowledgeItem }) {
  return (
    <div className="px-4 py-3">
      <div className="line-clamp-1 text-sm font-medium">{item.title}</div>
      <div className="mt-1 line-clamp-2 text-xs leading-relaxed text-muted">
        {item.description || item.evidence || "설명 없음"}
      </div>
      <div className="mt-2 flex items-center gap-2 text-[10px] text-muted">
        <span>P{item.priority ?? 3}</span>
        {item.status && <span>{item.status}</span>}
        {item.document_id && <span>Doc #{item.document_id}</span>}
      </div>
    </div>
  );
}
