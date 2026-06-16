"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { BookOpenText, FileText, GitBranch, Network, Search, Briefcase } from "lucide-react";
import { api } from "@/lib/api";
import type { KnowledgeGraph } from "@/lib/types";

const KIND_META = {
  note: { label: "노트", icon: BookOpenText },
  document: { label: "문서", icon: FileText },
  project: { label: "프로젝트", icon: Briefcase },
};

export default function GraphPage() {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [kind, setKind] = useState<string>("all");
  const { data } = useQuery({ queryKey: ["knowledge-graph"], queryFn: api.knowledgeGraph });
  const graph = data ?? { nodes: [], edges: [] };

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return graph.nodes
      .filter((node) => kind === "all" || node.kind === kind)
      .filter((node) => !q || node.label.toLowerCase().includes(q))
      .sort((a, b) => b.degree - a.degree)
      .slice(0, 80);
  }, [graph.nodes, kind, query]);

  const visibleIds = new Set(filtered.map((node) => node.id));
  const visibleEdges = graph.edges.filter((edge) => visibleIds.has(edge.source) && visibleIds.has(edge.target));

  return (
    <div className="mx-auto grid h-full max-w-7xl gap-5 lg:grid-cols-[1fr_360px]">
      <main className="min-h-0 rounded-xl border border-border bg-surface">
        <div className="flex flex-wrap items-center gap-3 border-b border-border px-4 py-3">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <Network size={16} className="text-[var(--accent)]" />
            연결 그래프
          </div>
          <div className="ml-auto flex items-center gap-2 rounded-lg border border-border bg-surface-2 px-3 py-2">
            <Search size={14} className="text-muted" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="노드 검색"
              className="w-44 bg-transparent text-sm outline-none placeholder:text-muted"
            />
          </div>
          <select
            value={kind}
            onChange={(e) => setKind(e.target.value)}
            className="rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm outline-none"
          >
            <option value="all">전체</option>
            <option value="note">노트</option>
            <option value="document">문서</option>
            <option value="project">프로젝트</option>
          </select>
        </div>

        <div className="grid max-h-[calc(100vh-210px)] grid-cols-1 gap-3 overflow-y-auto p-4 sm:grid-cols-2 xl:grid-cols-3">
          {filtered.map((node) => (
            <NodeButton key={node.id} node={node} onOpen={() => openNode(router, node.id)} />
          ))}
          {filtered.length === 0 && (
            <div className="col-span-full py-16 text-center text-sm text-muted">표시할 노드가 없습니다.</div>
          )}
        </div>
      </main>

      <aside className="min-h-0 overflow-hidden rounded-xl border border-border bg-surface">
        <div className="flex items-center gap-2 border-b border-border px-4 py-3">
          <GitBranch size={15} className="text-[var(--accent)]" />
          <h3 className="text-sm font-semibold">보이는 연결</h3>
          <span className="ml-auto text-xs text-muted">{visibleEdges.length}</span>
        </div>
        <div className="max-h-[calc(100vh-210px)] divide-y divide-border overflow-y-auto">
          {visibleEdges.slice(0, 80).map((edge, i) => (
            <div key={`${edge.source}-${edge.target}-${i}`} className="px-4 py-3 text-xs">
              <div className="line-clamp-1 font-medium">{labelOf(graph, edge.source)}</div>
              <div className="my-1 text-muted">{edge.relation || "related"}</div>
              <div className="line-clamp-1 font-medium">{labelOf(graph, edge.target)}</div>
            </div>
          ))}
          {visibleEdges.length === 0 && (
            <div className="px-4 py-10 text-center text-sm text-muted">현재 필터에서 연결이 없습니다.</div>
          )}
        </div>
      </aside>
    </div>
  );
}

function NodeButton({
  node,
  onOpen,
}: {
  node: KnowledgeGraph["nodes"][number];
  onOpen: () => void;
}) {
  const meta = KIND_META[node.kind as keyof typeof KIND_META] ?? KIND_META.note;
  const Icon = meta.icon;
  return (
    <button
      onClick={onOpen}
      className="flex min-h-24 flex-col rounded-xl border border-border bg-surface-2 px-4 py-3 text-left transition-colors hover:border-[var(--accent)]"
    >
      <div className="mb-2 flex items-center gap-2 text-xs text-muted">
        <Icon size={14} className="text-[var(--accent)]" />
        {meta.label}
        {node.isolated && <span className="ml-auto rounded bg-surface px-1.5 py-0.5 text-[10px]">고립</span>}
      </div>
      <div className="line-clamp-2 text-sm font-medium leading-snug">{node.label}</div>
      <div className="mt-auto pt-3 text-xs text-muted">연결 {node.degree}</div>
    </button>
  );
}

function labelOf(graph: KnowledgeGraph, id: string) {
  return graph.nodes.find((node) => node.id === id)?.label ?? id;
}

function openNode(router: ReturnType<typeof useRouter>, id: string) {
  const [kind, rawId] = id.split(":");
  if (kind === "note") router.push(`/wiki?note=${rawId}`);
  else if (kind === "document") router.push("/documents");
  else if (kind === "project") router.push(`/projects`);
}
