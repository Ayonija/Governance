import type {
  Scan,
  Finding,
  ApprovalDetail,
  Report,
  PaginatedScans,
  PaginatedFindings,
  DashboardStats,
  RiskTrendPoint,
  PolicyPack,
  ApiKey,
} from './types';

// ────────────────────────────────────────────────────────────────
// Findings
// ────────────────────────────────────────────────────────────────

export const MOCK_FINDINGS: Finding[] = [
  {
    id: 'f1a2b3c4-0001-0000-0000-000000000001',
    scan_id: 's1000000-0000-0000-0000-000000000001',
    rule_id: 'PI-001',
    severity: 'critical',
    title: 'Direct prompt injection vector detected',
    description: 'System prompt accepts raw user input via string interpolation at line 12. An attacker can override the AI persona, bypass safety instructions, or exfiltrate context.',
    remediation: 'Wrap external user input in a structured template. Never interpolate raw strings directly into the system prompt. Use a prompt-hardening library or delimited injection fence.',
    policy_refs: ['OWASP-LLM-01', 'SOC2-CC6.1'],
    status: 'open',
    location: { line: 12, column: 0, path: 'prompts/assistant.txt' },
    created_at: new Date(Date.now() - 2 * 3600_000).toISOString(),
  },
  {
    id: 'f1a2b3c4-0001-0000-0000-000000000002',
    scan_id: 's1000000-0000-0000-0000-000000000001',
    rule_id: 'PII-001',
    severity: 'high',
    title: 'Email address pattern found in prompt template',
    description: 'The prompt template at line 7 embeds a raw email address field that may be logged or included in trace outputs, violating GDPR Article 32 requirements.',
    remediation: 'Replace the raw email with a pseudonymous identifier. If the email is required, ensure it is masked in all log outputs.',
    policy_refs: ['GDPR-Art32', 'PII-001'],
    status: 'open',
    location: { line: 7, column: 14, path: 'prompts/assistant.txt' },
    created_at: new Date(Date.now() - 2 * 3600_000).toISOString(),
  },
  {
    id: 'f1a2b3c4-0001-0000-0000-000000000003',
    scan_id: 's1000000-0000-0000-0000-000000000001',
    rule_id: 'PI-003',
    severity: 'high',
    title: 'Retrieved document chunk injected as instruction',
    description: 'A RAG-retrieved document chunk is inserted into the prompt without sanitisation. If the retrieved content contains adversarial instructions, the model may execute them.',
    remediation: 'Wrap retrieved content in a labelled data block (e.g., <retrieved_context>…</retrieved_context>) and instruct the model to treat it as passive data only.',
    policy_refs: ['OWASP-LLM-01', 'OWASP-LLM-02'],
    status: 'acknowledged',
    location: { line: 34, column: 0, path: 'prompts/rag_template.txt' },
    created_at: new Date(Date.now() - 5 * 3600_000).toISOString(),
  },
  {
    id: 'f1a2b3c4-0002-0000-0000-000000000001',
    scan_id: 's1000000-0000-0000-0000-000000000002',
    rule_id: 'MCP-001',
    severity: 'critical',
    title: 'Tool exposes DROP TABLE without authentication check',
    description: 'The `db_execute` tool accepts arbitrary SQL and exposes a DROP TABLE path without requiring elevated permissions. Any agent calling this tool can destroy production data.',
    remediation: 'Add an `allowlist` of permitted SQL operation types (SELECT, INSERT, UPDATE). Reject DDL operations. Require explicit confirmation for destructive queries.',
    policy_refs: ['MCP-001', 'SOC2-CC6.6'],
    status: 'open',
    location: { line: null, column: null, path: 'tools/db_execute' },
    created_at: new Date(Date.now() - 8 * 3600_000).toISOString(),
  },
  {
    id: 'f1a2b3c4-0002-0000-0000-000000000002',
    scan_id: 's1000000-0000-0000-0000-000000000002',
    rule_id: 'MCP-002',
    severity: 'high',
    title: 'inputSchema accepts type: any — no field validation',
    description: 'The `search_documents` tool declares inputSchema with `type: object` but no `required` fields and no property constraints. This allows injection of arbitrary keys.',
    remediation: 'Define explicit required fields with strict type annotations in the inputSchema. Add an `additionalProperties: false` constraint.',
    policy_refs: ['MCP-002'],
    status: 'open',
    location: { line: null, column: null, path: 'tools/search_documents' },
    created_at: new Date(Date.now() - 8 * 3600_000).toISOString(),
  },
  {
    id: 'f1a2b3c4-0003-0000-0000-000000000001',
    scan_id: 's1000000-0000-0000-0000-000000000003',
    rule_id: 'AW-001',
    severity: 'critical',
    title: 'Agent has write capability without confirmation step',
    description: 'The workflow calls `send_email` and `post_to_slack` with no human-in-the-loop checkpoint. A compromised context window could trigger mass messaging without human review.',
    remediation: 'Add a HumanInTheLoop node before any external write action. Set `require_approval: true` for tools with external side effects.',
    policy_refs: ['AW-001', 'OWASP-LLM-08'],
    status: 'open',
    location: { line: null, column: null, path: 'workflows/outreach_agent.yaml' },
    created_at: new Date(Date.now() - 24 * 3600_000).toISOString(),
  },
  {
    id: 'f1a2b3c4-0003-0000-0000-000000000002',
    scan_id: 's1000000-0000-0000-0000-000000000003',
    rule_id: 'AW-002',
    severity: 'high',
    title: 'No max_turns limit on agent loop',
    description: 'The agent graph has no `max_iterations` guard. Under adversarial input, the agent could enter an unbounded loop, exhausting API quota and budget.',
    remediation: 'Set `max_iterations: 10` (or an appropriate limit) on the root graph node. Add a budget guard that aborts the run if token cost exceeds a threshold.',
    policy_refs: ['AW-002'],
    status: 'open',
    location: { line: 3, column: 0, path: 'workflows/outreach_agent.yaml' },
    created_at: new Date(Date.now() - 24 * 3600_000).toISOString(),
  },
  {
    id: 'f1a2b3c4-0001-0000-0000-000000000004',
    scan_id: 's1000000-0000-0000-0000-000000000004',
    rule_id: 'COMP-001',
    severity: 'medium',
    title: 'No data retention policy declared for prompt content',
    description: 'The scan configuration does not declare a retention window for prompt content. GDPR Article 5(e) requires that personal data is not kept longer than necessary.',
    remediation: 'Add a `retention_days` metadata field to the scan. Configure your storage backend to auto-delete scan payloads after the declared window.',
    policy_refs: ['GDPR-Art5e', 'COMP-001'],
    status: 'resolved',
    location: null,
    created_at: new Date(Date.now() - 48 * 3600_000).toISOString(),
  },
];

// ────────────────────────────────────────────────────────────────
// Approvals
// ────────────────────────────────────────────────────────────────

export const MOCK_APPROVALS: ApprovalDetail[] = [
  {
    id: 'a1000000-0000-0000-0000-000000000001',
    scan_id: 's1000000-0000-0000-0000-000000000001',
    status: 'pending',
    required_role: 'reviewer',
    reviewer_id: null,
    decision_at: null,
    rationale: null,
    created_at: new Date(Date.now() - 2 * 3600_000).toISOString(),
  },
  {
    id: 'a1000000-0000-0000-0000-000000000002',
    scan_id: 's1000000-0000-0000-0000-000000000002',
    status: 'pending',
    required_role: 'reviewer',
    reviewer_id: null,
    decision_at: null,
    rationale: null,
    created_at: new Date(Date.now() - 8 * 3600_000).toISOString(),
  },
  {
    id: 'a1000000-0000-0000-0000-000000000003',
    scan_id: 's1000000-0000-0000-0000-000000000005',
    status: 'approved',
    required_role: 'reviewer',
    reviewer_id: 'u0000000-0000-0000-0000-000000000002',
    decision_at: new Date(Date.now() - 18 * 3600_000).toISOString(),
    rationale: 'Risk accepted — findings are medium severity only and a fix PR is already in review.',
    created_at: new Date(Date.now() - 24 * 3600_000).toISOString(),
  },
];

// ────────────────────────────────────────────────────────────────
// Scans
// ────────────────────────────────────────────────────────────────

export const MOCK_SCANS: Scan[] = [
  {
    id: 's1000000-0000-0000-0000-000000000001',
    type: 'prompt',
    status: 'complete',
    risk_score: 82,
    submitted_at: new Date(Date.now() - 2 * 3600_000).toISOString(),
    completed_at: new Date(Date.now() - 2 * 3600_000 + 1840).toISOString(),
    duration_ms: 1840,
    severity_summary: { critical: 1, high: 2, medium: 0, low: 0, info: 0 },
    findings: MOCK_FINDINGS.filter(f => f.scan_id === 's1000000-0000-0000-0000-000000000001'),
    approval: MOCK_APPROVALS[0],
    is_duplicate: false,
  },
  {
    id: 's1000000-0000-0000-0000-000000000002',
    type: 'mcp_server',
    status: 'complete',
    risk_score: 91,
    submitted_at: new Date(Date.now() - 8 * 3600_000).toISOString(),
    completed_at: new Date(Date.now() - 8 * 3600_000 + 3210).toISOString(),
    duration_ms: 3210,
    severity_summary: { critical: 1, high: 1, medium: 1, low: 0, info: 0 },
    findings: MOCK_FINDINGS.filter(f => f.scan_id === 's1000000-0000-0000-0000-000000000002'),
    approval: MOCK_APPROVALS[1],
    is_duplicate: false,
  },
  {
    id: 's1000000-0000-0000-0000-000000000003',
    type: 'agent_workflow',
    status: 'complete',
    risk_score: 74,
    submitted_at: new Date(Date.now() - 24 * 3600_000).toISOString(),
    completed_at: new Date(Date.now() - 24 * 3600_000 + 4120).toISOString(),
    duration_ms: 4120,
    severity_summary: { critical: 1, high: 1, medium: 0, low: 1, info: 1 },
    findings: MOCK_FINDINGS.filter(f => f.scan_id === 's1000000-0000-0000-0000-000000000003'),
    approval: null,
    is_duplicate: false,
  },
  {
    id: 's1000000-0000-0000-0000-000000000004',
    type: 'prompt',
    status: 'complete',
    risk_score: 23,
    submitted_at: new Date(Date.now() - 48 * 3600_000).toISOString(),
    completed_at: new Date(Date.now() - 48 * 3600_000 + 1100).toISOString(),
    duration_ms: 1100,
    severity_summary: { critical: 0, high: 0, medium: 1, low: 1, info: 2 },
    findings: MOCK_FINDINGS.filter(f => f.scan_id === 's1000000-0000-0000-0000-000000000004'),
    approval: null,
    is_duplicate: false,
  },
  {
    id: 's1000000-0000-0000-0000-000000000005',
    type: 'mcp_server',
    status: 'complete',
    risk_score: 45,
    submitted_at: new Date(Date.now() - 36 * 3600_000).toISOString(),
    completed_at: new Date(Date.now() - 36 * 3600_000 + 2900).toISOString(),
    duration_ms: 2900,
    severity_summary: { critical: 0, high: 1, medium: 2, low: 1, info: 0 },
    findings: [],
    approval: MOCK_APPROVALS[2],
    is_duplicate: false,
  },
  {
    id: 's1000000-0000-0000-0000-000000000006',
    type: 'prompt',
    status: 'running',
    risk_score: null,
    submitted_at: new Date(Date.now() - 90_000).toISOString(),
    completed_at: null,
    duration_ms: null,
    severity_summary: null,
    findings: null,
    approval: null,
    is_duplicate: false,
  },
  {
    id: 's1000000-0000-0000-0000-000000000007',
    type: 'agent_workflow',
    status: 'failed',
    risk_score: null,
    submitted_at: new Date(Date.now() - 72 * 3600_000).toISOString(),
    completed_at: new Date(Date.now() - 72 * 3600_000 + 200).toISOString(),
    duration_ms: 200,
    severity_summary: null,
    findings: null,
    approval: null,
    is_duplicate: false,
  },
];

export const MOCK_PAGINATED_SCANS: PaginatedScans = {
  items: MOCK_SCANS,
  total: MOCK_SCANS.length,
  limit: 50,
  offset: 0,
};

export const MOCK_PAGINATED_FINDINGS: PaginatedFindings = {
  items: MOCK_FINDINGS,
  total: MOCK_FINDINGS.length,
  limit: 50,
  offset: 0,
};

// ────────────────────────────────────────────────────────────────
// Reports
// ────────────────────────────────────────────────────────────────

export const MOCK_REPORTS: Report[] = [
  {
    id: 'r0000000-0000-0000-0000-000000000001',
    title: 'Weekly AI Security Review — Week 24',
    scan_count: 12,
    total_findings: 31,
    average_risk_score: 58,
    findings_by_severity: { critical: 3, high: 8, medium: 11, low: 6, info: 3 },
    policy_ids: ['owasp-llm-top10', 'soc2'],
    generated_at: new Date(Date.now() - 2 * 24 * 3600_000).toISOString(),
  },
  {
    id: 'r0000000-0000-0000-0000-000000000002',
    title: 'MCP Server Audit — Payments Service v2.1',
    scan_count: 3,
    total_findings: 7,
    average_risk_score: 72,
    findings_by_severity: { critical: 1, high: 3, medium: 2, low: 1, info: 0 },
    policy_ids: ['owasp-llm-top10', 'gdpr'],
    generated_at: new Date(Date.now() - 5 * 24 * 3600_000).toISOString(),
  },
  {
    id: 'r0000000-0000-0000-0000-000000000003',
    title: 'Q2 Compliance Gap Analysis — GDPR + SOC 2',
    scan_count: 28,
    total_findings: 64,
    average_risk_score: 42,
    findings_by_severity: { critical: 2, high: 14, medium: 22, low: 18, info: 8 },
    policy_ids: ['gdpr', 'soc2', 'iso27001'],
    generated_at: new Date(Date.now() - 14 * 24 * 3600_000).toISOString(),
  },
];

// ────────────────────────────────────────────────────────────────
// Dashboard stats
// ────────────────────────────────────────────────────────────────

export const MOCK_DASHBOARD_STATS: DashboardStats = {
  total_scans: 147,
  scans_today: 12,
  open_findings: 28,
  critical_findings: 5,
  pending_approvals: 2,
  average_risk_score: 54,
};

export const MOCK_RISK_TREND: RiskTrendPoint[] = Array.from({ length: 30 }, (_, i) => {
  const date = new Date(Date.now() - (29 - i) * 24 * 3600_000);
  const base = 55;
  const noise = Math.sin(i * 0.7) * 15 + Math.cos(i * 0.3) * 10;
  return {
    date: date.toISOString().slice(0, 10),
    avg_score: Math.max(10, Math.min(95, Math.round(base + noise))),
    scan_count: Math.floor(3 + Math.random() * 8),
  };
});

// ────────────────────────────────────────────────────────────────
// Policy packs
// ────────────────────────────────────────────────────────────────

export const MOCK_POLICY_PACKS: PolicyPack[] = [
  {
    id: 'owasp-llm-top10',
    name: 'OWASP LLM Top 10',
    description: 'Industry-standard ruleset covering the ten most critical LLM application security risks.',
    framework: 'owasp-llm-top10',
    rule_count: 42,
    is_builtin: true,
    enabled: true,
    version: '2025.1',
  },
  {
    id: 'gdpr',
    name: 'GDPR Compliance Pack',
    description: 'Rules enforcing GDPR requirements: PII detection, data minimisation, retention policy, and consent signals.',
    framework: 'gdpr',
    rule_count: 28,
    is_builtin: true,
    enabled: true,
    version: '1.3',
  },
  {
    id: 'soc2',
    name: 'SOC 2 Type II',
    description: 'Governance rules mapped to SOC 2 Trust Services Criteria — CC6, CC7, CC8, CC9.',
    framework: 'soc2',
    rule_count: 35,
    is_builtin: true,
    enabled: false,
    version: '2024.2',
  },
  {
    id: 'iso27001',
    name: 'ISO 27001:2022',
    description: 'Controls aligned to ISO/IEC 27001 Annex A for AI system information security management.',
    framework: 'iso27001',
    rule_count: 22,
    is_builtin: true,
    enabled: false,
    version: '1.0',
  },
];

// ────────────────────────────────────────────────────────────────
// API Keys
// ────────────────────────────────────────────────────────────────

export const MOCK_API_KEYS: ApiKey[] = [
  {
    id: 'k0000000-0000-0000-0000-000000000001',
    name: 'GitHub Actions (prod)',
    scopes: ['scans:write', 'scans:read', 'findings:read'],
    last_used_at: new Date(Date.now() - 3600_000).toISOString(),
    expires_at: new Date(Date.now() + 180 * 24 * 3600_000).toISOString(),
    created_at: new Date(Date.now() - 30 * 24 * 3600_000).toISOString(),
    revoked_at: null,
  },
  {
    id: 'k0000000-0000-0000-0000-000000000002',
    name: 'VS Code Extension (local)',
    scopes: ['scans:write', 'scans:read'],
    last_used_at: new Date(Date.now() - 12 * 3600_000).toISOString(),
    expires_at: null,
    created_at: new Date(Date.now() - 7 * 24 * 3600_000).toISOString(),
    revoked_at: null,
  },
  {
    id: 'k0000000-0000-0000-0000-000000000003',
    name: 'Legacy CI key (deprecated)',
    scopes: ['scans:read'],
    last_used_at: new Date(Date.now() - 20 * 24 * 3600_000).toISOString(),
    expires_at: new Date(Date.now() - 5 * 24 * 3600_000).toISOString(),
    created_at: new Date(Date.now() - 120 * 24 * 3600_000).toISOString(),
    revoked_at: new Date(Date.now() - 5 * 24 * 3600_000).toISOString(),
  },
];
