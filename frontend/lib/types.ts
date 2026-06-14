export type IngestStatus =
  | "DETECTED"
  | "PROCESSING"
  | "COMPLETED"
  | "FAILED"
  | "DUPLICATED"
  | "SKIPPED";

export interface IngestionFile {
  file_id: number;
  original_file_name: string | null;
  file_extension: string | null;
  file_size_bytes: number | null;
  ingestion_status: IngestStatus | null;
  detected_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
  category: string | null;
  title: string | null;
}

export interface IngestionStep {
  step_name: string;
  step_status: string;
  log_message: string | null;
  created_at: string | null;
}

export interface DocumentSummary {
  document_id: number;
  file_id: number | null;
  title: string | null;
  category: string | null;
  sub_category: string | null;
  summary: string | null;
  keywords: string[];
  entities: string[];
  document_type: string | null;
  importance: number | null;
  language: string | null;
  status: string | null;
  chunk_count: number | null;
  stored_path: string | null;
  created_at: string | null;
}

export interface Category {
  category_id: number;
  category_name: string;
  parent_category_id: number | null;
  description: string | null;
  is_active: boolean;
  document_count: number | null;
}

export interface Stats {
  total_documents: number;
  total_chunks: number;
  today_ingested: number;
  processing: number;
  failed: number;
  completed: number;
}

export interface Project {
  project_id: number;
  name: string;
  customer: string | null;
  status: string;
  description: string | null;
  folder_name: string;
  color: string | null;
  updated_at: string | null;
  doc_count: number;
  last_activity: string | null;
}
export interface ProjectDoc {
  document_id: number;
  title: string | null;
  category: string | null;
  sub_category: string | null;
  document_type: string | null;
  importance: number | null;
  stored_path: string | null;
  created_at: string | null;
}
export interface ProjectDetail {
  project: Project;
  documents_by_category: { category: string; documents: ProjectDoc[] }[];
  document_count: number;
}

export interface KMSubcategory {
  name: string;
  count: number;
  empty: boolean;
}
export interface KMCategory {
  name: string;
  doc_count: number;
  last_updated: string | null;
  days_since: number | null;
  avg_importance: number | null;
  subcategories: KMSubcategory[];
  coverage: { filled: number; total: number };
  top_keywords: [string, number][];
  legacy?: boolean;
}
export interface KnowledgeMap {
  totals: { documents: number; chunks: number; categories: number };
  attention: { unsorted: number; failed: number };
  categories: KMCategory[];
  recent: { document_id: number; title: string | null; category: string | null; created_at: string | null }[];
}

export interface SkillParam {
  key: string;
  label: string;
  placeholder?: string;
  required?: boolean;
  multiline?: boolean;
}

export interface Skill {
  id: string;
  name: string;
  description: string;
  category: string | null;
  icon: string;
  params: SkillParam[];
  outputs: SkillOutput[];
}

export interface BomRow {
  pn: string;
  desc: string;
  highlight?: boolean;
  bold?: boolean;
}
export interface BomGroup {
  label: string;
  qty: string;
  bold?: boolean;
  rows: BomRow[];
}
export interface BomTable {
  type: "bom_table";
  title: string;
  columns: string[];
  groups: BomGroup[];
}
export interface MatrixConfig {
  title: string;
  tier: string;
  values: Record<string, string>;
  highlight: string[];
}
export interface Matrix {
  type: "matrix";
  title: string;
  axis_label: string;
  metrics: string[];
  configs: MatrixConfig[];
}
export interface GridCell {
  v: string;
  colspan?: number;
  rowspan?: number;
  align?: "left" | "center" | "right";
  bold?: boolean;
  fill?: string | null;
  wrap?: boolean;
}
export interface GridRow {
  cells: GridCell[];
}
export interface Grid {
  type: "grid";
  title: string;
  column_widths: number[];
  rows: GridRow[];
}
export type SkillOutput = BomTable | Matrix | Grid;

export interface GenerateResult {
  skill_id: string;
  title: string;
  outputs: SkillOutput[];
}

export interface SourceCard {
  document_id: number;
  chunk_id: number;
  title: string | null;
  category: string | null;
  snippet: string;
  score: number;
}
