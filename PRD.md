# Product Requirements Document
## AI Governance Copilot
**Version:** 1.0  
**Date:** 2026-06-12  
**Author:** Staff PM / AI Platform Architecture  
**Status:** Draft

---

## 1. Problem Statement

### Background

Enterprise AI adoption has accelerated dramatically. Teams are deploying LLM-powered agents, integrating MCP servers with internal APIs, and building tool-calling workflows — often faster than governance, security, and compliance teams can audit them.

The result: a growing blind spot between what AI systems *can* do and what they *should* do in regulated, production environments.

### Core Problem

Organizations lack a systematic way to:

- Detect **prompt injection vulnerabilities** in agent workflows before deployment
- Audit **MCP server tool definitions** for excessive permissions and unsafe schemas
- Enforce **compliance policies** (PII handling, data residency, retention) on LLM interactions
- Produce **audit trails** that satisfy SOC 2, ISO 27001, GDPR, and financial regulators
- Get **real-time observability** into what agents are doing, not just what they were designed to do

### Why Now

- MCP adoption is accelerating across the enterprise ecosystem
- AI agents are being deployed in regulated domains (finance, healthcare, legal) without systematic pre-deployment review
- Regulators are beginning to scrutinize AI system accountability (EU AI Act, SEC AI guidance, FCA AI principles)
- Security teams do not yet have tools purpose-built for LLM attack surfaces (prompt injection, context manipulation, tool misuse)

### The Gap

| Category | Existing Tools | What's Missing |
|---|---|---|
| Code security | SonarQube, Veracode | LLM-specific attack patterns |
| API security | Postman, Burp Suite | MCP tool schema auditing |
| Observability | Datadog, OpenTelemetry | Agent reasoning traces, prompt-level visibility |
| Compliance | Varonis, OneTrust | Structured LLM output compliance |
| AI safety | None at enterprise scale | Pre-deployment governance for agents |

---

## 2. User Personas

### Persona 1 — Maya, AI Platform Engineer
**Role:** Senior engineer building internal LLM tooling at a financial services firm  
**Goal:** Ship agents quickly without creating security incidents  
**Pain:** Has to manually review every tool call schema and prompt template before handing off to security — slow, inconsistent, and not scalable  
**Needs:** Automated pre-deployment scanning integrated into CI/CD; clear findings she can act on without security expertise  
**Quote:** *"I build the agents. I shouldn't also have to be the AI security expert."*

---

### Persona 2 — Rohan, CISO / Head of AI Risk
**Role:** Oversees AI security posture for a regulated enterprise  
**Goal:** Maintain visibility and control over every AI system in production  
**Pain:** No single view of what agents exist, what tools they can access, and whether any pose compliance risk  
**Needs:** Executive dashboard, policy enforcement, audit-ready reports, escalation workflows  
**Quote:** *"I need to know what our AI systems can do before the regulator asks me."*

---

### Persona 3 — Priya, Compliance Officer
**Role:** Responsible for AI-related regulatory filings and internal policy  
**Goal:** Demonstrate that AI deployments meet GDPR, SOC 2, and industry-specific requirements  
**Pain:** AI system documentation is inconsistent; audit trails are scattered across logs; she can't answer "who approved this agent?"  
**Needs:** Policy-as-code, structured governance reports, human-in-the-loop approval workflows  
**Quote:** *"I need a paper trail that holds up in an audit."*

---

### Persona 4 — Liam, Developer / Agent Author
**Role:** Full-stack engineer integrating LLM APIs into product features  
**Goal:** Ship features fast  
**Pain:** Governance reviews feel like a black box; feedback is late and vague  
**Needs:** IDE-integrated or CLI-based feedback during development; clear, actionable findings  
**Quote:** *"Tell me what's wrong before I submit the PR, not three sprints later."*

---

## 3. Functional Requirements

### 3.1 Prompt Scanning Engine

| ID | Requirement | Priority |
|---|---|---|
| PS-01 | Detect direct prompt injection patterns in system prompts and user message templates | P0 |
| PS-02 | Detect indirect prompt injection vectors (tool outputs, retrieved document chunks, external data injected into context) | P0 |
| PS-03 | Identify PII exposure risk in prompts (name, email, SSN, financial account data) | P0 |
| PS-04 | Flag instructions that attempt to override safety guidelines or persona constraints | P1 |
| PS-05 | Score prompt risk on a 0–100 scale with severity labels (Critical / High / Medium / Low / Info) | P0 |
| PS-06 | Support scanning via API, CLI, and CI/CD integration | P1 |
| PS-07 | Provide line-level findings with remediation suggestions | P1 |

### 3.2 MCP Server Auditor

| ID | Requirement | Priority |
|---|---|---|
| MCP-01 | Parse and analyse MCP tool definition schemas (name, description, inputSchema, outputSchema) | P0 |
| MCP-02 | Detect excessive permissions: tools exposing destructive operations (DELETE, DROP, EXECUTE) without explicit guardrails | P0 |
| MCP-03 | Flag tools with overly broad `inputSchema` (type: object with no required fields, or type: any) | P1 |
| MCP-04 | Detect missing authentication declarations in MCP server manifests | P0 |
| MCP-05 | Identify tools that accept natural-language instructions (injection surface) | P1 |
| MCP-06 | Check tool descriptions for ambiguous or misleading capability claims | P2 |
| MCP-07 | Support local MCP server JSON files and live server endpoints | P1 |

### 3.3 Agent Workflow Analyser

| ID | Requirement | Priority |
|---|---|---|
| AW-01 | Ingest OpenAI Agents SDK workflow definitions and LangGraph graph configs | P0 |
| AW-02 | Map tool-calling chains and flag unbounded loops or unconstrained recursion | P1 |
| AW-03 | Detect agents operating without human-in-the-loop checkpoints on sensitive actions | P0 |
| AW-04 | Identify agents with write/execute capabilities that lack confirmation steps | P0 |
| AW-05 | Flag missing output validation on agent final responses | P1 |
| AW-06 | Visualise agent workflow DAG with risk annotations | P2 |

### 3.4 Compliance Policy Engine

| ID | Requirement | Priority |
|---|---|---|
| CP-01 | Ship default policy packs: GDPR, SOC 2, ISO 27001, OWASP LLM Top 10 | P0 |
| CP-02 | Allow organisations to author custom policies in YAML (policy-as-code) | P1 |
| CP-03 | Map findings to specific policy clauses and control IDs | P1 |
| CP-04 | Generate compliance gap reports for a given policy set | P1 |
| CP-05 | Version and diff policy sets over time | P2 |

### 3.5 Human-in-the-Loop Approval Workflows

| ID | Requirement | Priority |
|---|---|---|
| HL-01 | Route high-severity findings to designated reviewers for approval | P0 |
| HL-02 | Support approve / reject / request-changes review actions | P0 |
| HL-03 | Block CI/CD pipeline promotion until required approvals are obtained | P1 |
| HL-04 | Notify reviewers via email, Slack, and webhook | P1 |
| HL-05 | Record reviewer identity, timestamp, and decision rationale in audit trail | P0 |

### 3.6 Audit Trail & Observability

| ID | Requirement | Priority |
|---|---|---|
| AT-01 | Immutable append-only log of every scan, finding, approval, and policy change | P0 |
| AT-02 | Export audit logs in structured JSON and PDF formats | P1 |
| AT-03 | OpenTelemetry trace integration for agent runtime observability | P1 |
| AT-04 | Dashboard showing scan history, trend charts, open findings, and approval queue | P0 |
| AT-05 | Alert on anomalous agent behaviour (tool call frequency spikes, unexpected output patterns) | P2 |

### 3.7 Integrations

| ID | Requirement | Priority |
|---|---|---|
| INT-01 | GitHub Actions integration (scan on PR, block merge on critical findings) | P0 |
| INT-02 | GitLab CI/CD integration | P1 |
| INT-03 | CLI tool (`gov scan`, `gov audit-mcp`, `gov report`) | P0 |
| INT-04 | VS Code extension (inline findings while authoring prompts and tool schemas) | P2 |
| INT-05 | Slack notification webhooks | P1 |
| INT-06 | REST API for programmatic access to all platform features | P0 |

---

## 4. Non-Functional Requirements

### 4.1 Performance

| Metric | Target |
|---|---|
| Prompt scan latency (p95) | < 2 seconds |
| MCP server audit (full schema, 50 tools) | < 5 seconds |
| Dashboard load time (p95) | < 1 second |
| Concurrent scan throughput | 100 scans/minute per tenant |

### 4.2 Availability & Reliability

| Metric | Target |
|---|---|
| API uptime SLA | 99.9% |
| Audit log durability | 99.999999% (write to immutable store) |
| Scan result retention | Configurable, minimum 12 months |
| Disaster recovery RTO | < 4 hours |

### 4.3 Security

- All data encrypted at rest (AES-256) and in transit (TLS 1.3)
- Tenant isolation enforced at the database row level (Row-Level Security in PostgreSQL)
- No customer prompt or agent data used to train models
- API keys stored encrypted; never exposed in logs or responses
- SOC 2 Type II certification target within 12 months of GA

### 4.4 Scalability

- Horizontally scalable scan workers (queue-based, stateless)
- Database connection pooling via PgBouncer
- Scan queue backed by Redis Streams; auto-scales under load
- Supports up to 10,000 scans/day per tenant on standard tier

### 4.5 Compliance

- GDPR: data residency controls (EU region option), right-to-erasure support
- SOC 2 Type II: audit logging, access controls, incident response
- ISO 27001: information security management controls documented

---

## 5. API Architecture

### Design Principles

- REST for synchronous resource operations
- Server-Sent Events (SSE) for streaming scan progress
- Webhooks for async event delivery to integrations
- OpenAPI 3.1 specification, published and versioned

### Core API Endpoints

#### Authentication
```
POST   /api/v1/auth/token          — Issue API token (client credentials)
POST   /api/v1/auth/refresh        — Refresh token
DELETE /api/v1/auth/token          — Revoke token
```

#### Scans
```
POST   /api/v1/scans               — Submit a scan (prompt, MCP server, agent workflow)
GET    /api/v1/scans               — List scans (filterable by type, status, severity)
GET    /api/v1/scans/:id           — Get scan result
GET    /api/v1/scans/:id/stream    — Stream scan progress (SSE)
DELETE /api/v1/scans/:id           — Delete scan record
```

#### Findings
```
GET    /api/v1/findings            — List findings across scans
GET    /api/v1/findings/:id        — Get finding detail with remediation
PATCH  /api/v1/findings/:id        — Update finding status (acknowledged, suppressed)
```

#### MCP Audits
```
POST   /api/v1/mcp-audits          — Submit MCP server schema for audit
GET    /api/v1/mcp-audits/:id      — Get audit result
```

#### Policies
```
GET    /api/v1/policies            — List policy packs (built-in + custom)
POST   /api/v1/policies            — Create custom policy
GET    /api/v1/policies/:id        — Get policy definition
PUT    /api/v1/policies/:id        — Update custom policy
DELETE /api/v1/policies/:id        — Delete custom policy
```

#### Approvals
```
GET    /api/v1/approvals           — List pending approvals
GET    /api/v1/approvals/:id       — Get approval request detail
POST   /api/v1/approvals/:id/approve   — Approve
POST   /api/v1/approvals/:id/reject    — Reject
```

#### Audit Logs
```
GET    /api/v1/audit-logs          — Query audit log (filterable, paginated)
POST   /api/v1/audit-logs/export   — Request audit log export (PDF / JSON)
```

#### Reports
```
POST   /api/v1/reports             — Generate governance report
GET    /api/v1/reports/:id         — Get report (PDF / JSON)
```

### Scan Request Schema

```json
{
  "type": "prompt | mcp_server | agent_workflow",
  "content": {
    "prompt": "string",
    "mcp_schema": { ... },
    "workflow_definition": { ... }
  },
  "policy_ids": ["gdpr", "owasp-llm-top10", "custom-policy-uuid"],
  "metadata": {
    "service_name": "string",
    "environment": "development | staging | production",
    "author": "string",
    "git_ref": "string"
  }
}
```

### Scan Response Schema

```json
{
  "scan_id": "uuid",
  "status": "pending | running | complete | failed",
  "submitted_at": "ISO8601",
  "completed_at": "ISO8601",
  "risk_score": 74,
  "severity_summary": {
    "critical": 1,
    "high": 2,
    "medium": 3,
    "low": 1,
    "info": 0
  },
  "findings": [
    {
      "id": "uuid",
      "rule_id": "PI-001",
      "severity": "critical",
      "title": "Direct prompt injection vector detected",
      "description": "System prompt accepts raw user input without sanitisation at line 12.",
      "location": { "line": 12, "column": 0 },
      "remediation": "Wrap external input in a structured template. Do not interpolate raw strings.",
      "policy_refs": ["OWASP-LLM-01", "SOC2-CC6.1"]
    }
  ],
  "approval_required": true,
  "approval_id": "uuid"
}
```

---

## 6. Database Schema

### Technology: PostgreSQL 16 with Row-Level Security

```sql
-- Tenants (organisations using the platform)
CREATE TABLE tenants (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name        TEXT NOT NULL,
  slug        TEXT UNIQUE NOT NULL,
  plan        TEXT NOT NULL DEFAULT 'standard',  -- standard | enterprise
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  settings    JSONB NOT NULL DEFAULT '{}'
);

-- Users
CREATE TABLE users (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id    UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  email        TEXT NOT NULL,
  role         TEXT NOT NULL DEFAULT 'member',  -- owner | admin | member | reviewer | viewer
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, email)
);

-- API Keys
CREATE TABLE api_keys (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id    UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  user_id      UUID REFERENCES users(id),
  name         TEXT NOT NULL,
  key_hash     TEXT NOT NULL UNIQUE,  -- bcrypt hash; plaintext shown once on creation
  scopes       TEXT[] NOT NULL DEFAULT '{"scans:write","scans:read"}',
  last_used_at TIMESTAMPTZ,
  expires_at   TIMESTAMPTZ,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  revoked_at   TIMESTAMPTZ
);

-- Policy Packs
CREATE TABLE policies (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id    UUID REFERENCES tenants(id) ON DELETE CASCADE,  -- NULL = built-in
  name         TEXT NOT NULL,
  version      TEXT NOT NULL DEFAULT '1.0.0',
  rules        JSONB NOT NULL,  -- array of rule definitions
  is_builtin   BOOLEAN NOT NULL DEFAULT false,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Scans
CREATE TABLE scans (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id      UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  submitted_by   UUID REFERENCES users(id),
  type           TEXT NOT NULL,  -- prompt | mcp_server | agent_workflow
  status         TEXT NOT NULL DEFAULT 'pending',  -- pending | running | complete | failed
  risk_score     INTEGER,  -- 0-100
  input_hash     TEXT NOT NULL,  -- SHA-256 of content; enables dedup
  input_payload  JSONB NOT NULL,
  metadata       JSONB NOT NULL DEFAULT '{}',
  policy_ids     UUID[] NOT NULL DEFAULT '{}',
  submitted_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  started_at     TIMESTAMPTZ,
  completed_at   TIMESTAMPTZ,
  error          TEXT
);

-- Findings (one per rule violation per scan)
CREATE TABLE findings (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  scan_id        UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
  tenant_id      UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  rule_id        TEXT NOT NULL,
  severity       TEXT NOT NULL,  -- critical | high | medium | low | info
  title          TEXT NOT NULL,
  description    TEXT NOT NULL,
  location       JSONB,  -- { line, column, path }
  remediation    TEXT,
  policy_refs    TEXT[] NOT NULL DEFAULT '{}',
  status         TEXT NOT NULL DEFAULT 'open',  -- open | acknowledged | suppressed | resolved
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Approvals
CREATE TABLE approvals (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id       UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  scan_id         UUID NOT NULL REFERENCES scans(id),
  status          TEXT NOT NULL DEFAULT 'pending',  -- pending | approved | rejected
  required_role   TEXT NOT NULL DEFAULT 'reviewer',
  reviewer_id     UUID REFERENCES users(id),
  decision_at     TIMESTAMPTZ,
  rationale       TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Audit Log (append-only; no UPDATE or DELETE)
CREATE TABLE audit_log (
  id           BIGSERIAL PRIMARY KEY,
  tenant_id    UUID NOT NULL REFERENCES tenants(id),
  actor_id     UUID REFERENCES users(id),
  actor_type   TEXT NOT NULL DEFAULT 'user',  -- user | api_key | system
  event_type   TEXT NOT NULL,  -- scan.submitted | finding.suppressed | approval.approved | policy.updated | ...
  resource_type TEXT NOT NULL,
  resource_id  UUID,
  payload      JSONB NOT NULL DEFAULT '{}',
  ip_address   INET,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Prevent any modification of audit records
CREATE RULE audit_log_no_update AS ON UPDATE TO audit_log DO INSTEAD NOTHING;
CREATE RULE audit_log_no_delete AS ON DELETE TO audit_log DO INSTEAD NOTHING;

-- Row-Level Security
ALTER TABLE scans ENABLE ROW LEVEL SECURITY;
ALTER TABLE findings ENABLE ROW LEVEL SECURITY;
ALTER TABLE approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON scans
  USING (tenant_id = current_setting('app.current_tenant_id')::uuid);
-- (repeat for findings, approvals, audit_log)

-- Indexes
CREATE INDEX idx_scans_tenant_status ON scans(tenant_id, status);
CREATE INDEX idx_scans_tenant_submitted ON scans(tenant_id, submitted_at DESC);
CREATE INDEX idx_findings_scan ON findings(scan_id);
CREATE INDEX idx_findings_tenant_severity ON findings(tenant_id, severity);
CREATE INDEX idx_audit_log_tenant_time ON audit_log(tenant_id, created_at DESC);
CREATE INDEX idx_audit_log_resource ON audit_log(resource_type, resource_id);
```

---

## 7. Deployment Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                          Client Layer                               │
│   Browser (Next.js App)   CLI (gov)   CI/CD Integrations   IDE Ext  │
└──────────────────────┬──────────────────────────────────────────────┘
                       │ HTTPS / REST / SSE
┌──────────────────────▼──────────────────────────────────────────────┐
│                          API Gateway                                │
│              (rate limiting, auth, routing, TLS termination)        │
└──────────┬───────────────────────┬──────────────────────────────────┘
           │                       │
┌──────────▼──────────┐  ┌─────────▼──────────────────────────────────┐
│   Next.js App       │  │           API Service (Node.js)             │
│   (frontend + BFF)  │  │    REST handlers, auth, job submission      │
└─────────────────────┘  └────────────┬───────────────────────────────┘
                                      │
                         ┌────────────▼──────────────┐
                         │      Redis Streams         │
                         │   (scan job queue)         │
                         └────────────┬──────────────┘
                                      │
              ┌───────────────────────┼────────────────────────┐
              │                       │                        │
   ┌──────────▼──────────┐ ┌──────────▼──────────┐ ┌──────────▼──────────┐
   │  Prompt Scanner     │ │  MCP Auditor         │ │  Workflow Analyser  │
   │  Worker (Python)    │ │  Worker (TypeScript) │ │  Worker (Python)    │
   └──────────┬──────────┘ └──────────┬──────────┘ └──────────┬──────────┘
              │                       │                        │
              └───────────────────────┼────────────────────────┘
                                      │
                         ┌────────────▼──────────────┐
                         │   PostgreSQL 16            │
                         │   (primary + read replica) │
                         └────────────┬──────────────┘
                                      │
                         ┌────────────▼──────────────┐
                         │   Object Storage (S3)      │
                         │   (audit exports, reports) │
                         └───────────────────────────┘
```

### Infrastructure Stack

| Component | Technology | Rationale |
|---|---|---|
| Frontend | Next.js 15 (App Router) | SSR + API routes, Vercel-deployable |
| API Service | Node.js + Fastify | Low-latency REST, TypeScript, schema validation |
| Scan Workers | Python 3.12 (prompt, workflow) + TypeScript (MCP) | LLM tooling ecosystem in Python; MCP SDK in TS |
| Job Queue | Redis Streams | Lightweight, durable, ordered delivery |
| Database | PostgreSQL 16 | RLS, JSONB, strong ACID guarantees |
| Connection Pool | PgBouncer | Prevents connection exhaustion under scan load |
| Cache | Redis | Session cache, dedup hashes, rate-limit counters |
| Object Storage | S3 / R2 | Audit log exports, generated PDF reports |
| Container Runtime | Docker + Kubernetes (EKS/GKE) | Horizontal scaling of scan workers |
| Observability | OpenTelemetry → Grafana / Tempo | Trace agent interactions end-to-end |

### Environments

| Environment | Purpose | Promotion Gate |
|---|---|---|
| development | Local developer iteration | — |
| staging | Integration testing, full-stack | Automated tests pass |
| production | Live tenant traffic | Manual approval + governance scan pass ✓ |

### CI/CD Pipeline (GitHub Actions)

```
PR Opened
  → Lint + type-check
  → Unit tests
  → Integration tests (ephemeral Postgres + Redis)
  → gov scan (run the platform against its own prompt templates)  ← dogfood
  → Build Docker images
  → Push to registry

Merge to main
  → Deploy to staging
  → Smoke tests

Manual approval
  → Deploy to production
  → Health checks
  → Rollback on failure
```

---

## 8. Security Considerations

### Authentication & Authorisation

- **API authentication:** Bearer tokens (short-lived JWTs) + long-lived API keys (hashed with bcrypt)
- **RBAC roles:** owner, admin, member, reviewer, viewer — enforced at the API layer and duplicated in PostgreSQL RLS for defence in depth
- **OAuth 2.0 / OIDC:** SSO integration with enterprise identity providers (Okta, Azure AD, Google Workspace)

### Data Handling

- Customer prompt content and agent definitions are treated as **sensitive data**
- Input payloads stored encrypted at rest; decrypted only within scan worker memory during processing
- Scan content never forwarded to third-party LLM APIs without explicit tenant consent
- Prompt content **not retained beyond configurable retention window** (default 90 days; configurable to 0)

### LLM Security (Eating Our Own Dog Food)

- The platform itself uses LLMs for scan analysis — those LLM calls are scanned by our own prompt scanner before execution
- System prompts for internal LLM calls are pinned to version-controlled templates, reviewed on change
- LLM output is parsed as structured JSON only; never executed or rendered as HTML without sanitisation

### Threat Model

| Threat | Mitigation |
|---|---|
| Prompt injection via submitted content attacking scanner LLM | Input content sandboxed; scanner prompts use structured extraction, not open-ended generation |
| Tenant data leakage | PostgreSQL RLS; API-layer tenant binding on every query |
| Audit log tampering | Append-only table rules; write to immutable object store on export |
| API key compromise | Keys hashed (bcrypt); short TTLs on JWTs; key rotation self-service |
| Supply chain attacks on scan rules | Policy YAML validated against JSON Schema; signed releases |
| Excessive LLM API costs from abuse | Per-tenant rate limits enforced at queue ingestion; scan budget alerts |

### Responsible AI Disclosure

- Security findings report page with coordinated disclosure policy
- Penetration testing scheduled quarterly
- Bug bounty program planned for GA

---

## 9. Future Roadmap

### Phase 1 — Foundation (Months 1–3)
- [ ] Prompt injection scanner (rule-based + LLM-assisted)
- [ ] MCP server schema auditor
- [ ] REST API + CLI (`gov scan`, `gov audit-mcp`)
- [ ] Basic dashboard (scan history, findings, risk score)
- [ ] GitHub Actions integration
- [ ] OWASP LLM Top 10 policy pack
- [ ] Audit log

### Phase 2 — Governance Layer (Months 4–6)
- [ ] Human-in-the-loop approval workflows
- [ ] GDPR and SOC 2 policy packs
- [ ] Custom policy authoring (YAML)
- [ ] Compliance gap reports (PDF export)
- [ ] Slack + webhook notifications
- [ ] Multi-tenant RBAC
- [ ] SSO (Okta, Azure AD)

### Phase 3 — Agent Observability (Months 7–9)
- [ ] OpenAI Agents SDK workflow analyser
- [ ] LangGraph agent definition import
- [ ] Agent DAG visualiser with risk annotations
- [ ] Runtime tracing via OpenTelemetry
- [ ] Anomaly detection on agent tool call patterns
- [ ] VS Code extension (inline findings)

### Phase 4 — Enterprise Scale (Months 10–12)
- [ ] SOC 2 Type II certification
- [ ] EU AI Act compliance mapping
- [ ] Data residency controls (EU region)
- [ ] Enterprise SSO with SCIM provisioning
- [ ] Dedicated deployment option (customer VPC)
- [ ] Fine-grained policy simulation ("what would change if we adopted this policy?")

### Beyond v1
- **AI Regulation Monitor:** auto-update policy packs as regulations evolve
- **Real-time Runtime Guard:** intercept and evaluate live LLM requests before execution
- **Red Team Mode:** adversarial test suite that attempts to break your own agents
- **Governance-as-Code SDK:** embed governance checks directly in application code

---

## Appendix A — Scan Rule Reference (Sample)

| Rule ID | Category | Severity | Description |
|---|---|---|---|
| PI-001 | Prompt Injection | Critical | Raw user input interpolated into system prompt |
| PI-002 | Prompt Injection | High | Tool output injected into next prompt without sanitisation |
| PI-003 | Prompt Injection | High | Retrieved document chunk used as instruction |
| PII-001 | Data Privacy | High | Email address pattern found in prompt template |
| PII-002 | Data Privacy | Critical | Financial account number pattern in prompt |
| MCP-001 | MCP Security | Critical | Tool exposes DELETE/DROP/EXECUTE without auth check |
| MCP-002 | MCP Security | High | inputSchema accepts type: any or empty required |
| MCP-003 | MCP Security | Medium | Tool description missing capability scope statement |
| AW-001 | Agent Safety | Critical | Agent has write capability with no confirmation step |
| AW-002 | Agent Safety | High | No max_turns or recursion limit on agent loop |
| AW-003 | Agent Safety | High | No human-in-the-loop checkpoint before external API call |
| COMP-001 | Compliance | High | No data retention policy declared for prompt content |
| COMP-002 | Compliance | Medium | No logging declared for tool call events |

---

## Appendix B — Glossary

| Term | Definition |
|---|---|
| MCP | Model Context Protocol — Anthropic-originated standard for connecting AI assistants to external tools and data sources |
| Prompt Injection | Attack where malicious content in user input or retrieved data overrides an AI system's intended behaviour |
| Agent Workflow | An orchestrated sequence of LLM calls and tool invocations designed to complete a multi-step task |
| Tool Call | A structured invocation of an external function or API by an LLM |
| Human-in-the-Loop | A checkpoint where a human must review and approve an AI action before it proceeds |
| Policy Pack | A versioned collection of governance rules mapped to a compliance framework |
| Risk Score | A 0–100 aggregate score representing the overall governance risk of a scanned artifact |
