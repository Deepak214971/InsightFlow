# System Architecture Overview

## High-Level Architecture

```text
                 +---------------------+
                 |      Frontend       |
                 |  React + TypeScript |
                 +----------+----------+
                            |
                            |  HTTP / REST (JSON)
                 +----------v----------+
                 |      API Layer      |
                 |    FastAPI (ASGI)   |
                 +----------+----------+
                            |
          +-----------------+-----------------+
          |                 |                 |
+---------v---------+ +-----v----------+ +----v------------+
|  Collaboration    | |  AI Intelligence| |   Notification  |
|     Service       | |     Engine      | |     Service     |
+---------+---------+ +-----+----------+ +-----------------+
          |                 |
          +--------+--------+
                   |
        +----------v----------+
        |   Knowledge Store    |
        |  (SQLAlchemy + SQL)  |
        +---------------------+
```

## Technology Stack

| Layer          | Technology                    | Role                                    |
|----------------|-------------------------------|-----------------------------------------|
| Frontend       | React 18, TypeScript, Vite    | Single-page application                 |
| Backend        | Python 3.11, FastAPI          | REST API, auth, business logic          |
| ORM            | SQLAlchemy 2.x                | Data access (dialect-agnostic)          |
| Database       | SQLite (MVP) / PostgreSQL     | Persistence, full-text search           |
| Vector Search  | pgvector (later phase)        | Semantic retrieval                      |
| Background     | Celery + Redis (later phase)  | Async extraction, notifications         |
| AI Providers   | OpenAI / Anthropic / Gemini   | Structured intelligence extraction      |
| Deployment     | Docker, GitHub Actions        | Containerization, CI/CD                 |

> **MVP note:** The MVP runs on SQLite and executes AI extraction inline via
> FastAPI `BackgroundTasks`. The code is structured so switching to PostgreSQL,
> Redis, and Celery is a configuration change, not a rewrite.

## Core Data Model

```text
Organization
    +-- User (membership, role)
    +-- Project
         +-- Discussion
         |    +-- Message
         |    +-- IntelligenceItem (Action | Decision | Risk | Dependency | Question)
         +-- GithubSync (repo/issue links, later phase)
```

## API Design

REST over JSON, JWT bearer auth. Versioned under `/api/v1`.

| Method | Path                                | Purpose                        |
|--------|-------------------------------------|--------------------------------|
| POST   | /api/v1/auth/register               | Create account                 |
| POST   | /api/v1/auth/login                  | Obtain JWT                     |
| GET    | /api/v1/projects                    | List projects                  |
| POST   | /api/v1/projects                    | Create project                 |
| GET    | /api/v1/projects/{id}               | Project detail                 |
| POST   | /api/v1/projects/{id}/discussions   | Create discussion (with tags)  |
| GET    | /api/v1/discussions/{id}            | Discussion + analysis          |
| POST   | /api/v1/discussions/{id}/analyze    | Trigger AI extraction          |
| GET    | /api/v1/discussions/{id}/intelligence | Extract intelligence objects |
| POST   | /api/v1/discussions/{id}/comments   | Add comment (Phase 1)          |
| POST   | /api/v1/intelligence/{id}/confirm   | Human confirmation             |
| GET    | /api/v1/dashboard/health            | Project health summary         |
| GET    | /api/v1/alerts/projects/{id}        | Proactive alerts (Phase 6)     |
| GET    | /api/v1/search?q=                   | Knowledge search (Phase 5)     |
| GET    | /api/v1/knowledge/ask?q=            | Evidence-backed answers        |
| GET    | /api/v1/github/issues               | Linked GitHub issues (Phase 4) |
| GET    | /api/v1/audit/logs                  | Audit trail (Phase 9)          |

## AI Extraction Pipeline

```text
Message text
    +-> Preprocessing (trim, normalize)
    +-> LLM call (provider abstraction)
    +-> Structured JSON (typed schema)
    +-> Schema validation (Pydantic)
    +-> Business rules + confidence scoring
    +-> Human confirmation (draft -> confirmed)
    +-> Knowledge store
```

### Design Principle

LLM output never directly mutates business data. Every extraction passes through:

1. Schema validation
2. Business rules (dedup, confidence threshold, entity checks)
3. Human confirmation

## Security

- Passwords hashed with bcrypt (via `passlib`)
- JWT access tokens with short expiry
- RBAC on organization/project level (`owner`, `admin`, `member`)
- SQL injection safe via SQLAlchemy parameterized queries
- No secrets in code; all via environment variables
- Fixed-window rate limiting per client IP
- Request-ID propagation and audit logging of every mutation

## Observability

- Structured JSON logging (`structlog` style, plain module for MVP)
- Per-request request IDs
- AI cost/usage counters persisted per extraction
- Health endpoint for uptime checks
