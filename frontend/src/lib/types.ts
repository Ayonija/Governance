// ────────────────────────────────────────────────────────────────
// Domain enums
// ────────────────────────────────────────────────────────────────

export type ScanType = 'prompt' | 'mcp_server' | 'agent_workflow';
export type ScanStatus = 'pending' | 'running' | 'complete' | 'failed';
export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info';
export type FindingStatus = 'open' | 'acknowledged' | 'suppressed' | 'resolved';
export type ApprovalStatus = 'pending' | 'approved' | 'rejected';
export type PolicyFramework = 'owasp-llm-top10' | 'gdpr' | 'soc2' | 'iso27001';

// ────────────────────────────────────────────────────────────────
// API response shapes (mirror FastAPI Pydantic models)
// ────────────────────────────────────────────────────────────────

export interface SeveritySummary {
  critical: number;
  high: number;
  medium: number;
  low: number;
  info: number;
}

export interface FindingLocation {
  line: number | null;
  column: number | null;
  path: string | null;
}

export interface Finding {
  id: string;
  scan_id: string;
  rule_id: string;
  severity: Severity;
  title: string;
  description: string;
  remediation: string;
  policy_refs: string[];
  status: FindingStatus;
  location: FindingLocation | null;
  created_at: string;
}

export interface AuthUser {
  id: string;
  email: string;
  role: string;
  tenant_id: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: AuthUser;
}

export interface ApprovalDetail {
  id: string;
  scan_id: string;
  status: ApprovalStatus;
  required_role: string;
  reviewer_id: string | null;
  decision_at: string | null;
  rationale: string | null;
  created_at: string;
}

export interface Scan {
  id: string;
  type: ScanType;
  status: ScanStatus;
  risk_score: number | null;
  submitted_at: string;
  completed_at: string | null;
  duration_ms: number | null;
  severity_summary: SeveritySummary | null;
  findings: Finding[] | null;
  approval: ApprovalDetail | null;
  is_duplicate: boolean;
}

export interface PaginatedScans {
  items: Scan[];
  total: number;
  limit: number;
  offset: number;
}

export interface PaginatedFindings {
  items: Finding[];
  total: number;
  limit: number;
  offset: number;
}

export interface Report {
  id: string;
  title: string;
  scan_count: number;
  total_findings: number;
  average_risk_score: number;
  findings_by_severity: Record<Severity, number>;
  policy_ids: string[];
  generated_at: string;
}

// ────────────────────────────────────────────────────────────────
// Request payloads
// ────────────────────────────────────────────────────────────────

export interface ScanMetadata {
  service_name: string;
  environment: 'development' | 'staging' | 'production';
  author: string;
  git_ref: string;
}

export interface SubmitScanRequest {
  type: ScanType;
  content: Record<string, unknown>;
  policy_ids: string[];
  metadata: ScanMetadata;
}

export interface GenerateReportRequest {
  scan_ids: string[];
  title: string;
  policy_ids: string[];
}

export interface ApprovalDecisionRequest {
  rationale?: string;
}

// ────────────────────────────────────────────────────────────────
// Dashboard aggregations (computed client-side)
// ────────────────────────────────────────────────────────────────

export interface DashboardStats {
  total_scans: number;
  scans_today: number;
  open_findings: number;
  critical_findings: number;
  pending_approvals: number;
  average_risk_score: number;
}

export interface RiskTrendPoint {
  date: string;
  avg_score: number;
  scan_count: number;
}

// ────────────────────────────────────────────────────────────────
// Policy packs
// ────────────────────────────────────────────────────────────────

export interface PolicyPack {
  id: string;
  name: string;
  description: string;
  framework: PolicyFramework;
  rule_count: number;
  is_builtin: boolean;
  enabled: boolean;
  version: string;
}

// ────────────────────────────────────────────────────────────────
// API Keys
// ────────────────────────────────────────────────────────────────

export interface ApiKey {
  id: string;
  name: string;
  scopes: string[];
  last_used_at: string | null;
  expires_at: string | null;
  created_at: string;
  revoked_at: string | null;
  plaintext?: string; // only present immediately after creation
}
