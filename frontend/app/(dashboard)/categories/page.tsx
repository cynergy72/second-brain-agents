"use client";

import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { AlertTriangle, Clock, Layers, FileWarning, ArrowRight, Hash } from "lucide-react";
import { api } from "@/lib/api";
import type { KMCategory } from "@/lib/types";

function freshness(days: number | null): { label: string; color: string } {
  if (days === null) return { label: "비어 있음", color: "var(--slate)" };
  if (days <= 14) return { label: `${days}일 전`, color: "var(--ok)" };
  if (days <= 60) return { label: `${days}일 전`, color: "var(--warn)" };
  return { label: `${days}일 전`, color: "var(--err)" };
}

export default function KnowledgeMapPage() {
  const router = useRouter();
  const { data, isLoading } = useQuery({
    queryKey: ["knowledge-map"],
    queryFn: api.knowledgeMap,
    refetchInterval: 8000,
  });

  if (isLoading || !data) {
    return (
      <div className="mx-auto max-w-6xl space-y-4">
        <div className="grid grid-cols-3 gap-4">
          {[0, 1, 2].map((i) => <div key={i} className="skeleton h-20 rounded-xl" />)}
        </div>
        <div className="grid grid-cols-2 gap-4">
          {Array.from({ length: 4 }).map((_, i) => <div key={i} className="skeleton h-44 rounded-xl" />)}
        </div>
      </div>
    );
  }

  const active = data.categories.filter((c) => c.doc_count > 0 || !c.legacy);
  const hasAttention = data.attention.unsorted > 0 || data.attention.failed > 0;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      {/* totals */}
      <div className="grid grid-cols-3 gap-4">
        <Stat icon={<Layers size={16} />} label="문서" value={data.totals.documents} />
        <Stat icon={<Hash size={16} />} label="청크" value={data.totals.chunks} />
        <Stat icon={<Layers size={16} />} label="활성 카테고리" value={data.totals.categories} />
      </div>

      {/* attention */}
      {hasAttention && (
        <motion.div
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          className="card flex flex-wrap items-center gap-4 border-l-2 px-5 py-3.5"
          style={{ borderLeftColor: "var(--warn)" }}
        >
          <AlertTriangle size={17} style={{ color: "var(--warn)" }} />
          <span className="text-sm font-medium">정리할 거리</span>
          {data.attention.unsorted > 0 && (
            <button
              onClick={() => router.push("/documents?category=99_Unsorted")}
              className="flex items-center gap-1.5 rounded-lg bg-surface-2 px-3 py-1.5 text-xs hover:text-[var(--accent)]"
            >
              미분류 {data.attention.unsorted}건 재분류 <ArrowRight size={12} />
            </button>
          )}
          {data.attention.failed > 0 && (
            <button
              onClick={() => router.push("/failed")}
              className="flex items-center gap-1.5 rounded-lg bg-surface-2 px-3 py-1.5 text-xs hover:text-[var(--accent)]"
            >
              <FileWarning size={12} /> 실패 파일 {data.attention.failed}건
            </button>
          )}
        </motion.div>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[1fr_280px]">
        {/* category cards */}
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {active.map((c, i) => (
            <CategoryCard
              key={c.name}
              cat={c}
              index={i}
              onOpen={() => router.push(`/documents?category=${encodeURIComponent(c.name)}`)}
            />
          ))}
        </div>

        {/* recent activity */}
        <div className="space-y-3">
          <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-muted">
            <Clock size={13} /> 최근 활동
          </h3>
          <div className="card divide-y divide-border">
            {data.recent.map((r) => (
              <button
                key={r.document_id}
                onClick={() => router.push(`/documents?category=${encodeURIComponent(r.category ?? "")}`)}
                className="flex w-full flex-col gap-0.5 px-4 py-2.5 text-left transition-colors hover:bg-surface-2"
              >
                <span className="truncate text-xs font-medium">{r.title}</span>
                <span className="text-[10px] text-muted">{r.category}</span>
              </button>
            ))}
            {data.recent.length === 0 && (
              <div className="px-4 py-6 text-center text-xs text-muted">아직 문서가 없습니다.</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function Stat({ icon, label, value }: { icon: React.ReactNode; label: string; value: number }) {
  return (
    <div className="card flex items-center gap-3 px-5 py-4">
      <span className="grid h-9 w-9 place-items-center rounded-lg bg-[var(--accent-soft)] text-[var(--accent)]">
        {icon}
      </span>
      <div>
        <div className="text-2xl font-semibold tabular-nums">{value}</div>
        <div className="text-xs text-muted">{label}</div>
      </div>
    </div>
  );
}

function CategoryCard({ cat, index, onOpen }: { cat: KMCategory; index: number; onOpen: () => void }) {
  const fresh = freshness(cat.days_since);
  const cov = cat.coverage;
  const covPct = cov.total ? (cov.filled / cov.total) * 100 : 0;
  const gaps = cat.subcategories.filter((s) => s.empty);

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.03 }}
      className="card flex flex-col gap-3 p-4"
    >
      <div className="flex items-start justify-between">
        <button onClick={onOpen} className="group flex items-center gap-1.5 text-left">
          <h3 className="text-sm font-semibold group-hover:text-[var(--accent)]">{cat.name}</h3>
          <ArrowRight size={13} className="text-muted opacity-0 transition-opacity group-hover:opacity-100" />
        </button>
        <span className="rounded-md bg-surface-2 px-2 py-0.5 text-xs tabular-nums text-muted">
          {cat.doc_count} docs
        </span>
      </div>

      {/* meta row */}
      <div className="flex items-center gap-3 text-[11px]">
        <span className="flex items-center gap-1" style={{ color: fresh.color }}>
          <span className="h-1.5 w-1.5 rounded-full" style={{ background: fresh.color }} />
          {fresh.label}
        </span>
        {cat.avg_importance != null && (
          <span className="text-muted">중요도 {cat.avg_importance}</span>
        )}
        {cat.legacy && (
          <span className="rounded bg-surface-2 px-1.5 py-0.5 text-[10px] text-muted">legacy</span>
        )}
      </div>

      {/* coverage */}
      {cov.total > 0 && (
        <div>
          <div className="mb-1 flex items-center justify-between text-[11px] text-muted">
            <span>커버리지</span>
            <span>
              {cov.filled}/{cov.total} 서브카테고리
            </span>
          </div>
          <div className="h-1.5 overflow-hidden rounded-full bg-surface-2">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${covPct}%` }}
              transition={{ duration: 0.5 }}
              className="h-full rounded-full bg-[var(--accent)]"
            />
          </div>
        </div>
      )}

      {/* gaps */}
      {gaps.length > 0 && (
        <div className="flex flex-wrap items-center gap-1">
          <span className="text-[10px] text-muted">빈 곳:</span>
          {gaps.slice(0, 5).map((g) => (
            <span
              key={g.name}
              className="rounded border border-dashed border-border px-1.5 py-0.5 text-[10px] text-muted"
            >
              {g.name}
            </span>
          ))}
          {gaps.length > 5 && <span className="text-[10px] text-muted">+{gaps.length - 5}</span>}
        </div>
      )}

      {/* keywords */}
      {cat.top_keywords.length > 0 && (
        <div className="mt-auto flex flex-wrap gap-1">
          {cat.top_keywords.slice(0, 5).map(([w]) => (
            <span key={w} className="rounded bg-[var(--accent-soft)] px-1.5 py-0.5 text-[10px] text-[var(--accent)]">
              {w}
            </span>
          ))}
        </div>
      )}
    </motion.div>
  );
}
