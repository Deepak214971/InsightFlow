# Deployment Guide

## Overview

The platform deploys as a containerized stack:

| Service  | Image                | Exposed Port |
|----------|----------------------|--------------|
| Frontend | `frontend/Dockerfile`| 5173 (nginx) |
| Backend  | `backend/Dockerfile` | 8000         |
| Database | `postgres:16-alpine` | internal     |

## Quick Start (Docker Compose)

```bash
# 1. Configure secrets
export SECRET_KEY="$(openssl rand -hex 32)"

# 2. Bring the stack up
docker compose up -d --build

# 3. Verify health
curl http://localhost:8000/health/ready
```

The frontend is served on `http://localhost:5173` and proxies `/api`, `/health`,
and `/metrics` to the backend. The backend exposes `/api/docs` for interactive
API documentation.

## Environment Variables

| Variable                    | Default                    | Purpose                              |
|-----------------------------|----------------------------|--------------------------------------|
| `SECRET_KEY`                | `change-me-in-production`  | JWT signing secret. **Must change.** |
| `DATABASE_URL`              | SQLite (dev)               | PostgreSQL in production             |
| `AI_PROVIDER`               | `rule`                     | `rule` / `openai` / `anthropic` / `gemini` |
| `USER_LLM_API_KEY`          | empty                      | LLM provider key                     |
| `USER_LLM_BASE_URL`         | provider default           | OpenAI-compatible base URL           |
| `USER_LLM_MODEL`            | provider default           | Model id                             |
| `GITHUB_TOKEN`              | empty                      | GitHub API token for issue sync      |
| `GITHUB_REPO`               | empty                      | Repo to ingest (e.g. `owner/repo`)   |
| `OAUTH_GITHUB_CLIENT_ID`    | empty                      | Enables "Sign in with GitHub"        |
| `OAUTH_GITHUB_CLIENT_SECRET`| empty                      | GitHub OAuth secret                  |
| `OAUTH_GOOGLE_CLIENT_ID`    | empty                      | Enables "Sign in with Google"        |
| `OAUTH_GOOGLE_CLIENT_SECRET`| empty                      | Google OAuth secret                  |
| `LOG_JSON`                  | `true`                     | Structured JSON logs                 |
| `METRICS_ENABLED`           | `true`                     | Expose `/metrics`                    |

## Production Hardening Checklist

- [ ] Set a strong `SECRET_KEY` (not the default).
- [ ] Use PostgreSQL (provided by docker-compose) instead of SQLite.
- [ ] Terminate TLS at the ingress (nginx/caddy/cloud LB).
- [ ] Restrict CORS origins (`CORS_ORIGINS`) to your domain.
- [ ] Enable OAuth and disable weak passwords if desired.
- [ ] Enable CI and automated releases via `.github/workflows`.
- [ ] Monitor `/metrics` (requests, latency, AI cost) in your observability stack.
- [ ] Follow `SECURITY.md` for vulnerability reporting.

## Scaling Notes

The MVP is a single-process app: in-memory rate limiting, idempotency, and
AI provider metrics live in-process. For horizontal scaling:

1. Move the idempotency store to Redis (swap `IdempotencyStore`).
2. Run the fixed-window rate limiter in Redis.
3. Use multiple uvicorn workers or gunicorn; keep SQLite only for single-node.
4. Add Celery workers for long-running extraction if provider latency grows.

## Upgrades & Releases

Releases are versioned (`v*` tags) and published automatically by the
`release.yml` GitHub Actions workflow, which runs the full test suite before
cutting the release. See `CHANGELOG.md` for version history.
