"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { motion, AnimatePresence } from "framer-motion";
import { Briefcase, Plus, ArrowLeft, FolderInput, FileText, X } from "lucide-react";
import { api } from "@/lib/api";
import { FileViewer } from "@/components/ui/FileViewer";
import { fmtTime } from "@/lib/utils";
import type { Project } from "@/lib/types";

const STATUS_COLOR: Record<string, string> = {
  proposal: "var(--info)",
  active: "var(--ok)",
  on_hold: "var(--warn)",
  closed: "var(--slate)",
};

export default function ProjectsPage() {
  const [selected, setSelected] = useState<number | null>(null);
  if (selected != null) {
    return <Workspace id={selected} onBack={() => setSelected(null)} />;
  }
  return <ProjectList onOpen={setSelected} />;
}

function ProjectList({ onOpen }: { onOpen: (id: number) => void }) {
  const qc = useQueryClient();
  const [creating, setCreating] = useState(false);
  const { data: projects = [], isLoading } = useQuery({
    queryKey: ["projects"],
    queryFn: api.projects,
    refetchInterval: 6000,
  });

  return (
    <div className="mx-auto max-w-5xl space-y-5">
      <div className="flex items-center justify-between">
        <p className="text-sm text-muted">
          프로젝트별 폴더에 파일을 넣으면 자동 수집되어 해당 프로젝트로 정확히 귀속됩니다.
        </p>
        <button
          onClick={() => setCreating(true)}
          className="flex items-center gap-1.5 rounded-xl bg-[var(--accent)] px-3.5 py-2 text-sm font-medium text-white"
        >
          <Plus size={15} /> 새 프로젝트
        </button>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {[0, 1].map((i) => <div key={i} className="skeleton h-28 rounded-xl" />)}
        </div>
      ) : projects.length === 0 ? (
        <div className="card flex flex-col items-center gap-3 px-5 py-16 text-center">
          <span className="grid h-12 w-12 place-items-center rounded-2xl bg-[var(--accent-soft)]">
            <Briefcase size={20} className="text-[var(--accent)]" />
          </span>
          <p className="text-sm text-muted">아직 프로젝트가 없습니다. 새 프로젝트를 만들어 보세요.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {projects.map((p, i) => (
            <ProjectCard key={p.project_id} p={p} index={i} onClick={() => onOpen(p.project_id)} />
          ))}
        </div>
      )}

      <AnimatePresence>
        {creating && (
          <CreateDialog
            onClose={() => setCreating(false)}
            onCreated={(id) => {
              setCreating(false);
              qc.invalidateQueries({ queryKey: ["projects"] });
              onOpen(id);
            }}
          />
        )}
      </AnimatePresence>
    </div>
  );
}

function ProjectCard({ p, index, onClick }: { p: Project; index: number; onClick: () => void }) {
  const color = STATUS_COLOR[p.status] ?? "var(--slate)";
  return (
    <motion.button
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.03 }}
      whileHover={{ y: -3 }}
      onClick={onClick}
      className="card flex flex-col gap-2 p-4 text-left transition-shadow hover:shadow-lg"
    >
      <div className="flex items-start justify-between gap-2">
        <h3 className="text-sm font-semibold">{p.name}</h3>
        <span
          className="shrink-0 rounded-full px-2 py-0.5 text-[10px] font-medium"
          style={{ background: `color-mix(in srgb, ${color} 16%, transparent)`, color }}
        >
          {p.status}
        </span>
      </div>
      {p.customer && <span className="text-xs text-muted">{p.customer}</span>}
      {p.description && <p className="line-clamp-2 text-xs leading-relaxed text-muted">{p.description}</p>}
      <div className="mt-auto flex items-center gap-3 pt-1 text-[11px] text-muted">
        <span>{p.doc_count} docs</span>
        {p.last_activity && <span>· 최근 {fmtTime(p.last_activity)}</span>}
      </div>
    </motion.button>
  );
}

function CreateDialog({ onClose, onCreated }: { onClose: () => void; onCreated: (id: number) => void }) {
  const [name, setName] = useState("");
  const [customer, setCustomer] = useState("");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit() {
    if (!name.trim() || busy) return;
    setBusy(true);
    try {
      const res = await api.createProject({ name, customer: customer || undefined, description: description || undefined });
      onCreated(res.project_id);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
        onClick={onClose} className="fixed inset-0 z-40 bg-black/50" />
      <motion.div
        initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }}
        className="fixed left-1/2 top-1/2 z-50 w-full max-w-md -translate-x-1/2 -translate-y-1/2 card p-5"
      >
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-sm font-semibold">새 프로젝트</h3>
          <button onClick={onClose} className="text-muted hover:text-fg"><X size={17} /></button>
        </div>
        <div className="space-y-3">
          <input autoFocus value={name} onChange={(e) => setName(e.target.value)} placeholder="프로젝트 이름 *"
            className="w-full rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm outline-none placeholder:text-muted" />
          <input value={customer} onChange={(e) => setCustomer(e.target.value)} placeholder="고객 (선택)"
            className="w-full rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm outline-none placeholder:text-muted" />
          <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={3} placeholder="설명 (선택)"
            className="w-full resize-none rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm outline-none placeholder:text-muted" />
        </div>
        <div className="mt-4 flex justify-end">
          <button onClick={submit} disabled={busy || !name.trim()}
            className="rounded-xl bg-[var(--accent)] px-4 py-2 text-sm font-medium text-white disabled:opacity-50">
            {busy ? "생성 중…" : "만들기"}
          </button>
        </div>
      </motion.div>
    </>
  );
}

function Workspace({ id, onBack }: { id: number; onBack: () => void }) {
  const [viewing, setViewing] = useState<{ id: number; title: string | null } | null>(null);
  const { data } = useQuery({
    queryKey: ["project", id],
    queryFn: () => api.project(id),
    refetchInterval: 5000,
  });

  if (!data) {
    return <div className="mx-auto max-w-5xl"><div className="skeleton h-40 rounded-xl" /></div>;
  }
  const p = data.project;
  const color = STATUS_COLOR[p.status] ?? "var(--slate)";

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <button onClick={onBack} className="flex items-center gap-1.5 text-sm text-muted hover:text-fg">
        <ArrowLeft size={15} /> 프로젝트 목록
      </button>

      <div className="card space-y-3 p-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold">{p.name}</h2>
            {p.customer && <p className="text-sm text-muted">{p.customer}</p>}
          </div>
          <span className="rounded-full px-2.5 py-1 text-xs font-medium"
            style={{ background: `color-mix(in srgb, ${color} 16%, transparent)`, color }}>
            {p.status}
          </span>
        </div>
        {p.description && <p className="text-sm leading-relaxed text-muted">{p.description}</p>}
        <div className="flex items-center gap-2 rounded-lg border border-dashed border-border bg-surface-2 px-3 py-2 text-xs text-muted">
          <FolderInput size={13} className="text-[var(--accent)]" />
          이 폴더에 파일을 넣으면 자동 수집됩니다:
          <code className="text-fg">second-brain/projects/{p.folder_name}/</code>
        </div>
      </div>

      <div>
        <h3 className="mb-3 text-xs font-semibold uppercase tracking-wide text-muted">
          연결된 문서 · {data.document_count}건 (주제별)
        </h3>
        {data.documents_by_category.length === 0 ? (
          <div className="card px-5 py-12 text-center text-sm text-muted">
            아직 문서가 없습니다. 위 폴더에 파일을 넣거나 New Note에서 이 프로젝트를 선택하세요.
          </div>
        ) : (
          <div className="space-y-4">
            {data.documents_by_category.map((g) => (
              <div key={g.category}>
                <div className="mb-1.5 flex items-center gap-2">
                  <span className="rounded-md bg-[var(--accent-soft)] px-2 py-0.5 text-[11px] font-medium text-[var(--accent)]">
                    {g.category}
                  </span>
                  <span className="text-[11px] text-muted">{g.documents.length}건</span>
                </div>
                <div className="card divide-y divide-border">
                  {g.documents.map((d) => (
                    <button
                      key={d.document_id}
                      onClick={() => setViewing({ id: d.document_id, title: d.title })}
                      className="flex w-full items-center gap-3 px-4 py-2.5 text-left transition-colors hover:bg-surface-2"
                      title="원본 보기"
                    >
                      <FileText size={14} className="shrink-0 text-[var(--accent)]" />
                      <span className="min-w-0 flex-1 truncate text-sm">{d.title}</span>
                      <span className="shrink-0 text-[11px] text-muted">{d.sub_category}</span>
                      <span className="shrink-0 text-[11px] text-muted">{fmtTime(d.created_at)}</span>
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <AnimatePresence>
        {viewing && (
          <FileViewer documentId={viewing.id} title={viewing.title} onClose={() => setViewing(null)} />
        )}
      </AnimatePresence>
    </div>
  );
}
