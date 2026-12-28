export type Role = "Administrator" | "Analyst" | "Viewer" | string;

export interface User {
  id: number | string;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  created_at?: string;
}

export interface AuthResponse {
  user: User;
  access_token: string;
  refresh_token: string;
}

export interface Paginated<T> { items: T[]; total: number; }

export interface RiskFactor { factor: string; points: number; detail?: string; }
export interface RuleHit { rule: string; description: string; severity: string; }

export interface TrafficRecord {
  id: number | string;
  session_id?: number | string | null;
  row_index?: number;
  features: Record<string, number | string>;
  prediction: { label: string; confidence: number; engine?: string };
  anomaly: { is_anomaly: boolean; score: number; engine?: string; explanation?: string };
  rules: RuleHit[];
  risk: { score: number; level: string; factors: RiskFactor[] };
  created_at?: string;
}

export interface AnalysisSession {
  id: number | string;
  filename?: string;
  row_count?: number;
  columns?: string[];
  preview?: Record<string, unknown>[];
  status?: string;
  created_at?: string;
  summary?: {
    benign?: number; bot?: number; anomalies?: number;
    risk_distribution?: Record<string, number>;
  };
  [key: string]: unknown;
}

export interface SecurityEvent {
  id: number | string;
  timestamp?: string;
  created_at?: string;
  event_type: string;
  source?: string;
  severity: string;
  status: string;
  session_id?: number | string | null;
  investigation_id?: number | string | null;
  detail?: string | Record<string, unknown>;
}

export interface InvestigationNote {
  id: number | string;
  body: string;
  author?: string;
  created_at?: string;
}

export interface Investigation {
  id: number | string;
  title: string;
  description?: string;
  severity: string;
  status: string;
  session_id?: number | string | null;
  recommendations?: string;
  notes?: InvestigationNote[];
  linked_session?: AnalysisSession | null;
  session_summary?: Record<string, unknown> | null;
  created_at?: string;
  updated_at?: string;
}

export interface KnowledgeArticle {
  slug: string;
  title: string;
  category: string;
  summary?: string;
  body?: string;
  references?: { name: string; url: string }[];
}

export interface DashboardSummary {
  total_records: number;
  benign: number;
  bot: number;
  anomalies: number;
  risk_distribution: Record<string, number>;
  recent_events: SecurityEvent[];
  model_health: Record<string, unknown>;
  system_health: Record<string, unknown>;
  activity: { date: string; count: number }[];
  classification_distribution: { label: string; count: number }[];
  feature_importance: { feature: string; importance: number }[];
  recent_investigations: Investigation[];
  live?: LiveSummary;
}

export interface ModelInfo {
  version?: string;
  algorithm?: string;
  labels?: string[];
  features?: string[];
  metrics?: {
    accuracy?: number; precision?: number; recall?: number; f1?: number;
    confusion_matrix?: number[][];
  };
  feature_importance?: { feature: string; importance: number }[];
  dataset?: string | Record<string, unknown>;
  limitations?: string | string[];
  trained_at?: string;
  status?: string;
  [key: string]: unknown;
}

export interface ReportItem {
  id: number | string;
  title?: string;
  format?: string;
  session_id?: number | string | null;
  download_url?: string;
  created_at?: string;
  [key: string]: unknown;
}

export interface ChatResponse {
  answer: string;
  sources: { title: string; source?: string; url?: string }[];
  engine: "gemini" | "extractive-fallback" | string;
  disclaimer?: string;
}

export const FEATURES = [
  "Flow Duration", "Total Fwd Packets", "Total Backward Packets",
  "Total Length of Fwd Packets", "Total Length of Bwd Packets",
  "Flow Bytes/s", "Flow Packets/s", "Flow IAT Mean", "Fwd IAT Mean",
  "Bwd IAT Mean", "Packet Length Mean", "Packet Length Std",
  "SYN Flag Count", "ACK Flag Count", "PSH Flag Count", "RST Flag Count",
  "Average Packet Size", "Init_Win_bytes_forward", "Init_Win_bytes_backward",
  "Active Mean", "Idle Mean",
] as const;

export const DEFAULT_FEATURES: Record<string, number> = Object.fromEntries(
  FEATURES.map((f) => [f, 0]),
);

export interface LiveTrafficItem {
  id: number;
  timestamp: string;
  method: string;
  path: string;
  status_code: number;
  duration_ms: number;
  response_bytes: number;
  request_bytes: number;
  ip_truncated: string;
  user_agent_family: string;
  requests_last_60s: number;
  error_rate_60s: number;
  rules: RuleHit[];
  risk_score: number;
  risk_level: string;
  risk_factors: RiskFactor[];
  is_anomaly: boolean;
}

export interface LiveSummary {
  window_minutes: number;
  total_requests: number;
  requests_per_minute: number;
  requests_per_second?: number;
  total_bytes?: number;
  request_bytes?: number;
  response_bytes?: number;
  error_count: number;
  error_percent: number;
  avg_latency_ms: number;
  anomalies: number;
  threats_flagged?: number;
  flagged_ips?: number;
  flagged_sources?: { ip: string; count: number }[];
  risk_counts: Record<string, number>;
  signature_counts?: { signature: string; count: number }[];
  top_paths: { path: string; count: number }[];
  top_sources?: { ip: string; count: number }[];
  unique_clients: number;
  data_since?: string | null;
  retention_rows?: number;
  note: string;
}
export interface LiveBucket {
  time: string; label: string; inbound: number; clean: number;
  high_risk: number; errors: number; bytes: number;
}
export interface LiveTimeseries {
  window_minutes: number; bucket_minutes: number; buckets: LiveBucket[];
  data_since?: string | null; retention_rows?: number; note: string;
}
