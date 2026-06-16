"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Check,
  FileText,
  Link2,
  Plus,
  RotateCcw,
  Save,
  Search,
  Sparkles,
  Trash,
  Trash2,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import { fmtTime } from "@/lib/utils";
import type { KnowledgeLink, LinkSuggestion, NoteSummary } from "@/lib/types";

type NoteView = "active" | "deleted";

export default function WikiPage() {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [view, setView] = useState<NoteView>("active");
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [draftTitle, setDraftTitle] = useState("");
  const [draftBody, setDraftBody] = useState("");

  const { data: notes = [] } = useQuery({
    queryKey: ["notes", view, search],
    queryFn: () => api.notes({ search: search || undefined, status: view }),
  });
  const { data: selected } = useQuery({
    queryKey: ["note", selectedId],
    queryFn: () => api.note(selectedId!),
    enabled: selectedId != null,
  });
  const { data: suggestions = [] } = useQuery({
    queryKey: ["link-suggestions", selectedId],
    queryFn: () => api.linkSuggestions(selectedId!),
    enabled: selectedId != null,
  });

  useEffect(() => {
    const id = Number(new URLSearchParams(window.location.search).get("note"));
    if (Number.isFinite(id) && id > 0) setSelectedId(id);
  }, []);

  useEffect(() => {
    if (!selected) return;
    setDraftTitle(selected.title);
    setDraftBody(selected.body);
    if (selected.status === "deleted") setView("deleted");
  }, [selected]);

  const createMutation = useMutation({
    mutationFn: () => api.createNote({ title: "새 위키 노트", body: "내용을 입력하세요." }),
    onSuccess: async (res) => {
      await qc.invalidateQueries({ queryKey: ["notes"] });
      setView("active");
      setSelectedId(res.note_id);
    },
  });

  const updateMutation = useMutation({
    mutationFn: () => api.updateNote(selectedId!, { title: draftTitle, body: draftBody }),
    onSuccess: async () => {
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["notes"] }),
        qc.invalidateQueries({ queryKey: ["note", selectedId] }),
      ]);
    },
  });

  const moveToTrashMutation = useMutation({
    mutationFn: () => api.deleteNote(selectedId!),
    onSuccess: async () => {
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["notes"] }),
        qc.invalidateQueries({ queryKey: ["note", selectedId] }),
      ]);
      setSelectedId(null);
      setView("deleted");
    },
  });

  const restoreMutation = useMutation({
    mutationFn: () => api.restoreNote(selectedId!),
    onSuccess: async () => {
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["notes"] }),
        qc.invalidateQueries({ queryKey: ["note", selectedId] }),
      ]);
      setView("active");
    },
  });

  const permanentlyDeleteMutation = useMutation({
    mutationFn: () => api.permanentlyDeleteNote(selectedId!),
    onSuccess: async () => {
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["notes"] }),
        qc.removeQueries({ queryKey: ["note", selectedId] }),
      ]);
      setSelectedId(null);
    },
  });

  const generateSuggestionsMutation = useMutation({
    mutationFn: () => api.generateLinkSuggestions(selectedId!),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["link-suggestions", selectedId] });
    },
  });

  const acceptSuggestionMutation = useMutation({
    mutationFn: (suggestionId: number) => api.acceptLinkSuggestion(suggestionId),
    onSuccess: async () => {
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["link-suggestions", selectedId] }),
        qc.invalidateQueries({ queryKey: ["note", selectedId] }),
      ]);
    },
  });

  const rejectSuggestionMutation = useMutation({
    mutationFn: (suggestionId: number) => api.rejectLinkSuggestion(suggestionId),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["link-suggestions", selectedId] });
    },
  });

  const activeNote = selected ?? notes.find((n) => n.note_id === selectedId);
  const isDeleted = activeNote?.status === "deleted";
  const busy =
    updateMutation.isPending ||
    moveToTrashMutation.isPending ||
    restoreMutation.isPending ||
    permanentlyDeleteMutation.isPending ||
    generateSuggestionsMutation.isPending ||
    acceptSuggestionMutation.isPending ||
    rejectSuggestionMutation.isPending;

  function selectView(nextView: NoteView) {
    setView(nextView);
    setSelectedId(null);
  }

  function permanentlyDeleteSelected() {
    if (!selectedId) return;
    if (!window.confirm("이 위키 노트를 영구 삭제할까요? 이 작업은 되돌릴 수 없습니다.")) return;
    permanentlyDeleteMutation.mutate();
  }

  return (
    <div className="mx-auto grid h-full max-w-7xl gap-5 lg:grid-cols-[320px_1fr]">
      <aside className="flex min-h-0 flex-col">
        <div className="mb-3 grid grid-cols-2 rounded-lg border border-border bg-surface p-1 text-xs">
          <button
            onClick={() => selectView("active")}
            className={`flex items-center justify-center gap-1.5 rounded-md px-3 py-2 ${
              view === "active" ? "bg-[var(--accent-soft)] text-[var(--fg)]" : "text-muted"
            }`}
          >
            <FileText size={13} />
            활성
          </button>
          <button
            onClick={() => selectView("deleted")}
            className={`flex items-center justify-center gap-1.5 rounded-md px-3 py-2 ${
              view === "deleted" ? "bg-[var(--accent-soft)] text-[var(--fg)]" : "text-muted"
            }`}
          >
            <Trash size={13} />
            휴지통
          </button>
        </div>
        <div className="mb-3 flex items-center gap-2">
          <div className="card flex flex-1 items-center gap-2 px-3 py-2">
            <Search size={15} className="text-muted" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="위키 노트 검색"
              className="min-w-0 flex-1 bg-transparent text-sm outline-none placeholder:text-muted"
            />
          </div>
          <button
            onClick={() => createMutation.mutate()}
            disabled={createMutation.isPending}
            className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-[var(--accent)] text-white disabled:opacity-40"
            aria-label="새 위키 노트"
            title="새 위키 노트"
          >
            <Plus size={17} />
          </button>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto rounded-xl border border-border bg-surface/55">
          {notes.length === 0 ? (
            <div className="px-4 py-10 text-center text-sm text-muted">
              {view === "deleted" ? "휴지통이 비어 있습니다." : "아직 위키 노트가 없습니다."}
            </div>
          ) : (
            <div className="divide-y divide-border">
              {notes.map((note) => (
                <NoteRow
                  key={note.note_id}
                  note={note}
                  active={note.note_id === selectedId}
                  onClick={() => setSelectedId(note.note_id)}
                />
              ))}
            </div>
          )}
        </div>
      </aside>

      <main className="min-h-0">
        {selectedId == null ? (
          <div className="flex h-full items-center justify-center rounded-xl border border-dashed border-border text-sm text-muted">
            노트를 선택하거나 새 위키 노트를 만드세요.
          </div>
        ) : (
          <div className="flex h-full min-h-0 flex-col rounded-xl border border-border bg-surface">
            <div className="flex items-center justify-between gap-3 border-b border-border px-5 py-3">
              <div className="min-w-0">
                <div className="flex items-center gap-2 text-xs text-muted">
                  <FileText size={13} />
                  {isDeleted ? "휴지통 노트" : "위키 노트"}
                  {activeNote?.updated_at && <span>· {fmtTime(activeNote.updated_at)}</span>}
                </div>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                {isDeleted ? (
                  <>
                    <button
                      onClick={() => restoreMutation.mutate()}
                      disabled={busy}
                      className="flex items-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-xs font-medium disabled:opacity-40"
                      title="복구"
                    >
                      <RotateCcw size={13} />
                      복구
                    </button>
                    <button
                      onClick={permanentlyDeleteSelected}
                      disabled={busy}
                      className="flex items-center gap-1.5 rounded-lg border border-[color:var(--err)] px-3 py-1.5 text-xs font-medium text-[var(--err)] disabled:opacity-40"
                      title="영구 삭제"
                    >
                      <Trash2 size={13} />
                      영구 삭제
                    </button>
                  </>
                ) : (
                  <>
                    <button
                      onClick={() => moveToTrashMutation.mutate()}
                      disabled={busy}
                      className="grid h-8 w-8 place-items-center rounded-lg border border-border text-muted disabled:opacity-40"
                      aria-label="휴지통으로 이동"
                      title="휴지통으로 이동"
                    >
                      <Trash2 size={14} />
                    </button>
                    <button
                      onClick={() => updateMutation.mutate()}
                      disabled={!draftTitle.trim() || !draftBody.trim() || busy}
                      className="flex items-center gap-1.5 rounded-lg bg-[var(--accent)] px-3 py-1.5 text-xs font-medium text-white disabled:opacity-40"
                      title="저장"
                    >
                      <Save size={13} />
                      저장
                    </button>
                  </>
                )}
              </div>
            </div>

            <div className="min-h-0 flex-1 overflow-y-auto p-5">
              <input
                value={draftTitle}
                onChange={(e) => setDraftTitle(e.target.value)}
                readOnly={isDeleted}
                className="mb-4 w-full bg-transparent text-2xl font-semibold outline-none placeholder:text-muted"
                placeholder="노트 제목"
              />
              <textarea
                value={draftBody}
                onChange={(e) => setDraftBody(e.target.value)}
                readOnly={isDeleted}
                className="min-h-[52vh] w-full resize-none bg-transparent text-sm leading-7 outline-none placeholder:text-muted"
                placeholder="마크다운으로 지식을 정리하세요. [[노트명]] 백링크는 다음 단계에서 자동 연결됩니다."
              />
            </div>

            <div className="grid gap-3 border-t border-border p-4 md:grid-cols-2">
              {!isDeleted && (
                <LinkSuggestionPanel
                  suggestions={suggestions}
                  generating={generateSuggestionsMutation.isPending}
                  busy={busy}
                  error={generateSuggestionsMutation.error}
                  onGenerate={() => generateSuggestionsMutation.mutate()}
                  onAccept={(id) => acceptSuggestionMutation.mutate(id)}
                  onReject={(id) => rejectSuggestionMutation.mutate(id)}
                />
              )}
              <LinkPanel
                title="나가는 링크"
                links={selected?.outgoing_links ?? []}
                empty="아직 연결한 지식이 없습니다."
                labelFor={(link) => link.to_title || `${link.to_type} #${link.to_id}`}
              />
              <LinkPanel
                title="백링크"
                links={selected?.backlinks ?? []}
                empty="아직 이 노트를 참조하는 지식이 없습니다."
                labelFor={(link) => link.from_title || `${link.from_type} #${link.from_id}`}
              />
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function NoteRow({
  note,
  active,
  onClick,
}: {
  note: NoteSummary;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={`flex w-full flex-col gap-1 px-4 py-3 text-left transition-colors ${
        active ? "bg-[var(--accent-soft)]" : "hover:bg-surface-2"
      }`}
    >
      <span className="line-clamp-1 text-sm font-medium">{note.title}</span>
      <span className="line-clamp-2 text-xs leading-relaxed text-muted">
        {note.summary || "요약 없음"}
      </span>
      <span className="text-[10px] text-muted">{fmtTime(note.updated_at ?? note.created_at)}</span>
    </button>
  );
}

function LinkSuggestionPanel({
  suggestions,
  generating,
  busy,
  error,
  onGenerate,
  onAccept,
  onReject,
}: {
  suggestions: LinkSuggestion[];
  generating: boolean;
  busy: boolean;
  error: Error | null;
  onGenerate: () => void;
  onAccept: (id: number) => void;
  onReject: (id: number) => void;
}) {
  return (
    <div className="rounded-lg border border-border bg-surface-2 px-3 py-2.5 md:col-span-2">
      <div className="mb-2 flex items-center gap-2">
        <div className="flex items-center gap-1.5 text-xs font-medium">
          <Sparkles size={12} className="text-[var(--accent)]" />
          추천 연결
          <span className="text-muted">{suggestions.length}</span>
        </div>
        <button
          onClick={onGenerate}
          disabled={busy}
          className="ml-auto flex items-center gap-1.5 rounded-md border border-border bg-surface px-2.5 py-1 text-xs text-muted disabled:opacity-40"
          title="LLM으로 연결 후보 생성"
        >
          <Sparkles size={12} className={generating ? "animate-spin" : ""} />
          {generating ? "생성 중" : "생성"}
        </button>
      </div>
      {generating && (
        <div className="mb-2 rounded-md border border-border bg-surface px-3 py-2 text-xs text-muted">
          관련 문서와 위키 노트를 분석하는 중입니다. LLM 응답에 시간이 걸릴 수 있습니다.
        </div>
      )}
      {error && (
        <div className="mb-2 rounded-md border border-[color:var(--err)] bg-surface px-3 py-2 text-xs text-[var(--err)]">
          추천 생성 실패: {error.message}
        </div>
      )}
      {suggestions.length ? (
        <div className="grid gap-2">
          {suggestions.map((suggestion) => (
            <div
              key={suggestion.suggestion_id}
              className="grid gap-2 rounded-md border border-border bg-surface px-3 py-2 md:grid-cols-[1fr_auto]"
            >
              <div className="min-w-0">
                <div className="mb-1 flex flex-wrap items-center gap-1.5">
                  <span className="rounded border border-border px-1.5 py-0.5 text-[10px] text-muted">
                    {suggestion.to_type === "document" ? "문서" : "노트"}
                  </span>
                  <span className="line-clamp-1 text-xs font-medium">
                    {suggestion.to_title || `${suggestion.to_type} #${suggestion.to_id}`}
                  </span>
                  <span className="text-[10px] text-muted">
                    {suggestion.suggested_relation || "related"}
                    {suggestion.confidence != null
                      ? ` · ${Math.round(suggestion.confidence * 100)}%`
                      : ""}
                  </span>
                </div>
                <p className="line-clamp-2 text-xs leading-relaxed text-muted">
                  {suggestion.reason || "추천 사유 없음"}
                </p>
                {suggestion.evidence && (
                  <p className="mt-1 line-clamp-1 text-[10px] text-muted">
                    근거: {suggestion.evidence}
                  </p>
                )}
              </div>
              <div className="flex items-center gap-1.5 md:justify-end">
                <button
                  onClick={() => onAccept(suggestion.suggestion_id)}
                  disabled={busy}
                  className="grid h-7 w-7 place-items-center rounded-md border border-border text-[var(--ok)] disabled:opacity-40"
                  aria-label="추천 연결 승인"
                  title="승인"
                >
                  <Check size={13} />
                </button>
                <button
                  onClick={() => onReject(suggestion.suggestion_id)}
                  disabled={busy}
                  className="grid h-7 w-7 place-items-center rounded-md border border-border text-muted disabled:opacity-40"
                  aria-label="추천 연결 무시"
                  title="무시"
                >
                  <X size={13} />
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-xs text-muted">
          생성 버튼을 누르면 LLM이 관련 문서와 위키 노트를 찾아 승인 대기 후보로 제안합니다.
        </div>
      )}
    </div>
  );
}

function LinkPanel({
  title,
  links,
  empty,
  labelFor,
}: {
  title: string;
  links: KnowledgeLink[];
  empty: string;
  labelFor: (link: KnowledgeLink) => string;
}) {
  return (
    <div className="rounded-lg border border-border bg-surface-2 px-3 py-2.5">
      <div className="mb-1.5 flex items-center gap-1.5 text-xs font-medium">
        <Link2 size={12} className="text-[var(--accent)]" />
        {title}
        <span className="ml-auto text-muted">{links.length}</span>
      </div>
      {links.length ? (
        <div className="flex flex-wrap gap-1.5">
          {links.slice(0, 6).map((link) => (
            <span
              key={link.link_id}
              className="rounded-md border border-border bg-surface px-2 py-1 text-xs text-muted"
              title={`${link.relation ?? "related"} · ${link.from_type} #${link.from_id} → ${link.to_type} #${link.to_id}`}
            >
              {labelFor(link)}
            </span>
          ))}
          {links.length > 6 && <span className="text-xs text-muted">+{links.length - 6}</span>}
        </div>
      ) : (
        <div className="text-xs text-muted">{empty}</div>
      )}
    </div>
  );
}
