import type {
  Category,
  DocumentSummary,
  GenerateResult,
  IngestionFile,
  IngestionStep,
  LinkSuggestion,
  NoteDetail,
  NoteSummary,
  KnowledgeMap,
  KnowledgeItem,
  Briefing,
  DailyReview,
  KnowledgeGraph,
  Project,
  ProjectDetail,
  Skill,
  SourceCard,
  Stats,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8077";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`${res.status} ${path}`);
  return res.json();
}

export const api = {
  stats: () => get<Stats>("/api/stats"),
  documents: (params: { search?: string; category?: string } = {}) => {
    const q = new URLSearchParams();
    if (params.search) q.set("search", params.search);
    if (params.category) q.set("category", params.category);
    return get<DocumentSummary[]>(`/api/documents?${q.toString()}`);
  },
  document: (id: number) =>
    get<{ document: DocumentSummary; chunks: { chunk_id: number; index: number; text: string }[] }>(
      `/api/documents/${id}`,
    ),
  categories: () => get<Category[]>("/api/categories"),
  knowledgeMap: () => get<KnowledgeMap>("/api/knowledge-map"),
  documentContent: (id: number) =>
    get<{ kind: "text" | "binary"; name: string; ext: string; content?: string }>(
      `/api/documents/${id}/content`,
    ),
  downloadUrl: (id: number) => `${API_BASE}/api/documents/${id}/download`,
  rawUrl: (id: number) => `${API_BASE}/api/documents/${id}/raw`,
  files: (params: { status?: string; category?: string } = {}) => {
    const q = new URLSearchParams();
    if (params.status) q.set("status", params.status);
    if (params.category) q.set("category", params.category);
    return get<IngestionFile[]>(`/api/ingestion/files?${q.toString()}`);
  },
  file: (id: number) =>
    get<{ file: IngestionFile; steps: IngestionStep[] }>(`/api/ingestion/files/${id}`),
  projects: () => get<Project[]>("/api/projects"),
  project: (id: number) => get<ProjectDetail>(`/api/projects/${id}`),
  createProject: async (payload: { name: string; customer?: string; description?: string }) => {
    const res = await fetch(`${API_BASE}/api/projects`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{ project_id: number; folder_name: string }>;
  },
  ingestText: async (payload: { title?: string; text: string; project_id?: number }) => {
    const res = await fetch(`${API_BASE}/api/ingestion/text`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{ status: string; file_name: string }>;
  },
  retry: async (id: number) => {
    const res = await fetch(`${API_BASE}/api/ingestion/files/${id}/retry`, {
      method: "POST",
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },
  skills: () => get<Skill[]>("/api/skills"),
  generateSkill: async (id: string, params: Record<string, string>) => {
    const res = await fetch(`${API_BASE}/api/skills/${id}/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(params),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<GenerateResult>;
  },
  renderSkill: async (id: string, payload: GenerateResult) => {
    const res = await fetch(`${API_BASE}/api/skills/${id}/render`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.blob();
  },
  setCategoryActive: (id: number, active: boolean) =>
    fetch(`${API_BASE}/api/categories/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_active: active }),
    }),
  notes: (params: { search?: string; project_id?: number; status?: "active" | "deleted" } = {}) => {
    const q = new URLSearchParams();
    if (params.search) q.set("search", params.search);
    if (params.project_id != null) q.set("project_id", String(params.project_id));
    if (params.status) q.set("status", params.status);
    return get<NoteSummary[]>(`/api/notes?${q.toString()}`);
  },
  note: (id: number) => get<NoteDetail>(`/api/notes/${id}`),
  createNote: async (payload: {
    title: string;
    body: string;
    summary?: string;
    keywords?: string[];
    project_id?: number;
    source_document_id?: number;
  }) => {
    const res = await fetch(`${API_BASE}/api/notes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{ note_id: number }>;
  },
  createNoteFromDocument: async (documentId: number) => {
    const res = await fetch(`${API_BASE}/api/notes/from-document/${documentId}`, {
      method: "POST",
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{ note_id: number }>;
  },
  createNoteFromChat: async (payload: {
    title?: string;
    question?: string;
    answer: string;
    sources?: SourceCard[];
    project_id?: number;
  }) => {
    const res = await fetch(`${API_BASE}/api/notes/from-chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{ note_id: number }>;
  },
  updateNote: async (id: number, payload: Partial<{
    title: string;
    body: string;
    summary: string;
    keywords: string[];
    project_id: number | null;
    source_document_id: number | null;
  }>) => {
    const res = await fetch(`${API_BASE}/api/notes/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{ status: string }>;
  },
  deleteNote: async (id: number) => {
    const res = await fetch(`${API_BASE}/api/notes/${id}`, { method: "DELETE" });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{ status: string }>;
  },
  restoreNote: async (id: number) => {
    const res = await fetch(`${API_BASE}/api/notes/${id}/restore`, { method: "POST" });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{ status: string }>;
  },
  permanentlyDeleteNote: async (id: number) => {
    const res = await fetch(`${API_BASE}/api/notes/${id}/permanent`, { method: "DELETE" });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{ status: string }>;
  },
  linkSuggestions: (noteId: number) =>
    get<LinkSuggestion[]>(`/api/notes/${noteId}/link-suggestions`),
  generateLinkSuggestions: async (noteId: number) => {
    const res = await fetch(`${API_BASE}/api/notes/${noteId}/link-suggestions/generate`, {
      method: "POST",
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<LinkSuggestion[]>;
  },
  acceptLinkSuggestion: async (suggestionId: number) => {
    const res = await fetch(`${API_BASE}/api/link-suggestions/${suggestionId}/accept`, {
      method: "POST",
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<LinkSuggestion>;
  },
  rejectLinkSuggestion: async (suggestionId: number) => {
    const res = await fetch(`${API_BASE}/api/link-suggestions/${suggestionId}/reject`, {
      method: "POST",
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<LinkSuggestion>;
  },
  createLink: async (payload: {
    from_type: string;
    from_id: number;
    to_type: string;
    to_id: number;
    relation?: string;
    weight?: number;
  }) => {
    const res = await fetch(`${API_BASE}/api/links`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{ link_id: number }>;
  },
  items: (params: { item_type?: string; status?: string; project_id?: number; limit?: number } = {}) => {
    const q = new URLSearchParams();
    if (params.item_type) q.set("item_type", params.item_type);
    if (params.status) q.set("status", params.status);
    if (params.project_id != null) q.set("project_id", String(params.project_id));
    if (params.limit != null) q.set("limit", String(params.limit));
    return get<KnowledgeItem[]>(`/api/items?${q.toString()}`);
  },
  briefing: (projectId?: number) => {
    const q = new URLSearchParams();
    if (projectId != null) q.set("project_id", String(projectId));
    return get<Briefing>(`/api/items/briefing?${q.toString()}`);
  },
  updateItem: async (id: number, payload: Partial<KnowledgeItem>) => {
    const res = await fetch(`${API_BASE}/api/items/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{ status: string }>;
  },
  dailyReview: () => get<DailyReview>("/api/review/daily"),
  knowledgeGraph: () => get<KnowledgeGraph>("/api/review/graph"),
};
