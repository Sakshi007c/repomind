// TypeScript mirrors of the backend Pydantic schemas (app/schemas/*).

export interface User {
  id: string;
  email: string;
  display_name: string | null;
  created_at: string;
}

export interface AuthToken {
  access_token: string;
  token_type: string;
}

export type RepoStatus =
  | "queued"
  | "cloning"
  | "parsing"
  | "embedding"
  | "ready"
  | "failed";

export interface Repo {
  id: string;
  name: string;
  remote_url: string;
  default_branch: string;
  status: RepoStatus;
  progress: number;
  status_detail: string | null;
  error: string | null;
  file_count: number;
  symbol_count: number;
  chunk_count: number;
  last_indexed_sha: string | null;
  created_at: string;
  updated_at: string;
}

export type CitationStatus = "verified" | "unverified_source" | "hallucinated";

export interface Citation {
  path: string;
  start_line: number;
  end_line: number;
  status: CitationStatus;
  verified: boolean;
  symbol: string | null;
  snippet: string | null;
}

export interface Context {
  label: string;
  path: string;
  start_line: number;
  end_line: number;
  symbol: string | null;
  score: number;
}

export interface MemoryRef {
  id: string;
  title: string;
  anchor: string | null;
}

export interface Answer {
  question: string;
  answer: string;
  citations: Citation[];
  contexts: Context[];
  memories: MemoryRef[];
  verified_ratio: number;
  grounded: boolean;
  latency_ms: number;
  token_usage: number;
  llm_provider: string;
}

export interface QueryLog {
  id: string;
  question: string;
  answer: string;
  verified_ratio: number;
  latency_ms: number;
  source: string;
  created_at: string;
}

export type SymbolKind =
  | "function"
  | "method"
  | "class"
  | "interface"
  | "variable"
  | "module";

export interface SymbolSummary {
  id: string;
  name: string;
  qualified_name: string;
  kind: string;
  path: string;
  start_line: number;
  end_line: number;
  signature: string | null;
}

export interface SymbolDetail extends SymbolSummary {
  docstring: string | null;
  source: string | null;
}

export interface RelatedEdge {
  edge_type: string;
  direction: "outgoing" | "incoming";
  symbol: SymbolSummary;
}

export interface Memory {
  id: string;
  title: string;
  body: string;
  tags: string[];
  author_type: "human" | "agent";
  author_id: string | null;
  source: string;
  anchor_symbol_id: string | null;
  anchor_path: string | null;
  created_at: string;
  updated_at: string;
}

export interface MemoryHit extends Memory {
  score: number;
}

export interface ApiTokenRow {
  id: string;
  name: string;
  token_prefix: string;
  last_used_at: string | null;
  created_at: string;
}

export interface ApiTokenCreated extends ApiTokenRow {
  token: string;
}

export interface ApiErrorBody {
  error?: { code: string; message: string };
}
