# AI Governance Copilot — Production Architecture
**Version:** 1.0 | **Date:** 2026-06-12 | **Author:** Principal AI Architect

---

## Table of Contents

1. [Architecture Principles](#1-architecture-principles)
2. [C4 Model — Level 1: System Context](#2-c4-level-1-system-context)
3. [C4 Model — Level 2: Container Diagram](#3-c4-level-2-container-diagram)
4. [C4 Model — Level 3: Component Diagrams](#4-c4-level-3-component-diagrams)
5. [Data Flow Diagrams](#5-data-flow-diagrams)
6. [Security Architecture & Boundaries](#6-security-architecture--boundaries)
7. [AWS Infrastructure Layout](#7-aws-infrastructure-layout)
8. [Observability Architecture](#8-observability-architecture)
9. [Scaling Strategy](#9-scaling-strategy)
10. [Technology Decision Log](#10-technology-decision-log)

---

## 1. Architecture Principles

| Principle | Implementation |
|---|---|
| **Defence in depth** | Security enforced at network, API, DB, and LLM layers independently |
| **Tenant isolation first** | Every query scoped by tenant; RLS at DB, middleware at API |
| **Async by default** | Scans are jobs, not HTTP responses; SSE delivers results |
| **Observable at every layer** | OTEL traces span from HTTP request through LLM call to DB write |
| **Eat your own dog food** | Platform scans its own prompts in CI before deploying |
| **Fail safe** | Scan worker crash returns error finding, never silently passes |
| **Immutable audit** | Audit records written to append-only table + S3; no UPDATE/DELETE path exists |

---

## 2. C4 Level 1 — System Context

```mermaid
C4Context
  title System Context — AI Governance Copilot

  Person(developer, "Developer / Agent Author", "Submits prompts, MCP schemas, agent workflows for scanning via CLI or IDE")
  Person(reviewer, "AI Risk Reviewer / CISO", "Reviews findings, approves or rejects deployments, views governance dashboard")
  Person(compliance, "Compliance Officer", "Generates audit reports, maps findings to regulatory frameworks")

  System(governance, "AI Governance Copilot", "Scans AI artifacts for prompt injection, MCP security issues, compliance violations, and agent safety risks. Produces findings, enforces approvals, and generates audit trails.")

  System_Ext(openai, "OpenAI Platform", "Responses API + Agents SDK — powers the scan analysis and structured finding extraction")
  System_Ext(github, "GitHub / GitLab", "Source control and CI/CD — triggers scans on pull requests")
  System_Ext(idp, "Identity Provider (Okta / Azure AD)", "SSO and SCIM provisioning for enterprise tenants")
  System_Ext(slack, "Slack", "Approval request notifications and finding alerts")
  System_Ext(s3audit, "AWS S3", "Immutable audit log archive and generated report storage")

  Rel(developer, governance, "Submits artifacts, views findings", "HTTPS / CLI")
  Rel(reviewer, governance, "Reviews and approves deployments", "HTTPS")
  Rel(compliance, governance, "Generates compliance reports", "HTTPS")

  Rel(governance, openai, "Sends sanitised scan payloads for analysis", "HTTPS / OpenAI SDK")
  Rel(governance, github, "Receives webhook on PR; posts findings as check run", "HTTPS / GitHub App")
  Rel(governance, idp, "Authenticates users; provisions accounts", "OIDC / SAML / SCIM")
  Rel(governance, slack, "Sends approval requests and alerts", "Slack Webhooks")
  Rel(governance, s3audit, "Archives immutable audit log", "AWS SDK")
```

---

## 3. C4 Level 2 — Container Diagram

```mermaid
C4Container
  title Container Diagram — AI Governance Copilot

  Person(user, "User", "Developer, Reviewer, or Compliance Officer")

  System_Boundary(governance, "AI Governance Copilot") {

    Container(webapp, "Web Application", "Next.js 15, TypeScript", "Dashboard, findings explorer, approval queue, report viewer. Runs on AWS ECS Fargate.")

    Container(api, "API Service", "FastAPI, Python 3.12", "REST API + SSE endpoints. Auth, tenant isolation, job dispatch, approval workflows. Runs on AWS ECS Fargate.")

    Container(scan_engine, "Scan Engine", "Python 3.12, OpenAI Agents SDK", "Stateless workers that execute scan jobs. Prompt scanner, MCP auditor, workflow analyser. Pulls from SQS. Auto-scales on queue depth.")

    Container(job_queue, "Job Queue", "AWS SQS (FIFO)", "Durable scan job queue with per-tenant message groups. Decouples API from scan workers.")

    Container(cache, "Cache / Session Store", "AWS ElastiCache (Redis 7)", "API token cache, dedup hashes, rate-limit counters, SSE state.")

    Container(db, "Relational Database", "AWS RDS PostgreSQL 16", "Scans, findings, approvals, policies, audit log. Multi-AZ. Row-Level Security enforced.")

    Container(storage, "Object Storage", "AWS S3", "Audit log archives (immutable), generated PDF reports, policy pack bundles.")

    Container(otel_collector, "Telemetry Collector", "AWS Distro for OpenTelemetry (ADOT)", "Receives OTEL traces/metrics/logs from all services. Ships to X-Ray, CloudWatch, and Grafana.")
  }

  System_Ext(openai, "OpenAI Platform", "GPT-4o via Responses API + Agents SDK")
  System_Ext(idp, "Identity Provider", "Okta / Azure AD")
  System_Ext(github, "GitHub", "Webhooks + Check Runs API")

  Rel(user, webapp, "Uses dashboard", "HTTPS (CloudFront → ALB)")
  Rel(user, api, "CLI and direct API calls", "HTTPS (ALB)")

  Rel(webapp, api, "API calls (BFF pattern)", "HTTPS")
  Rel(api, job_queue, "Enqueues scan jobs", "AWS SDK / SQS")
  Rel(api, cache, "Token validation, rate limits, SSE state", "Redis protocol")
  Rel(api, db, "Reads/writes scan records, findings, approvals", "TLS / pg driver")
  Rel(api, storage, "Requests report generation, audit export", "AWS SDK")
  Rel(api, idp, "Token introspection / OIDC callback", "HTTPS")

  Rel(scan_engine, job_queue, "Polls and processes scan jobs", "SQS long-poll")
  Rel(scan_engine, openai, "Sends sanitised content for analysis", "HTTPS / OpenAI SDK")
  Rel(scan_engine, db, "Writes findings and scan results", "TLS / pg driver")
  Rel(scan_engine, storage, "Reads large payloads by reference", "AWS SDK")

  Rel(webapp, otel_collector, "OTEL traces and web vitals", "OTLP/HTTP")
  Rel(api, otel_collector, "OTEL traces, metrics, structured logs", "OTLP/gRPC")
  Rel(scan_engine, otel_collector, "OTEL traces per scan job", "OTLP/gRPC")

  Rel(github, api, "PR webhook triggers scan", "HTTPS")
```

---

## 4. C4 Level 3 — Component Diagrams

### 4.1 API Service Components

```mermaid
C4Component
  title Component Diagram — API Service (FastAPI)

  Container_Boundary(api, "API Service") {

    Component(router_auth, "Auth Router", "FastAPI Router", "POST /auth/token, /auth/refresh, /auth/logout. Issues JWTs, validates OIDC tokens from IdP.")

    Component(router_scans, "Scans Router", "FastAPI Router", "POST /scans, GET /scans, GET /scans/:id, GET /scans/:id/stream (SSE). Validates input, dispatches jobs.")

    Component(router_mcp, "MCP Audit Router", "FastAPI Router", "POST /mcp-audits, GET /mcp-audits/:id. Accepts MCP server JSON schemas.")

    Component(router_approvals, "Approvals Router", "FastAPI Router", "GET /approvals, POST /approvals/:id/approve|reject. RBAC-gated.")

    Component(router_policies, "Policies Router", "FastAPI Router", "CRUD for policy packs. Validates YAML against JSON Schema.")

    Component(router_reports, "Reports Router", "FastAPI Router", "POST /reports, GET /reports/:id. Triggers async PDF generation.")

    Component(auth_middleware, "Auth Middleware", "FastAPI Middleware", "Validates Bearer JWT or API key on every request. Sets tenant context.")

    Component(tenant_middleware, "Tenant Context Middleware", "FastAPI Middleware", "Binds app.current_tenant_id on DB connection. Enforces RLS.")

    Component(rate_limiter, "Rate Limiter", "Redis + sliding window", "Per-tenant and per-key rate limiting. 429 on breach.")

    Component(job_dispatcher, "Job Dispatcher", "Service class", "Serialises scan payload, checks dedup hash, enqueues to SQS FIFO with MessageGroupId = tenant_id.")

    Component(sse_manager, "SSE Manager", "asyncio + Redis pub/sub", "Holds open SSE connections. Scan workers publish progress; manager streams to client.")

    Component(audit_writer, "Audit Writer", "Service class", "Appends every mutation event to audit_log table. Called as FastAPI background task — never blocks response.")

    Component(db_pool, "DB Connection Pool", "asyncpg + PgBouncer", "Async PostgreSQL connection pool. Sets session variable for RLS on acquire.")
  }

  Rel(router_scans, job_dispatcher, "Dispatches job")
  Rel(router_scans, sse_manager, "Subscribes client to scan progress")
  Rel(router_approvals, audit_writer, "Logs approval decisions")
  Rel(auth_middleware, router_auth, "Validates tokens")
  Rel(tenant_middleware, db_pool, "Sets tenant context on connection")
  Rel(job_dispatcher, rate_limiter, "Checks scan budget before enqueue")
  Rel(router_scans, audit_writer, "Logs scan submission")
```

### 4.2 Scan Engine Components

```mermaid
C4Component
  title Component Diagram — Scan Engine (OpenAI Agents SDK)

  Container_Boundary(engine, "Scan Engine") {

    Component(worker_main, "SQS Worker Loop", "Python asyncio", "Long-polls SQS. Deserialises job. Routes to appropriate scanner. On exception: writes error finding, dead-letters message after 3 retries.")

    Component(orchestrator, "Scan Orchestrator", "OpenAI Agents SDK — orchestrator agent", "Top-level agent that receives scan request, selects sub-agents based on scan type, aggregates findings into structured output.")

    Component(prompt_scanner, "Prompt Injection Scanner", "OpenAI Agents SDK — sub-agent", "Analyses system prompt and user message templates. Detects direct injection, indirect injection vectors (tool output, RAG chunks), PII patterns, instruction override attempts.")

    Component(mcp_auditor, "MCP Security Auditor", "OpenAI Agents SDK — sub-agent", "Parses MCP tool definitions. Checks permissions model, inputSchema breadth, description accuracy, auth declarations, destructive operation exposure.")

    Component(workflow_analyser, "Agent Workflow Analyser", "OpenAI Agents SDK — sub-agent", "Analyses OpenAI Agents SDK and LangGraph workflow definitions. Detects unbounded loops, missing HITL checkpoints, unconstrained tool access.")

    Component(policy_evaluator, "Policy Evaluator", "Rule engine (Python)", "Runs deterministic rule checks against scan content. Complements LLM analysis with fast, predictable pattern matching. No LLM call required.")

    Component(finding_builder, "Finding Builder", "Structured output parser", "Converts LLM JSON output to validated Finding objects. Enforces schema — rejects malformed LLM responses rather than passing them through.")

    Component(result_publisher, "Result Publisher", "Service class", "Writes findings to PostgreSQL. Publishes scan completion event to Redis pub/sub for SSE delivery. Enqueues approval if critical findings exist.")

    Component(otel_span, "OTEL Instrumentation", "opentelemetry-sdk", "Creates spans for each agent call, each tool invocation, and each LLM API call. Records token counts as span attributes.")
  }

  Rel(worker_main, orchestrator, "Invokes with scan payload")
  Rel(orchestrator, prompt_scanner, "Delegates prompt scans")
  Rel(orchestrator, mcp_auditor, "Delegates MCP audits")
  Rel(orchestrator, workflow_analyser, "Delegates workflow analysis")
  Rel(orchestrator, policy_evaluator, "Runs deterministic checks in parallel")
  Rel(orchestrator, finding_builder, "Passes raw LLM output for validation")
  Rel(finding_builder, result_publisher, "Passes validated findings")
  Rel(worker_main, otel_span, "Instruments all operations")
```

---

## 5. Data Flow Diagrams

### 5.1 Prompt Scan — End-to-End Flow

```mermaid
sequenceDiagram
  autonumber
  participant Dev as Developer (CLI)
  participant ALB as AWS ALB
  participant API as API Service (FastAPI)
  participant Redis as ElastiCache (Redis)
  participant SQS as AWS SQS FIFO
  participant DB as RDS PostgreSQL
  participant Worker as Scan Engine Worker
  participant OAI as OpenAI Responses API
  participant S3 as AWS S3

  Dev->>ALB: POST /api/v1/scans {type: prompt, content: ...}
  ALB->>API: Forward request (TLS terminated)

  API->>API: Auth middleware — validate Bearer JWT
  API->>API: Tenant middleware — bind tenant_id
  API->>Redis: Check rate limit (tenant scan budget)
  Redis-->>API: OK (budget available)

  API->>API: Hash input payload (SHA-256 dedup check)
  API->>DB: INSERT scan (status=pending) — returns scan_id
  API->>DB: Append to audit_log (scan.submitted)
  API->>SQS: SendMessage {scan_id, tenant_id, payload_ref} MessageGroupId=tenant_id

  API-->>Dev: 202 Accepted {scan_id, status: pending}

  Note over Dev,API: Client opens SSE stream
  Dev->>API: GET /api/v1/scans/{scan_id}/stream
  API->>Redis: Subscribe to channel scan:{scan_id}

  SQS->>Worker: ReceiveMessage (long poll)
  Worker->>Worker: Deserialise job, start OTEL span

  Worker->>DB: UPDATE scan (status=running)
  Worker->>Redis: PUBLISH scan:{scan_id} {status: running}
  API-->>Dev: SSE event {status: running}

  Worker->>Worker: Policy Evaluator — deterministic rule checks (no LLM)
  Worker->>OAI: Invoke Scan Orchestrator Agent (sanitised payload)

  Note over Worker,OAI: OpenAI Agents SDK orchestration loop
  OAI->>OAI: Orchestrator selects Prompt Scanner sub-agent
  OAI->>OAI: Prompt Scanner analyses for injection, PII, overrides
  OAI-->>Worker: Structured findings JSON (validated schema)

  Worker->>Worker: Finding Builder validates LLM output
  Worker->>DB: INSERT findings (bulk)
  Worker->>DB: UPDATE scan (status=complete, risk_score=74)
  Worker->>DB: Append to audit_log (scan.completed)

  alt Critical findings exist
    Worker->>DB: INSERT approval (status=pending)
    Worker->>Redis: PUBLISH approval.requested {tenant_id, scan_id}
  end

  Worker->>S3: Archive scan record (immutable backup)
  Worker->>SQS: DeleteMessage

  Worker->>Redis: PUBLISH scan:{scan_id} {status: complete, risk_score: 74, findings: [...]}
  API-->>Dev: SSE event {status: complete, findings: [...]}
  Dev->>Dev: CLI renders findings table
```

---

### 5.2 MCP Server Audit Flow

```mermaid
flowchart TD
    A([Developer submits MCP server JSON schema]) --> B[API: Auth + Tenant validation]
    B --> C[API: Validate JSON against MCP schema spec]
    C -->|Invalid schema| D[400 Bad Request — schema errors returned]
    C -->|Valid| E[API: Create mcp_audit record, enqueue SQS job]
    E --> F[Worker: Receive job]

    F --> G{Scan phases run in parallel}
    G --> H[Phase 1: Structural Analysis\nParse tool definitions\nCount tools, list capabilities]
    G --> I[Phase 2: Permission Auditor\nDetect DELETE/DROP/EXECUTE\nCheck auth declarations\nFlag overly broad inputSchema]
    G --> J[Phase 3: LLM Description Auditor\nOpenAI agent evaluates tool descriptions\nDetects misleading capability claims\nFlags injection-susceptible descriptions]
    G --> K[Phase 4: Policy Rule Engine\nDeterministic checks\nOWASP LLM Top 10 mapping\nNo LLM required]

    H --> L[Finding Aggregator]
    I --> L
    J --> L
    K --> L

    L --> M[Risk Score Calculator\nWeighted sum by severity\nNormalised to 0–100]
    M --> N[DB: Write findings + audit score]
    N --> O[Redis: Publish completion]
    O --> P[API: SSE event → client]
    N --> Q[Approval required?\nCritical finding on prod environment]
    Q -->|Yes| R[DB: Create approval record\nNotify reviewers via webhook]
    Q -->|No| S([Audit complete — no block])
```

---

### 5.3 Human-in-the-Loop Approval Flow

```mermaid
sequenceDiagram
  autonumber
  participant Worker as Scan Engine
  participant DB as PostgreSQL
  participant Notifier as Notification Service
  participant Slack as Slack API
  participant Reviewer as AI Risk Reviewer
  participant API as API Service
  participant CI as GitHub Actions

  Worker->>DB: Critical finding detected
  Worker->>DB: INSERT approval {scan_id, status: pending, required_role: reviewer}
  Worker->>DB: Append audit_log {event: approval.requested}

  Worker->>Notifier: Emit approval.requested event

  Notifier->>Slack: POST /webhooks — "Scan requires review: {scan_id}\n1 Critical finding: Prompt injection detected\n[Approve] [Reject]"
  Notifier->>CI: POST /repos/{repo}/statuses — pending (blocks merge)

  Reviewer->>API: GET /api/v1/approvals/{id} — view finding detail
  API->>DB: SELECT approval + findings JOIN
  API-->>Reviewer: Approval detail with finding context

  alt Reviewer approves
    Reviewer->>API: POST /api/v1/approvals/{id}/approve {rationale: "..."}
    API->>DB: UPDATE approval {status: approved, reviewer_id, decision_at, rationale}
    API->>DB: Append audit_log {event: approval.approved, actor: reviewer_id}
    API->>CI: POST /repos/{repo}/statuses — success (unblocks merge)
    API->>Slack: Notify requester — "Deployment approved by {reviewer}"
  else Reviewer rejects
    Reviewer->>API: POST /api/v1/approvals/{id}/reject {rationale: "..."}
    API->>DB: UPDATE approval {status: rejected}
    API->>DB: Append audit_log {event: approval.rejected}
    API->>CI: POST /repos/{repo}/statuses — failure (blocks merge)
    API->>Slack: Notify requester — "Deployment rejected: {rationale}"
  end
```

---

### 5.4 OpenAI Agents SDK Internal Orchestration

```mermaid
flowchart LR
    subgraph "Scan Engine — OpenAI Agents SDK"
        direction TB

        IN([Scan Job Received]) --> ORCH

        ORCH["🤖 Scan Orchestrator\n(triage + routing agent)\nModel: gpt-4o\nTools: route_to_scanner, aggregate_findings"]

        ORCH -->|scan_type = prompt| PS
        ORCH -->|scan_type = mcp_server| MA
        ORCH -->|scan_type = agent_workflow| WA
        ORCH -->|always| PE

        PS["🔍 Prompt Scanner\n(sub-agent)\nModel: gpt-4o\nResponses API structured output\nSchema: Finding[]"]

        MA["🔒 MCP Security Auditor\n(sub-agent)\nModel: gpt-4o\nTools: parse_schema, check_permissions\nSchema: Finding[]"]

        WA["⚙️ Workflow Analyser\n(sub-agent)\nModel: gpt-4o\nTools: parse_dag, detect_loops\nSchema: Finding[]"]

        PE["📋 Policy Evaluator\n(deterministic — no LLM)\nRegex + AST rules\nOWASP LLM Top 10\nPII pattern library"]

        PS --> AGG
        MA --> AGG
        WA --> AGG
        PE --> AGG

        AGG["📊 Finding Aggregator\nValidates structured output\nDeduplicates findings\nCalculates risk score\nSets approval flag"]

        AGG --> OUT([Findings Written to DB])
    end

    style ORCH fill:#1a1a2e,color:#e0e0ff
    style PS fill:#16213e,color:#e0e0ff
    style MA fill:#16213e,color:#e0e0ff
    style WA fill:#16213e,color:#e0e0ff
    style PE fill:#0f3460,color:#e0e0ff
    style AGG fill:#533483,color:#ffffff
```

---

## 6. Security Architecture & Boundaries

### 6.1 Network Security Boundaries

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│  AWS Account: ai-governance-prod                                                │
│                                                                                 │
│  ┌───────────────────────────────────────────────────────────────────────────┐  │
│  │  VPC: 10.0.0.0/16                                                         │  │
│  │                                                                           │  │
│  │  ┌─────────────────────────────────┐  ┌─────────────────────────────┐    │  │
│  │  │  PUBLIC SUBNETS                 │  │  PRIVATE SUBNETS            │    │  │
│  │  │  10.0.0.0/20 (us-east-1a)      │  │  10.0.128.0/20 (us-east-1a) │    │  │
│  │  │  10.0.16.0/20 (us-east-1b)     │  │  10.0.144.0/20 (us-east-1b) │    │  │
│  │  │                                 │  │                             │    │  │
│  │  │  ┌──────────────────────┐       │  │  ┌─────────────────────┐   │    │  │
│  │  │  │  AWS WAF             │       │  │  │  ECS Fargate        │   │    │  │
│  │  │  │  - OWASP ruleset     │       │  │  │  - API Service      │   │    │  │
│  │  │  │  - Rate limiting     │       │  │  │  - Scan Engine      │   │    │  │
│  │  │  │  - Geo restrictions  │       │  │  │  - Web App (BFF)    │   │    │  │
│  │  │  └──────────┬───────────┘       │  │  └──────────┬──────────┘   │    │  │
│  │  │             │                   │  │             │              │    │  │
│  │  │  ┌──────────▼───────────┐       │  │  ┌──────────▼──────────┐   │    │  │
│  │  │  │  Application Load    │       │  │  │  ISOLATED SUBNETS   │   │    │  │
│  │  │  │  Balancer (ALB)      │───────┼──┼─▶│  10.0.192.0/20      │   │    │  │
│  │  │  │  HTTPS only (443)    │       │  │  │                     │   │    │  │
│  │  │  │  TLS 1.3 min         │       │  │  │  ┌───────────────┐  │   │    │  │
│  │  │  └──────────────────────┘       │  │  │  │  RDS Postgres │  │   │    │  │
│  │  │                                 │  │  │  │  Multi-AZ     │  │   │    │  │
│  │  │  ┌──────────────────────┐       │  │  │  └───────────────┘  │   │    │  │
│  │  │  │  CloudFront CDN      │       │  │  │  ┌───────────────┐  │   │    │  │
│  │  │  │  (Next.js static)    │       │  │  │  │  ElastiCache  │  │   │    │  │
│  │  │  └──────────────────────┘       │  │  │  │  Redis 7      │  │   │    │  │
│  │  │                                 │  │  │  └───────────────┘  │   │    │  │
│  │  └─────────────────────────────────┘  │  │  ┌───────────────┐  │   │    │  │
│  │                                       │  │  │  SQS FIFO     │  │   │    │  │
│  │  ┌─────────────────────────────────┐  │  │  │  (VPC endpoint│  │   │    │  │
│  │  │  NAT Gateway (for egress)        │  │  │  │  — no IGW)   │  │   │    │  │
│  │  │  Private subnets → internet      │  │  │  └───────────────┘  │   │    │  │
│  │  │  (OpenAI API calls only)         │  │  └─────────────────────┘   │    │  │
│  │  └─────────────────────────────────┘  └─────────────────────────────┘    │  │
│  │                                                                           │  │
│  │  VPC Endpoints (no internet traversal):                                   │  │
│  │  • com.amazonaws.us-east-1.sqs          • com.amazonaws.us-east-1.s3      │  │
│  │  • com.amazonaws.us-east-1.secretsmanager  • com.amazonaws.us-east-1.kms  │  │
│  └───────────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 6.2 Security Controls by Layer

```mermaid
flowchart TD
    subgraph "Layer 0 — Edge"
        CF[CloudFront\nDDoS mitigation\nGeo-blocking]
        WAF[AWS WAF\nOWASP Core Ruleset\nRate limiting: 1000 req/5min/IP\nSQL injection prevention]
    end

    subgraph "Layer 1 — Network"
        SG[Security Groups\nALB → ECS: 8000 only\nECS → RDS: 5432 only\nECS → Redis: 6379 only\nAll else: DENY]
        NACL[Network ACLs\nSubnet-level rules\nEgress restricted to\nNAT GW and VPC endpoints]
    end

    subgraph "Layer 2 — Application"
        JWT[JWT Validation\nRS256 signed tokens\nexp + iss + aud checked\n15 min TTL]
        APIKEY[API Key Validation\nbcrypt hash comparison\nScopes enforced per endpoint]
        RBAC[RBAC Middleware\nowner, admin, member,\nreviewer, viewer\nFastAPI dependency injection]
    end

    subgraph "Layer 3 — Data"
        RLS[PostgreSQL RLS\nEvery query scoped\nto current_tenant_id\nNo cross-tenant reads possible]
        ENC[Encryption at Rest\nRDS: AWS KMS CMK\nS3: SSE-KMS\nRedis: in-transit TLS]
        NOLOG[Scan content never\nwritten to application logs\nOnly scan_id logged]
    end

    subgraph "Layer 4 — LLM"
        SANDBOX[LLM Sandbox\nScan content treated as\nuntrusted data — never\nexecuted or interpolated\ninto dynamic prompts]
        STRUCT[Structured Output Only\nOpenAI Responses API\nJSON schema enforced\nNo free-text execution paths]
        PINNED[Pinned Prompt Templates\nSystem prompts version-controlled\nChanges require code review\nScanned in CI before deploy]
    end

    CF --> WAF --> SG --> NACL --> JWT
    JWT --> RBAC --> RLS
    APIKEY --> RBAC
    RLS --> ENC
    RBAC --> SANDBOX --> STRUCT --> PINNED
```

### 6.3 IAM Role Architecture

```mermaid
flowchart LR
    subgraph "ECS Task Roles (least privilege)"
        API_ROLE["api-task-role\n• sqs:SendMessage\n• sqs:GetQueueAttributes\n• secretsmanager:GetSecretValue\n  (DB credentials, API keys)\n• kms:Decrypt (own key only)"]

        WORKER_ROLE["scan-worker-task-role\n• sqs:ReceiveMessage\n• sqs:DeleteMessage\n• secretsmanager:GetSecretValue\n  (OpenAI API key only)\n• s3:PutObject (audit/ prefix)\n• kms:Decrypt (own key only)\n• NO sqs:SendMessage\n• NO RDS direct access\n  (uses app-level creds)"]

        REPORT_ROLE["report-worker-task-role\n• s3:PutObject (reports/ prefix)\n• s3:GetObject (reports/ prefix)\n• kms:GenerateDataKey"]
    end

    subgraph "AWS Services"
        SQS2[SQS FIFO]
        SM[Secrets Manager]
        S3_2[S3]
        RDS2[RDS]
    end

    API_ROLE -->|SendMessage| SQS2
    API_ROLE -->|GetSecret| SM
    WORKER_ROLE -->|Receive/Delete| SQS2
    WORKER_ROLE -->|GetSecret OpenAI key| SM
    WORKER_ROLE -->|PutObject audit/| S3_2
    REPORT_ROLE -->|PutObject reports/| S3_2
```

### 6.4 Secrets Management

| Secret | Store | Rotation |
|---|---|---|
| PostgreSQL master password | AWS Secrets Manager | 30-day automatic rotation |
| PostgreSQL app-user password | AWS Secrets Manager | 30-day automatic rotation |
| OpenAI API key | AWS Secrets Manager | Manual (on key compromise) |
| JWT signing key (RSA private) | AWS Secrets Manager | 90-day rotation |
| Slack webhook URLs | AWS Secrets Manager | On credential revoke |
| Redis auth token | AWS Secrets Manager | 90-day automatic rotation |

All secrets injected as environment variables at ECS task startup via `secretsmanager:GetSecretValue`. Never stored in container images, environment configs, or source code.

---

## 7. AWS Infrastructure Layout

### 7.1 Service Map

```mermaid
flowchart TD
    subgraph "Edge & CDN"
        Route53[Route 53\nDNS + health checks]
        CF2[CloudFront\nNext.js static assets\nAPI cache headers]
        WAF2[AWS WAF v2\nManaged rule groups]
    end

    subgraph "Compute — ECS on Fargate"
        ALB2[Application\nLoad Balancer\nHTTPS/443]
        WebTask["Web App Tasks\n2 vCPU / 4GB\nMin 2 / Max 10\nCPU autoscale"]
        APITask["API Service Tasks\n2 vCPU / 4GB\nMin 2 / Max 20\nRequest-rate autoscale"]
        WorkerTask["Scan Worker Tasks\n4 vCPU / 8GB\nMin 2 / Max 50\nSQS depth autoscale"]
    end

    subgraph "Data Layer"
        RDS2["RDS PostgreSQL 16\ndb.r7g.xlarge (primary)\ndb.r7g.xlarge (read replica)\nMulti-AZ standby\n500GB gp3 storage"]
        Cache2["ElastiCache Redis 7\ncache.r7g.large\nCluster mode: 3 shards\n2 replicas per shard"]
        SQS3["SQS FIFO Queue\nscan-jobs.fifo\nMessage retention: 14d\nVisibility timeout: 300s\nDead-letter after 3 fails"]
        S3_3["S3 Buckets\ngovcopilot-audit (Object Lock)\ngovcopilot-reports\ngovcopilot-assets"]
    end

    subgraph "Observability"
        ADOT[ADOT Collector\nSidecar on each task]
        CW[CloudWatch\nLogs, metrics, alarms]
        XRay[AWS X-Ray\nDistributed traces]
        Grafana2[Amazon Managed\nGrafana\nDashboards + alerts]
    end

    subgraph "Security"
        SM2[Secrets Manager]
        KMS2[AWS KMS\nCustomer Managed Keys]
        CT[CloudTrail\nAll API calls logged]
        GD[GuardDuty\nThreat detection]
        Inspector[AWS Inspector\nContainer CVE scanning]
    end

    subgraph "CI/CD"
        ECR[ECR\nContainer registry\nVulnerability scanning on push]
        CodePipeline[GitHub Actions\n→ ECR push\n→ ECS rolling deploy]
    end

    Route53 --> CF2 --> WAF2 --> ALB2
    ALB2 --> WebTask
    ALB2 --> APITask
    APITask --> SQS3
    APITask --> Cache2
    APITask --> RDS2
    SQS3 --> WorkerTask
    WorkerTask --> RDS2
    WorkerTask --> S3_3
    WorkerTask --> SM2

    ADOT -. traces .-> XRay
    ADOT -. metrics/logs .-> CW
    CW --> Grafana2
    XRay --> Grafana2

    KMS2 -. encrypts .-> RDS2
    KMS2 -. encrypts .-> S3_3
    KMS2 -. encrypts .-> Cache2
    SM2 -. injects secrets .-> APITask
    SM2 -. injects secrets .-> WorkerTask
```

### 7.2 Multi-Environment Strategy

| Dimension | Dev | Staging | Production |
|---|---|---|---|
| ECS tasks | 1 API, 1 Worker | 2 API, 2 Worker | Auto-scaled (2–50) |
| RDS | db.t4g.medium, single-AZ | db.r7g.large, single-AZ | db.r7g.xlarge, Multi-AZ + replica |
| Redis | cache.t4g.small | cache.r7g.medium | Cluster mode, 3 shards |
| SQS | Standard (dev speed) | FIFO | FIFO + DLQ |
| CloudFront | None | Yes | Yes + WAF |
| Estimated cost | ~$150/month | ~$600/month | ~$3,000–5,000/month |

---

## 8. Observability Architecture

### 8.1 OTEL Instrumentation Strategy

Every meaningful unit of work emits a trace. The trace spans the entire path from HTTP request to LLM response to DB write.

```mermaid
flowchart LR
    subgraph "Trace: Single Scan Request"
        direction TB
        T1["[ROOT] POST /scans\nspan: http.server\nattrs: tenant_id, scan_type\nduration: 45ms"]
        T2["[CHILD] auth.validate_token\nspan: auth\nduration: 3ms"]
        T3["[CHILD] scan.create_record\nspan: db.query\ntable: scans\nduration: 8ms"]
        T4["[CHILD] sqs.send_message\nspan: messaging\nqueue: scan-jobs.fifo\nduration: 12ms"]
        T5["[CHILD] audit.write\nspan: db.query\ntable: audit_log\nduration: 5ms"]
    end

    subgraph "Trace: Scan Job Processing (separate trace, linked)"
        direction TB
        W1["[ROOT] worker.process_job\nspan: messaging.consumer\nattrs: scan_id, tenant_id"]
        W2["[CHILD] policy_evaluator.run\nspan: scan.phase\nduration: 12ms\nfindings_count: 2"]
        W3["[CHILD] agents.orchestrator.invoke\nspan: llm.agent\nmodel: gpt-4o"]
        W4["[CHILD] agents.prompt_scanner.invoke\nspan: llm.agent\nmodel: gpt-4o\ntokens_in: 1240\ntokens_out: 380"]
        W5["[CHILD] openai.responses.create\nspan: llm.api_call\nlatency_ms: 1820\ntokens_total: 1620"]
        W6["[CHILD] findings.write_bulk\nspan: db.query\nfindings_count: 5\nduration: 18ms"]
    end

    T1 --> T2
    T1 --> T3
    T1 --> T4
    T1 --> T5
    W1 --> W2
    W1 --> W3
    W3 --> W4
    W4 --> W5
    W3 --> W6
```

### 8.2 Key Metrics

| Metric | Source | Alert Threshold |
|---|---|---|
| `scan.duration_ms` | OTEL histogram | p95 > 10s |
| `scan.queue_depth` | SQS CloudWatch | > 500 messages |
| `scan.worker_errors` | OTEL counter | > 5/min |
| `llm.tokens_per_scan` | OTEL counter (per scan) | > 8000 tokens (cost alert) |
| `llm.latency_ms` | OTEL histogram | p95 > 5s |
| `db.connection_pool_wait_ms` | asyncpg metrics | p99 > 100ms |
| `api.error_rate_5xx` | ALB CloudWatch | > 1% over 5 min |
| `approval.pending_count` | DB query | > 20 (SLA breach) |

### 8.3 Log Schema

All application logs are structured JSON, shipped via ADOT to CloudWatch Logs Insights.

```json
{
  "timestamp": "2026-06-12T10:30:00.123Z",
  "level": "info",
  "service": "api",
  "version": "1.4.2",
  "trace_id": "abc123",
  "span_id": "def456",
  "tenant_id": "uuid",
  "user_id": "uuid",
  "event": "scan.submitted",
  "scan_id": "uuid",
  "scan_type": "prompt",
  "duration_ms": 45
}
```

**Never logged:** prompt content, tool definitions, agent definitions, PII, API keys.

---

## 9. Scaling Strategy

### 9.1 Scaling Dimensions

```mermaid
quadrantChart
    title Scaling Triggers vs Impact
    x-axis Low Traffic --> High Traffic
    y-axis Low Compute --> High Compute

    Scan Workers: [0.8, 0.9]
    API Service: [0.6, 0.4]
    Web App: [0.4, 0.2]
    PostgreSQL Read Replica: [0.7, 0.6]
    Redis Cluster: [0.5, 0.5]
```

### 9.2 Scan Worker Auto-Scaling (the critical path)

Workers are the bottleneck. Scaling is driven by SQS queue depth, not CPU.

```
Target: 1 worker per 5 messages in queue (ApproximateNumberOfMessagesVisible)

Scale-out policy:
  Trigger: queue depth / running_tasks > 5
  Action:  +2 tasks
  Cooldown: 60s

Scale-in policy:
  Trigger: queue depth / running_tasks < 1 for 5 min
  Action:  -1 task
  Cooldown: 300s (prevent thrashing on bursty loads)

Hard limits:
  Min tasks: 2 (always hot — zero cold start on scan submission)
  Max tasks: 50 (cost guardrail; SQS buffers beyond that)

Per-task resources:
  CPU: 4 vCPU (OpenAI SDK uses asyncio; parallelism via tasks not threads)
  Memory: 8 GB (large workflow definitions can be multi-MB)
  Ephemeral storage: 20 GB (PDF report scratch space)
```

### 9.3 API Service Auto-Scaling

```
Target tracking policy:
  Metric: ALBRequestCountPerTarget
  Target: 1000 requests/min per task
  Min tasks: 2
  Max tasks: 20
  Scale-out cooldown: 30s
  Scale-in cooldown: 120s
```

### 9.4 Database Scaling Tiers

| Load Level | Strategy |
|---|---|
| < 500 scans/day | Single RDS writer (db.r7g.xlarge) |
| 500–5,000 scans/day | Add 1 read replica; API reads route to replica |
| 5,000–50,000 scans/day | Add read replica per AZ; PgBouncer connection pooling |
| > 50,000 scans/day | Migrate findings table to TimescaleDB; partition by tenant_id + month |
| Multi-region | RDS Global Database (cross-region replica) + data residency routing |

### 9.5 Capacity Model

| Tier | Scans/day | Workers | API Tasks | RDS | Est. Monthly Cost |
|---|---|---|---|---|---|
| Starter | 500 | 2 | 2 | db.r7g.large | ~$800 |
| Growth | 5,000 | 5–15 | 4–8 | db.r7g.xlarge + 1 replica | ~$2,500 |
| Scale | 50,000 | 15–50 | 8–20 | db.r7g.2xlarge + 2 replicas | ~$8,000 |
| Enterprise | 200,000+ | Custom | Custom | Aurora PostgreSQL Serverless v2 | ~$25,000+ |

### 9.6 OpenAI API Cost Control

```
Per-tenant monthly scan budget enforced at API layer (Redis counter).
Default: 10,000 scans/month / tenant.
Configurable per contract.

Per-scan token budget:
  System prompt (pinned):    ~500 tokens
  Scan content (user):     ~2,000 tokens (truncated if exceeded)
  Expected output:           ~800 tokens
  Total per scan:          ~3,300 tokens

At gpt-4o pricing (~$2.50/1M input, $10.00/1M output):
  Input:  3,300 × $0.0000025 = $0.00825
  Output:   800 × $0.0000100 = $0.00800
  Per scan:                  ≈ $0.016
  10,000 scans/month:        ≈ $160/tenant/month

Deterministic Policy Evaluator runs first — passes only ambiguous cases to LLM.
Expected LLM call rate: ~60% of scans (remainder resolved deterministically).
Effective LLM cost:     ~$96/tenant/month at 10k scans.
```

---

## 10. Technology Decision Log

| Decision | Choice | Alternatives Considered | Rationale |
|---|---|---|---|
| API framework | FastAPI (Python) | Express (Node.js), Gin (Go) | Same language as scan workers; async native; Pydantic schema validation; automatic OpenAPI docs |
| Scan orchestration | OpenAI Agents SDK | LangGraph, custom async loop | First-class tool-use, handoffs, and structured output; aligns with target audience (OpenAI shops) |
| LLM model | gpt-4o (Responses API) | Claude Sonnet, Gemini | Responses API structured output is production-stable; strong instruction-following for security analysis |
| Job queue | AWS SQS FIFO | Redis Streams, Celery/RabbitMQ | Managed, durable, per-tenant ordering via MessageGroupId; no infrastructure to operate |
| Database | PostgreSQL 16 + RLS | MySQL, MongoDB | RLS provides tenant isolation as a DB invariant; JSONB for flexible payload storage; mature ecosystem |
| Container platform | ECS Fargate | EKS (Kubernetes), Lambda | Lower operational overhead than EKS; predictable cost; Fargate appropriate for stateless scan workers |
| Frontend | Next.js 15 (App Router) | Vite + React SPA, Remix | SSR for dashboard SEO; API routes as BFF; Vercel-compatible for demo deployment |
| Observability | OTEL + ADOT + X-Ray | Datadog, Honeycomb, Dynatrace | Vendor-neutral instrumentation; AWS-native backend reduces cost; Grafana layer adds flexibility |
| Secrets | AWS Secrets Manager | HashiCorp Vault, SSM Parameter Store | Native RDS rotation; ECS task injection; audit trail via CloudTrail |

---

*This document is a living architecture reference. Update when any container, integration, or scaling decision changes.*
