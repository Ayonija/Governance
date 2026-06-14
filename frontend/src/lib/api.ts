import type {
  PaginatedScans,
  PaginatedFindings,
  Scan,
  Finding,
  Severity,
  ScanType,
  SeveritySummary,
  Report,
  SubmitScanRequest,
  GenerateReportRequest,
  ApprovalDecisionRequest,
  ApprovalDetail,
  AuthUser,
  LoginResponse,
} from './types';
import {
  MOCK_PAGINATED_SCANS,
  MOCK_PAGINATED_FINDINGS,
  MOCK_SCANS,
  MOCK_FINDINGS,
  MOCK_REPORTS,
  MOCK_APPROVALS,
  MOCK_DASHBOARD_STATS,
  MOCK_RISK_TREND,
  MOCK_POLICY_PACKS,
  MOCK_API_KEYS,
} from './mock-data';

const USE_MOCK = process.env.NEXT_PUBLIC_MOCK !== 'false';
const API_BASE = '/api/v1';
const TOKEN_KEY = 'gov_token';

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

// ────────────────────────────────────────────────────────────────
// Token storage
// ────────────────────────────────────────────────────────────────

export function getToken(): string | null {
  return typeof window !== 'undefined' ? localStorage.getItem(TOKEN_KEY) : null;
}

export function setToken(token: string): void {
  if (typeof window !== 'undefined') localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  if (typeof window !== 'undefined') localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getToken();
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options?.headers,
    },
  });
  if (!res.ok) {
    // An expired/invalid token on a protected call: drop it and bounce to login
    // so the user re-authenticates instead of staring at a broken page.
    if (res.status === 401 && typeof window !== 'undefined') {
      clearToken();
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    const text = await res.text().catch(() => res.statusText);
    throw new ApiError(res.status, text);
  }
  return res.json();
}

function delay(ms = 600) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

// ────────────────────────────────────────────────────────────────
// Auth
// ────────────────────────────────────────────────────────────────

export async function login(email: string, password: string): Promise<LoginResponse> {
  if (USE_MOCK) {
    await delay(400);
    const res: LoginResponse = {
      access_token: 'mock-token',
      token_type: 'bearer',
      expires_in: 900,
      user: { id: 'mock-user', email, role: 'owner', tenant_id: 'mock-tenant' },
    };
    setToken(res.access_token);
    return res;
  }
  // Deliberately bypasses request() so a 401 surfaces to the form as an
  // "invalid credentials" error rather than triggering a redirect to /login.
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    let message = res.statusText;
    try {
      const data = await res.json();
      if (data?.detail) message = data.detail;
    } catch {
      /* keep statusText */
    }
    throw new ApiError(res.status, message);
  }
  const data: LoginResponse = await res.json();
  setToken(data.access_token);
  return data;
}

export async function getMe(): Promise<AuthUser> {
  if (USE_MOCK) {
    await delay(150);
    return { id: 'mock-user', email: 'dev@local.test', role: 'owner', tenant_id: 'mock-tenant' };
  }
  return request<AuthUser>('/auth/me');
}

export function logout(): void {
  clearToken();
}

// ────────────────────────────────────────────────────────────────
// Scans
// ────────────────────────────────────────────────────────────────

export async function listScans(params?: {
  type?: string;
  status?: string;
  limit?: number;
  offset?: number;
}): Promise<PaginatedScans> {
  if (USE_MOCK) {
    await delay(300);
    const items = MOCK_SCANS.filter(s => {
      if (params?.type && s.type !== params.type) return false;
      if (params?.status && s.status !== params.status) return false;
      return true;
    });
    return { items, total: items.length, limit: params?.limit ?? 50, offset: params?.offset ?? 0 };
  }
  const qs = new URLSearchParams();
  if (params?.type) qs.set('type', params.type);
  if (params?.status) qs.set('status', params.status);
  if (params?.limit !== undefined) qs.set('limit', String(params.limit));
  if (params?.offset !== undefined) qs.set('offset', String(params.offset));
  return request<PaginatedScans>(`/scans?${qs}`);
}

export async function getScan(id: string): Promise<Scan> {
  if (USE_MOCK) {
    await delay(200);
    const scan = MOCK_SCANS.find(s => s.id === id);
    if (!scan) throw new ApiError(404, 'Scan not found');
    return scan;
  }
  return request<Scan>(`/scans/${id}`);
}

// Rule IDs to surface as findings for each scan type when running in mock mode.
const MOCK_FINDING_RULES_BY_TYPE: Record<ScanType, string[]> = {
  prompt: ['PI-001', 'PII-001', 'PI-003'],
  mcp_server: ['MCP-001', 'MCP-002'],
  agent_workflow: ['AW-001', 'AW-002'],
};

// Representative weight per severity, used to derive a plausible 0–100 risk score.
const SEVERITY_WEIGHT: Record<Severity, number> = {
  critical: 95,
  high: 78,
  medium: 55,
  low: 25,
  info: 5,
};

/**
 * Simulates a completed scan in mock mode. The real backend runs this work in a
 * queue worker and the client polls; without a backend we synthesise the result
 * here so the UI shows findings instead of spinning forever on "pending".
 */
function buildMockScanResult(body: SubmitScanRequest): Scan {
  const id = `s-${Date.now()}`;
  const now = new Date().toISOString();
  const ruleIds = MOCK_FINDING_RULES_BY_TYPE[body.type] ?? [];

  const findings: Finding[] = ruleIds
    .map(ruleId => MOCK_FINDINGS.find(f => f.rule_id === ruleId))
    .filter((f): f is Finding => Boolean(f))
    .map((f, i) => ({
      ...f,
      id: `${id}-f${i + 1}`,
      scan_id: id,
      status: 'open',
      created_at: now,
    }));

  const severity_summary: SeveritySummary = { critical: 0, high: 0, medium: 0, low: 0, info: 0 };
  for (const f of findings) severity_summary[f.severity] += 1;

  const risk_score = findings.length
    ? Math.min(100, Math.max(...findings.map(f => SEVERITY_WEIGHT[f.severity])))
    : 0;

  const needsApproval = severity_summary.critical > 0;
  const approval: ApprovalDetail | null = needsApproval
    ? {
        id: `a-${Date.now()}`,
        scan_id: id,
        status: 'pending',
        required_role: 'reviewer',
        reviewer_id: null,
        decision_at: null,
        rationale: null,
        created_at: now,
      }
    : null;

  return {
    id,
    type: body.type,
    status: 'complete',
    risk_score,
    submitted_at: now,
    completed_at: now,
    duration_ms: 900 + Math.floor(Math.random() * 1800),
    severity_summary,
    findings,
    approval,
    is_duplicate: false,
  };
}

export async function submitScan(body: SubmitScanRequest): Promise<Scan> {
  if (USE_MOCK) {
    // Simulate queue + worker analysis latency before the result is ready.
    await delay(1200);
    return buildMockScanResult(body);
  }
  return request<Scan>('/scans', { method: 'POST', body: JSON.stringify(body) });
}

// ────────────────────────────────────────────────────────────────
// Findings
// ────────────────────────────────────────────────────────────────

export async function listFindings(params?: {
  status?: string;
  limit?: number;
  offset?: number;
}): Promise<PaginatedFindings> {
  if (USE_MOCK) {
    await delay(300);
    return MOCK_PAGINATED_FINDINGS;
  }
  const qs = new URLSearchParams();
  if (params?.status) qs.set('status', params.status);
  if (params?.limit !== undefined) qs.set('limit', String(params.limit));
  if (params?.offset !== undefined) qs.set('offset', String(params.offset));
  return request<PaginatedFindings>(`/findings?${qs}`);
}

// ────────────────────────────────────────────────────────────────
// Approvals
// ────────────────────────────────────────────────────────────────

export async function approveApproval(
  id: string,
  body: ApprovalDecisionRequest,
): Promise<ApprovalDetail> {
  if (USE_MOCK) {
    await delay(400);
    const approval = MOCK_APPROVALS.find(a => a.id === id);
    if (!approval) throw new ApiError(404, 'Approval not found');
    return { ...approval, status: 'approved', decision_at: new Date().toISOString(), rationale: body.rationale ?? null };
  }
  return request<ApprovalDetail>(`/approvals/${id}/approve`, {
    method: 'POST',
    body: JSON.stringify(body),
  });
}

export async function rejectApproval(
  id: string,
  body: ApprovalDecisionRequest,
): Promise<ApprovalDetail> {
  if (USE_MOCK) {
    await delay(400);
    const approval = MOCK_APPROVALS.find(a => a.id === id);
    if (!approval) throw new ApiError(404, 'Approval not found');
    return { ...approval, status: 'rejected', decision_at: new Date().toISOString(), rationale: body.rationale ?? null };
  }
  return request<ApprovalDetail>(`/approvals/${id}/reject`, {
    method: 'POST',
    body: JSON.stringify(body),
  });
}

// ────────────────────────────────────────────────────────────────
// Reports
// ────────────────────────────────────────────────────────────────

export async function listReports(): Promise<Report[]> {
  if (USE_MOCK) {
    await delay(300);
    return MOCK_REPORTS;
  }
  return request<Report[]>('/reports');
}

export async function generateReport(body: GenerateReportRequest): Promise<Report> {
  if (USE_MOCK) {
    await delay(800);
    const newReport: Report = {
      id: `r-${Date.now()}`,
      title: body.title,
      scan_count: body.scan_ids.length,
      total_findings: 12,
      average_risk_score: 61,
      findings_by_severity: { critical: 1, high: 3, medium: 5, low: 2, info: 1 },
      policy_ids: body.policy_ids,
      generated_at: new Date().toISOString(),
    };
    return newReport;
  }
  return request<Report>('/reports', { method: 'POST', body: JSON.stringify(body) });
}

// ────────────────────────────────────────────────────────────────
// Dashboard (client-side aggregation in mock mode)
// ────────────────────────────────────────────────────────────────

export async function getDashboardStats() {
  if (USE_MOCK) {
    await delay(200);
    return MOCK_DASHBOARD_STATS;
  }
  // In production, aggregate from scans + findings endpoints
  const [scans, findings] = await Promise.all([
    listScans({ limit: 1 }),
    listFindings({ status: 'open', limit: 1 }),
  ]);
  return {
    total_scans: scans.total,
    scans_today: 0,
    open_findings: findings.total,
    critical_findings: 0,
    pending_approvals: 0,
    average_risk_score: 0,
  };
}

export async function getRiskTrend() {
  await delay(200);
  return MOCK_RISK_TREND;
}

// ────────────────────────────────────────────────────────────────
// Settings (mock only for now)
// ────────────────────────────────────────────────────────────────

export async function getPolicyPacks() {
  await delay(200);
  return MOCK_POLICY_PACKS;
}

export async function getApiKeys() {
  await delay(200);
  return MOCK_API_KEYS;
}
