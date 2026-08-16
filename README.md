# AI-Powered Collaboration Intelligence Platform

Transform unstructured team communication into structured project intelligence:
decisions, action items, risks, dependencies, and questions.

## Overview

```text
Team Communication -> AI Analysis -> Intelligence Objects -> Dashboard
```

The platform ingests discussions, applies an AI extraction pipeline (with strict
schema validation and human confirmation), and surfaces the result on a project
health dashboard.

## MVP Scope

```text
Login -> Create Project -> Create Discussion -> AI Analysis
   -> Detect Action/Risk/Decision/Dependency -> Dashboard
```

## Features by Phase

- **Phase 1 - Foundation**: auth (JWT + bcrypt), projects with RBAC, discussions
  with comments and project-scoped tags.
- **Phase 2 - AI Engine**: extraction pipeline (provider abstraction, schema
  validation, confidence scoring, human confirmation). LLM output never writes
  business data directly.
- **Phase 3 - Dashboard**: project health indicators, action center, decision log.
- **Phase 4 - GitHub**: issue ingestion via the GitHub API with risk assessment
  and suggested owners; seeds a sample when no token is configured.
- **Phase 5 - Knowledge**: full-text search and evidence-backed question
  answering (`/api/v1/knowledge/ask`).
- **Phase 6 - Proactive**: alerts for due/overdue actions, open dependencies,
  risk clusters, GitHub issues, and decision conflicts.
- **Phase 8 - Open source**: LICENSE, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY,
  CHANGELOG, CI workflow, issue and PR templates.
- **Phase 9 - Production readiness**: OAuth (GitHub) + RBAC member management,
  tenant isolation, retries + idempotency, liveness/readiness health checks,
  structured logging + Prometheus `/metrics`, AI cost tracking, and prompt
  injection protection.
- **Phase 10 - Public launch**: v1.0 release, Docker Compose deployment with
  PostgreSQL, automated CI/release pipelines, deployment and API docs.

## Tech Stack

| Layer      | Technology                        |
|------------|-----------------------------------|
| Frontend   | React 18, TypeScript, Vite        |
| Backend    | Python 3.11, FastAPI              |
| ORM        | SQLAlchemy 2.x                    |
| Database   | SQLite (dev) / PostgreSQL (prod)  |
| AI         | Pluggable providers + rule-based fallback |
| Observability | Structured JSON logs, Prometheus `/metrics` |
| Deployment | Docker Compose, GitHub Actions    |

## Quick Start

### Prerequisites

- Python 3.11+ (`python3 -m venv` working)
- Node.js 18+

### 1. Backend

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

On first start the database schema is created and a demo project is seeded.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

### Or run both

```bash
./start.sh
```

### Or run with Docker (Phase 10)

```bash
docker compose up -d --build
```

Frontend: http://localhost:5173 · Backend docs: http://localhost:8000/api/docs

### Demo account

```
demo@intelligence.app / demo1234
```

## OAuth Login (Phase 9)

To enable "Continue with GitHub", create a GitHub OAuth app
(Settings -> Developer settings -> OAuth Apps) and set:

```bash
export OAUTH_GITHUB_CLIENT_ID=your-client-id
export OAUTH_GITHUB_CLIENT_SECRET=your-client-secret
```

When unset, OAuth is disabled and email/password login is used.

## AI Provider Configuration

The MVP defaults to a deterministic rule-based extractor that needs no API key.
To use a real LLM provider, set environment variables before starting the backend:

```bash
export AI_PROVIDER=openai            # openai | anthropic | gemini
export USER_LLM_API_KEY=your-key
export USER_LLM_BASE_URL=https://api.openai.com/v1   # optional
export USER_LLM_MODEL=gpt-4o-mini                    # optional
```

The provider abstraction guarantees every provider returns the same validated
JSON schema. LLM output never directly writes business data - it passes through
schema validation, business rules, and human confirmation.

## API

Interactive docs at http://localhost:8000/api/docs

| Method | Path                                    | Purpose                |
|--------|-----------------------------------------|------------------------|
| POST   | /api/v1/auth/register                   | Create account         |
| POST   | /api/v1/auth/login                      | Obtain JWT             |
| GET    | /api/v1/auth/oauth/github               | GitHub OAuth start     |
| POST   | /api/v1/auth/oauth/github/callback      | GitHub OAuth exchange  |
| GET    | /api/v1/projects                        | List projects          |
| POST   | /api/v1/projects                        | Create project         |
| GET    | /api/v1/projects/{id}/members           | List members (RBAC)    |
| POST   | /api/v1/projects/{id}/members           | Add member (owner/admin) |
| PATCH  | /api/v1/projects/{id}/members/{userId}  | Change role (owner/admin) |
| DELETE | /api/v1/projects/{id}/members/{userId}  | Remove member (owner/admin) |
| POST   | /api/v1/projects/{id}/discussions       | Create discussion      |
| GET    | /api/v1/discussions/{id}                | Discussion + analysis  |
| POST   | /api/v1/discussions/{id}/analyze        | Run AI extraction      |
| GET    | /api/v1/discussions/{id}/intelligence   | Extracted items        |
| POST   | /api/v1/discussions/{id}/comments       | Add comment            |
| GET    | /api/v1/dashboard/projects/{id}         | Project health         |
| GET    | /api/v1/alerts/projects/{id}            | Proactive alerts       |
| GET    | /api/v1/search?q=                       | Knowledge search       |
| GET    | /api/v1/knowledge/ask?q=                | Evidence-backed answer |
| GET    | /api/v1/github/issues                   | Linked GitHub issues   |
| GET    | /api/v1/audit/logs                      | Audit trail            |
| GET    | /health/live, /health/ready             | Health checks          |
| GET    | /metrics                                | Prometheus metrics     |

See `docs/api/reference.md` for details.

## Tests

```bash
cd backend
.venv/bin/python -m pytest tests/ -q
```

## Documentation

- `docs/product/product-vision.md` - vision and guiding principles
- `docs/product/product-requirements.md` - MVP requirements
- `docs/product/roadmap.md` - phase and release plan
- `docs/product/release-plan.md` - v1.0 release plan and process
- `docs/architecture/overview.md` - system design
- `docs/adr/0001-005-adrs.md` - architecture decision records (foundation)
- `docs/adr/0006-0010-adrs.md` - ADRs for production readiness & launch
- `docs/api/reference.md` - API reference
- `docs/deployment/guide.md` - deployment guide (Docker Compose)

## Repository Layout

```text
backend/
  app/
    api/        REST routes
    core/       security, middleware, observability, reliability, ai_safety
    models/     SQLAlchemy models
    schemas/    Pydantic schemas
    services/   AI providers, extraction pipeline, dashboard, oauth
  tests/
frontend/
  src/
    api/        API client
    components/ shared UI
    pages/      application screens
docs/
```
