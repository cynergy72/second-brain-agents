"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { Search, X, FolderTree, FileText, BookOpenText } from "lucide-react";
import { api } from "@/lib/api";
import { Chip, Importance } from "@/components/ui/Chip";
import { FileViewer } from "@/components/ui/FileViewer";
import { fmtTime } from "@/lib/utils";
import type { DocumentSummary } from "@/lib/types";

export default function DocumentsPage() {
  const [search, setSearch] = useState("");
  const [debounced, setDebounced] = useState("");
  const [category, setCategory] = useState<string | undefined>();
  const [openId, setOpenId] = useState<number | null>(null);

  // Deep-link: /documents?category=<name> (e.g. drill-down from Knowledge Map)
  useEffect(() => {
    const c = new URLSearchParams(window.location.search).get("category");
    if (c) setCategory(c);
  }, []);

  const { data: categories = [] } = useQuery({ queryKey: ["categories"], queryFn: api.categories });
  const { data: docs = [], isLoading } = useQuery({
    queryKey: ["documents", debounced, category],
    queryFn: () => api.documents({ search: debounced || undefined, category }),
  });

  // simple debounce
  function onSearch(v: string) {
    setSearch(v);
    clearTimeout((onSearch as any)._t);
    (onSearch as any)._t = setTimeout(() => setDebounced(v), 300);
  }

  return (
    <div className="mx-auto max-w-6xl">
      <div className="mb-5 flex flex-col gap-3">
        <div className="card flex items-center gap-2 px-3.5 py-2.5">
          <Search size={16} className="text-muted" />
          <input
            value={search}
            onChange={(e) => onSearch(e.target.value)}
            placeholder="제목·요약 검색…"
            className="flex-1 bg-transparent text-sm outline-none placeholder:text-muted"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
          <Chip active={!category} onClick={() => setCategory(undefined)}>
            전체
          </Chip>
          {categories.map((c) => (
            <Chip
              key={c.category_id}
              active={category === c.category_name}
              onClick={() => setCategory(c.category_name)}
            >
              {c.category_name} {c.document_count ? `· ${c.document_count}` : ""}
            </Chip>
          ))}
        </div>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="skeleton h-44 rounded-xl" />
          ))}
        </div>
      ) : docs.length === 0 ? (
        <div className="card px-5 py-16 text-center text-sm text-muted">검색 결과가 없습니다.</div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {docs.map((d) => (
            <DocCard key={d.document_id} doc={d} onClick={() => setOpenId(d.document_id)} />
          ))}
        </div>
      )}

      <AnimatePresence>
        {openId != null && <DetailDrawer id={openId} onClose={() => setOpenId(null)} />}
      </AnimatePresence>
    </div>
  );
}

function DocCard({ doc, onClick }: { doc: DocumentSummary; onClick: () => void }) {
  return (
    <motion.button
      layout
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ y: -3 }}
      onClick={onClick}
      className="card flex flex-col gap-3 p-4 text-left transition-shadow hover:shadow-lg"
    >
      <div className="flex items-start justify-between gap-2">
        <span className="rounded-md bg-[var(--accent-soft)] px-2 py-0.5 text-[11px] font-medium text-[var(--accent)]">
          {doc.category}
        </span>
        <Importance value={doc.importance} />
      </div>
      <h3 className="line-clamp-2 text-sm font-semibold leading-snug">{doc.title}</h3>
      <p className="line-clamp-2 text-xs leading-relaxed text-muted">{doc.summary}</p>
      <div className="mt-auto flex flex-wrap gap-1">
        {doc.keywords.slice(0, 4).map((k) => (
          <span key={k} className="rounded bg-surface-2 px-1.5 py-0.5 text-[10px] text-muted">
            {k}
          </span>
        ))}
      </div>
    </motion.button>
  );
}

function DetailDrawer({ id, onClose }: { id: number; onClose: () => void }) {
  const router = useRouter();
  const { data } = useQuery({ queryKey: ["document", id], queryFn: () => api.document(id) });
  const doc = data?.document;
  const [viewFile, setViewFile] = useState(false);
  const [savingNote, setSavingNote] = useState(false);

  async function saveAsWikiNote() {
    if (savingNote) return;
    setSavingNote(true);
    try {
      const res = await api.createNoteFromDocument(id);
      router.push(`/wiki?note=${res.note_id}`);
    } finally {
      setSavingNote(false);
    }
  }

  return (
    <>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        onClick={onClose}
        className="fixed inset-0 z-40 bg-black/50"
      />
      <motion.div
        initial={{ x: "100%" }}
        animate={{ x: 0 }}
        exit={{ x: "100%" }}
        transition={{ type: "spring", damping: 28, stiffness: 260 }}
        className="fixed right-0 top-0 z-50 flex h-full w-full max-w-lg flex-col border-l border-border bg-surface"
      >
        <div className="flex items-center justify-between border-b border-border px-5 py-4">
          <span className="text-sm font-medium text-muted">문서 상세</span>
          <div className="flex items-center gap-2">
            {doc && (
              <button
                onClick={saveAsWikiNote}
                disabled={savingNote}
                className="flex items-center gap-1.5 rounded-lg border border-border bg-surface-2 px-2.5 py-1.5 text-xs text-muted hover:text-[var(--accent)] disabled:opacity-40"
              >
                <BookOpenText size={13} /> {savingNote ? "저장 중" : "위키 노트"}
              </button>
            )}
            {doc?.stored_path && (
              <button
                onClick={() => setViewFile(true)}
                className="flex items-center gap-1.5 rounded-lg border border-border bg-surface-2 px-2.5 py-1.5 text-xs text-muted hover:text-[var(--accent)]"
              >
                <FileText size={13} /> 원본 보기
              </button>
            )}
            <button onClick={onClose} className="text-muted hover:text-fg">
              <X size={18} />
            </button>
          </div>
        </div>
        {!doc ? (
          <div className="space-y-3 p-5">
            <div className="skeleton h-6 w-2/3 rounded" />
            <div className="skeleton h-24 rounded" />
          </div>
        ) : (
          <div className="flex-1 space-y-5 overflow-y-auto p-5">
            <div>
              <div className="mb-2 flex items-center gap-2">
                <span className="rounded-md bg-[var(--accent-soft)] px-2 py-0.5 text-[11px] font-medium text-[var(--accent)]">
                  {doc.category} {doc.sub_category ? `· ${doc.sub_category}` : ""}
                </span>
                <Importance value={doc.importance} />
              </div>
              <h2 className="text-lg font-semibold leading-snug">{doc.title}</h2>
              <p className="mt-1 text-[11px] text-muted">
                {doc.document_type} · {doc.language} · {fmtTime(doc.created_at)} · {doc.chunk_count} chunks
              </p>
              {doc.stored_path && (
                <div className="mt-2 flex items-center gap-1.5 rounded-lg border border-border bg-surface-2 px-2.5 py-1.5">
                  <FolderTree size={12} className="shrink-0 text-[var(--accent)]" />
                  <code className="truncate text-[11px] text-muted" title={`library/${doc.stored_path}`}>
                    library/{doc.stored_path}
                  </code>
                </div>
              )}
            </div>
            <section>
              <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-muted">요약</h4>
              <p className="text-sm leading-relaxed">{doc.summary}</p>
            </section>
            {doc.keywords.length > 0 && (
              <Tags title="키워드" items={doc.keywords} />
            )}
            {doc.entities.length > 0 && <Tags title="엔티티" items={doc.entities} />}
            <section>
              <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-muted">청크</h4>
              <div className="space-y-2">
                {data?.chunks.map((c) => (
                  <div key={c.chunk_id} className="card px-3 py-2 text-xs leading-relaxed text-muted">
                    <span className="mr-2 text-[10px] text-[var(--accent)]">#{c.index}</span>
                    {c.text.slice(0, 280)}
                    {c.text.length > 280 ? "…" : ""}
                  </div>
                ))}
              </div>
            </section>
          </div>
        )}
      </motion.div>
      <AnimatePresence>
        {viewFile && (
          <FileViewer documentId={id} title={doc?.title} onClose={() => setViewFile(false)} />
        )}
      </AnimatePresence>
    </>
  );
}

function Tags({ title, items }: { title: string; items: string[] }) {
  return (
    <section>
      <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-muted">{title}</h4>
      <div className="flex flex-wrap gap-1.5">
        {items.map((k) => (
          <span key={k} className="rounded-md bg-surface-2 px-2 py-1 text-xs text-muted">
            {k}
          </span>
        ))}
      </div>
    </section>
  );
}
