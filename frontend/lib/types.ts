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

export interface KnowledgeItem {
  item_id: number;
  item_type: "FACT" | "DECISION" | "TASK" | "RISK" | string;
  title: string;
  description: string | null;
  status: string | null;
  priority: number | null;
  owner: string | null;
  due_date: string | null;
  project_id: number | null;
  document_id: number | null;
  note_id: number | null;
  evidence: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export type Briefing = Record<"FACT" | "DECISION" | "TASK" | "RISK", KnowledgeItem[]>;

export interface DailyReview {
  attention: {
    failed: number;
    unsorted: number;
    open_tasks: number;
    tracking_risks: number;
    wiki_notes: number;
  };
  recent_documents: {
    document_id: number;
    title: string | null;
    category: string | null;
    importance: number | null;
    created_at: string | null;
  }[];
  open_items: {
    item_id: number;
    item_type: string;
    title: string;
    status: string | null;
    priority: number | null;
    project_id: number | null;
    updated_at: string | null;
  }[];
  stale_categories: {
    category: string | null;
    doc_count: number;
    last_updated: string | null;
    days_since: number | null;
  }[];
}

export interface KnowledgeGraph {
  nodes: {
    id: string;
    label: string;
    kind: "note" | "document" | "project" | string;
    degree: number;
    isolated: boolean;
  }[];
  edges: {
    source: string;
    target: string;
    relation: string | null;
  }[];
}

export interface KnowledgeLink {
  link_id: number;
  from_type: string;
  from_id: number;
  from_title: string | null;
  to_type: string;
  to_id: number;
  to_title: string | null;
  relation: string | null;
  weight: number | null;
  created_at: string | null;
}

export interface LinkSuggestion {
  suggestion_id: number;
  from_type: string;
  from_id: number;
  from_title: string | null;
  to_type: string;
  to_id: number;
  to_title: string | null;
  suggested_relation: string | null;
  reason: string | null;
  evidence: string | null;
  confidence: number | null;
  status: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface NoteSummary {
  note_id: number;
  title: string;
  summary: string | null;
  keywords: string[];
  project_id: number | null;
  source_document_id: number | null;
  status: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface NoteDetail extends NoteSummary {
  body: string;
  outgoing_links: KnowledgeLink[];
  backlinks: KnowledgeLink[];
}

export interface ConversationSummary {
  conversation_id: number;
  title: string | null;
  project_id: number | null;
  category: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface ConversationTurn {
  turn_id: number;
  conversation_id: number;
  role: string;
  message: string;
  sources: SourceCard[];
  created_at: string | null;
}

export interface ConversationDetail extends ConversationSummary {
  turns: ConversationTurn[];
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
  briefing?: Briefing;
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
  options?: string[];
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
  font_color?: string | null;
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
  source_type: "document" | "note" | string;
  document_id: number | null;
  note_id: number | null;
  chunk_id: number | null;
  title: string | null;
  category: string | null;
  snippet: string;
  score: number;
  match_reason: string | null;
}
