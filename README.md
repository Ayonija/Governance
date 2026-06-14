<div align="center">

# 🛡️ AI Governance Copilot

**Pre-deployment security scanning and governance for LLM agents, prompts, and MCP servers.**

Catch prompt injection, MCP poisoning, and excessive agent permissions *before* they ship — with audit trails that hold up in front of a regulator.

[![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)](backend/pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](backend/app/main.py)
[![Next.js 15](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs&logoColor=white)](frontend/package.json)
[![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](backend/alembic/versions/001_initial_schema.py)
[![OpenTelemetry](https://img.shields.io/badge/observability-OpenTelemetry-blueviolet?logo=opentelemetry&logoColor=white)](ARCHITECTURE.md#8-observability-architecture)
[![Status](https://img.shields.io/badge/status-pre--release-orange)](#roadmap)

[Overview](#overview) · [Architecture](#architecture) · [Quickstart](#setup) · [Development](#local-development) · [Security](#security) · [Roadmap](#roadmap)

</div>

---

## Overview

AI Governance Copilot is an enterprise platform that scans AI artifacts — prompt templates, MCP server schemas, and agent workflow definitions — for security and compliance risk, then enforces governance around what it finds:

- 🔍 **Prompt Scanning Engine** — detects direct and indirect prompt injection, jailbreak patterns, PII exposure, and data-exfiltration channels through a four-layer pipeline (normalisation → deterministic rules → heuristics → LLM-assisted classification).
- 🧰 **MCP Server Auditor** — analyses tool definitions for excessive permissions, poisoned descriptions, rug-pull changes, and unsafe input schemas.
- 🤖 **Agent Workflow Analyser** — maps tool-calling chains and flags unbounded loops, missing human-in-the-loop checkpoints, and exfiltration paths from sensitive reads to network egress.
- 📊 **Risk scoring** — every scan produces a 0–100 risk score with Critical / High / Medium / Low / Info findings, line-level locations, and concrete remediation. See [RULE_ENGINE.md](RULE_ENGINE.md) for the full rule catalog and scoring model.
- ✅ **Approval workflows** — high-severity findings route to designated reviewers; CI/CD promotion blocks until approvals land.
- 📜 **Immutable audit trail** — every scan, finding, suppression, and approval is recorded append-only, exportable for SOC 2, ISO 27001, and GDPR evidence.

Findings map to **OWASP LLM Top 10** and compliance control IDs out of the box, so the output is meaningful to both engineers and auditors.

## Problem Statement

Teams are shipping LLM agents, MCP integrations, and tool-calling workflows faster than security and compliance teams can review them. The result is a blind spot between what AI systems *can* do and what they *should* do:

| You have… | But nothing tells you… |
|---|---|
| SAST / code security (SonarQube, Veracode) | whether a prompt template is injectable |
| API security tooling (Burp, Postman) | whether an MCP tool description carries hidden instructions |
| Observability (Datadog, OTEL) | what an agent *decided* and which tools it could have abused |
| Compliance platforms (OneTrust, Varonis) | whether your LLM outputs violate retention or PII policy |

AI Governance Copilot fills that gap: **pre-deployment scanning in CI, governance workflows for reviewers, and audit evidence for compliance** — one platform, three personas. The full product rationale lives in the [PRD](PRD.md).

## Architecture

```
  Browser (Next.js 15)   CLI / CI (GitHub Actions)
            │                      │
            └──────────┬───────────┘
                       │  HTTPS · REST · SSE
            ┌──────────▼───────────┐
            │  API Service          │   FastAPI · Python 3.12
            │  auth · tenancy ·     │   JWT + API keys · RLS tenant isolation
            │  job dispatch         │
            └──────────┬───────────┘
                       │
            ┌──────────▼───────────┐
            │  Job Queue (Redis)    │
            └──────────┬───────────┘
                       │
   ┌───────────────────┼───────────────────────┐
   │                   │                       │
┌──▼──────────┐ ┌──────▼────────┐ ┌────────────▼──────┐
│ Prompt       │ │ MCP Auditor   │ │ Workflow Analyser │   Scan Engine
│ Scanner      │ │               │ │                   │   OpenAI Responses API /
└──┬──────────┘ └──────┬────────┘ └────────────┬──────┘   Agents SDK (configurable)
   └───────────────────┼───────────────────────┘
            ┌──────────▼───────────┐
            │  PostgreSQL 16        │   Row-Level Security · append-only audit log
            └──────────┬───────────┘
            ┌──────────▼───────────┐
            │  S3 (audit archive,   │
            │  reports)             │
            └───────────────────────┘
```

The backend follows a hexagonal (ports & adapters) layout:

```
backend/app/
├── api/            # FastAPI routers (scans, findings, approvals, reports), middleware, DI
├── application/    # Use cases — orchestration without framework or vendor coupling
├── domain/         # Entities, value objects, ports (pure Python, zero dependencies)
└── infrastructure/ # Adapters: database (SQLAlchemy + RLS), AI scanners, telemetry
```

Deep dives: [ARCHITECTURE.md](ARCHITECTURE.md) (C4 diagrams, AWS layout, scaling strategy) · [RULE_ENGINE.md](RULE_ENGINE.md) (detection pipeline, rule catalog, scoring) · [PRD.md](PRD.md) (requirements, API spec, data model).

## Screenshots

> 🚧 The dashboard ships in mock-data mode today (see [Local Development](#local-development)) — run it locally to explore the full UI. Captured screenshots will land here with the v0.2 dashboard milestone.

| Dashboard | Findings Explorer | Approval Queue |
|---|---|---|
| Scan history, risk trends, severity breakdown | Line-level findings with remediation and policy refs | Review, approve, or reject high-severity deployments |

## Setup

### Prerequisites

- **Python 3.12+** and **Node.js 20+**
- **PostgreSQL 16** and **Redis 7** (Docker commands below)
- An **OpenAI API key** (powers the LLM-assisted scan layer)

### 1 · Infrastructure

**With Docker:**

```bash
docker run -d --name gov-postgres -p 5432:5432 \
  -e POSTGRES_USER=governance -e POSTGRES_PASSWORD=governance -e POSTGRES_DB=governance \
  postgres:16

docker run -d --name gov-redis -p 6379:6379 redis:7
```

**Without Docker (macOS / Homebrew):**

```bash
brew install postgresql@16 redis
brew services start postgresql@16
brew services start redis

# Create the role + database the app expects (Homebrew's superuser is your macOS username)
psql -d postgres -c "CREATE ROLE governance LOGIN PASSWORD 'governance';"
psql -d postgres -c "CREATE DATABASE governance OWNER governance;"
```

### 2 · Backend

```bash
cd backend
# Use Python 3.12 explicitly — the macOS system python3 is 3.9 and won't work.
# Install it first if needed: brew install python@3.12
python3.12 -m venv .venv && source .venv/bin/activate
python -m pip install --upgrade pip   # editable install needs pip ≥ 22 (PEP 660)
python -m pip install -e ".[dev]"

cp .env.example .env 2>/dev/null || cat > .env <<'EOF'
DATABASE_URL=postgresql+asyncpg://governance:governance@localhost:5432/governance
REDIS_URL=redis://localhost:6379/0
# Generate a secure secret with: openssl rand -hex 32
JWT_SECRET_KEY=change-me-generate-a-secure-random-value
OPENAI_API_KEY=sk-your-openai-api-key-here
EOF

alembic upgrade head          # apply database migrations
uvicorn app.main:app --reload # API at http://localhost:8000, docs at /docs
```

### 3 · Frontend

```bash
cd frontend
npm install
npm run dev                   # UI at http://localhost:3000
```

The frontend starts in **mock-data mode** by default, so you can explore the UI without the backend. To connect it to the live API, set `NEXT_PUBLIC_MOCK=false` in `frontend/.env.local` — requests to `/api/v1/*` are proxied to the backend (`API_URL`, default `http://localhost:8000`).

## Environment Variables

All backend settings load from `backend/.env` via pydantic-settings (`backend/app/config.py` is the source of truth). Variables are case-insensitive.

### Required

| Variable | Description |
|---|---|
| `DATABASE_URL` | Async PostgreSQL DSN — `postgresql+asyncpg://user:pass@host:5432/db` |
| `JWT_SECRET_KEY` | HS256 signing key, **minimum 32 characters** |
| `OPENAI_API_KEY` | OpenAI API key for LLM-assisted scanning |

### Optional (defaults shown)

| Variable | Default | Description |
|---|---|---|
| `ENVIRONMENT` | `development` | `development` · `staging` · `production` |
| `DEBUG` | `false` | Verbose error responses |
| `LOG_LEVEL` | `INFO` | structlog level |
| `HOST` / `PORT` / `WORKERS` | `0.0.0.0` / `8000` / `1` | Server binding |
| `REDIS_URL` | `redis://localhost:6379/0` | Queue, cache, rate-limit counters |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | `10` / `20` | SQLAlchemy pool tuning |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Access-token TTL |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh-token TTL |
| `OPENAI_MODEL` | `gpt-4o` | Model used by the scan engine |
| `OPENAI_MAX_TOKENS_PER_SCAN` | `4096` | Token ceiling per scan |
| `OPENAI_TIMEOUT_SECONDS` | `60` | LLM call timeout |
| `SCAN_BACKEND` | `responses_api` | `responses_api` (structured outputs) or `agents_sdk` |
| `RESPONSES_CB_FAILURE_THRESHOLD` | `5` | Circuit-breaker trip threshold for LLM calls |
| `RESPONSES_CB_RESET_TIMEOUT_S` | `60.0` | Circuit-breaker recovery window |
| `OTEL_ENABLED` | `true` | Toggle OpenTelemetry export |
| `OTEL_SERVICE_NAME` | `governance-api` | Service name on traces |
| `OTEL_EXPORTER_ENDPOINT` | `http://localhost:4317` | OTLP gRPC collector |
| `SCAN_BUDGET_PER_TENANT_PER_MONTH` | `10000` | Per-tenant scan quota |
| `MAX_SCAN_PAYLOAD_BYTES` | `512000` | Max submitted artifact size (512 KB) |
| `APPROVAL_REQUIRED_SEVERITY` | `critical` | Minimum severity that triggers an approval workflow (`critical` or `high`) |

### Frontend

| Variable | Default | Description |
|---|---|---|
| `NEXT_PUBLIC_MOCK` | `true` (anything but `false`) | Serve mock data — explore the UI with no backend |
| `API_URL` | `http://localhost:8000` | Backend origin for the `/api/v1/*` rewrite proxy (server-side) |

## Local Development

### Backend

```bash
cd backend
source .venv/bin/activate

uvicorn app.main:app --reload   # hot-reloading API server
pytest                          # tests (pytest-asyncio, auto mode)
pytest --cov=app                # with coverage
ruff check app                  # lint (E, F, I, UP, B, SIM)
mypy app                        # strict type-checking
alembic revision --autogenerate -m "describe change"   # new migration
```

Interactive API docs are served at `http://localhost:8000/docs` (Swagger) and `/redoc`.

### Frontend

```bash
cd frontend
npm run dev          # Next.js dev server with HMR
npm run lint         # ESLint (next config)
npm run type-check   # tsc --noEmit
npm run build        # production build (standalone output)
```

Stack: Next.js 15 App Router · React 19 · TanStack Query · Tailwind CSS · Radix UI · Recharts.

### Project conventions

- **Domain layer stays pure** — `app/domain` imports nothing from FastAPI, SQLAlchemy, or OpenAI. New integrations implement ports from `app/domain/ports.py` inside `app/infrastructure/`.
- **Every table is tenant-scoped** — queries go through repositories that bind `tenant_id`; PostgreSQL RLS is the backstop, not the only line of defence.
- **The audit log is append-only** — there is no code path that updates or deletes audit records. Don't add one.
- **mypy is strict and ruff is opinionated** — both gate CI; run them before pushing.

## Deployment

Both services ship production Dockerfiles:

```bash
docker build -t governance-api ./backend       # uvicorn on :8000
docker build -t governance-web ./frontend      # Next.js standalone server on :3000
```

The reference production topology (detailed in [ARCHITECTURE.md](ARCHITECTURE.md)) runs on AWS:

- **ECS Fargate** for the API service and web app; scan workers auto-scale on queue depth
- **RDS PostgreSQL 16** (primary + read replica) with Row-Level Security enforced
- **ElastiCache Redis** for the scan queue, sessions, and rate limiting
- **S3** for immutable audit-log archives and generated reports
- **OTLP collector → Grafana/Tempo** for end-to-end traces (HTTP → queue → LLM call → DB)

Deployment gates: migrations (`alembic upgrade head`) run before traffic shifts; production promotion requires manual approval **plus a passing governance scan of our own prompt templates** — the platform dogfoods itself in CI.

Minimum production hardening checklist:

- [ ] `ENVIRONMENT=production`, `DEBUG=false`
- [ ] `JWT_SECRET_KEY` from a secrets manager (never in images or repo)
- [ ] TLS 1.3 termination at the load balancer; Postgres and Redis not publicly routable
- [ ] OTEL exporter pointed at your collector, or `OTEL_ENABLED=false`
- [ ] Per-tenant scan budgets sized to your OpenAI spend tolerance

## Security

Security is the product, and the same standard applies to the codebase:

- **Tenant isolation, twice** — every query is tenant-bound at the API layer *and* enforced by PostgreSQL Row-Level Security.
- **The scanner assumes its input is hostile** — submitted artifacts are data, never instructions. The LLM layer uses schema-constrained structured extraction, and a probabilistic finding can never suppress a deterministic one ([RULE_ENGINE.md §5](RULE_ENGINE.md)).
- **Secrets hygiene** — API keys stored as bcrypt hashes and shown once; JWTs are short-lived (15 min); credentials never appear in logs or responses.
- **Immutable audit** — append-only audit table with database-level rules blocking UPDATE/DELETE, archived to S3.
- **Data handling** — customer prompts and agent definitions are sensitive data: encrypted at rest, never used for model training, never sent to third-party LLMs without explicit tenant consent, retention configurable down to zero days.

**Reporting a vulnerability:** please do not open a public issue. Email the maintainers with reproduction details; we follow coordinated disclosure and will acknowledge within 48 hours. (A formal `SECURITY.md` policy and bug bounty are planned for GA.)

## Contributing

Contributions are welcome — the highest-leverage areas right now are detection rules, policy packs, and integration adapters.

1. **Fork & branch** — `git checkout -b feat/short-description`
2. **Match the architecture** — domain logic in `domain/`, orchestration in `application/`, vendors in `infrastructure/`. PRs that import SQLAlchemy into the domain layer will be bounced 🙂
3. **Quality gates** — `pytest`, `ruff check app`, `mypy app` (backend) and `npm run lint && npm run type-check` (frontend) must pass.
4. **Detection rules need evidence** — a new rule PR must include attack-corpus fixtures it catches *and* benign fixtures it doesn't ([RULE_ENGINE.md §6](RULE_ENGINE.md)).
5. **Conventional commits** — `feat:`, `fix:`, `docs:`, `refactor:` prefixes keep the changelog generatable.
6. **One concern per PR** — small, reviewable diffs with a clear description beat omnibus changes.

For substantial features, open an issue first so we can align on the design before you invest the time.

## Roadmap

| Phase | Theme | Highlights |
|---|---|---|
| **1 · Foundation** (now) | Core scanning | Prompt injection scanner, MCP auditor, REST API + CLI, OWASP LLM Top 10 pack, GitHub Actions gate, audit log |
| **2 · Governance** | Workflows & policy | Human-in-the-loop approvals, GDPR + SOC 2 packs, policy-as-code (YAML), Slack notifications, SSO, multi-tenant RBAC |
| **3 · Observability** | Runtime | Agents SDK & LangGraph workflow import, agent DAG visualiser, OTEL runtime tracing, tool-call anomaly detection, VS Code extension |
| **4 · Enterprise** | Scale & certification | SOC 2 Type II, EU AI Act mapping, EU data residency, SCIM, customer-VPC deployment, policy simulation |

**Beyond v1:** real-time runtime guard (intercept live LLM requests), red-team mode (adversarial self-testing), regulation monitor (auto-updating policy packs), and a governance-as-code SDK. Full detail in [PRD.md §9](PRD.md).

## License

Copyright © 2026. All rights reserved — a license for source distribution has not yet been selected.

---

<div align="center">
<sub>Built with FastAPI, Next.js, and a healthy distrust of unsanitised prompts.</sub>
</div>
