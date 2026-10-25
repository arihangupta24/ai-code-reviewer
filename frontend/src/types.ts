export type Severity = "critical" | "high" | "medium" | "low" | "info";
export interface Finding {
  id: string;
  title: string;
  severity: Severity;
  category: "security" | "bug" | "performance" | "quality";
  line: number;
  end_line: number | null;
  explanation: string;
  suggestion: string;
  rule: string;
  tool: string;
  confidence: string;
}
export interface ToolStatus {
  name: string;
  status: "completed" | "skipped" | "unavailable" | "error";
  detail: string;
  findings: number;
}
export interface Review {
  id: string;
  created_at: string;
  filename: string;
  language: string;
  code: string;
  origin: string;
  summary: string;
  findings: Finding[];
  checks: ToolStatus[];
  metrics: {
    lines: number;
    nonempty_lines: number;
    functions: number | null;
    max_complexity: number | null;
  };
  score: number | null;
  score_explanation: string;
  improved_code: string | null;
  improvement_source: string | null;
  change_explanation: string;
  duration_ms: number;
  content_hash: string;
}
export interface ReviewSummary {
  id: string;
  created_at: string;
  filename: string;
  language: string;
  score: number | null;
  finding_count: number;
  high_count: number;
  origin: string;
  content_hash: string;
}
export interface History {
  reviews: ReviewSummary[];
  total: number;
}
export interface ChatTurn {
  question: string;
  answer: string;
  created_at: string;
}
export interface Health {
  status: string;
  ai_provider: string;
  ai_model: string;
  database: string;
  tools: Record<string, boolean>;
  github_token_configured: boolean;
}
export interface Tree {
  repository: string;
  ref: string;
  files: { path: string; size: number }[];
  total: number;
  limited: boolean;
}
export interface PRResult {
  title: string;
  url: string;
  ref: string;
  reviews: Review[];
  skipped: { path: string; reason: string }[];
  limited: boolean;
  scope: string;
}
