import type {
  Category,
  DocumentSummary,
  GenerateResult,
  IngestionFile,
  IngestionStep,
  KnowledgeMap,
  Project,
  ProjectDetail,
  Skill,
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
};
