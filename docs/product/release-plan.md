# Release Plan

The platform ships on a versioned release train. Every tag `v*` is
automatically tested and published by `.github/workflows/release.yml`.

| Version | Contents                                   | Status  |
|---------|--------------------------------------------|---------|
| v0.1    | Authentication + discussions               | Shipped |
| v0.2    | AI extraction (validation, confidence)     | Shipped |
| v0.3    | Dashboard (health, action center, decisions)| Shipped |
| v0.4    | GitHub integration                         | Shipped |
| v0.5    | Knowledge engine (search + Q&A)            | Shipped |
| v0.6    | Proactive intelligence (alerts)            | Shipped |
| v1.0    | Production release (Phase 9 + 10)          | Current |

## v1.0 Scope

Phase 9 (production readiness):

- Security: OAuth (GitHub), RBAC member management, audit logs, rate limiting,
  tenant isolation.
- Reliability: retries, idempotency keys, liveness/readiness health checks.
- Observability: structured JSON logging, `/metrics`, AI cost tracking.
- AI safety: prompt injection protection, confidence scoring, output
  validation, human approval workflows.

Phase 10 (public launch):

- Containerized deployment (Docker Compose + PostgreSQL).
- Automated CI and release pipelines.
- Deployment, API reference, and architecture documentation.

## Cut a Release

```bash
# Bump CHANGELOG.md under a new [x.y.z] heading, commit, then tag:
git tag -a v1.0.0 -m "v1.0.0"
git push origin main --tags
```

The release workflow runs the full backend test suite and frontend build before
creating the GitHub release.

## Post-Launch Roadmap

- Phase 7 integrations: Teams / Slack / Jira connectors.
- pgvector semantic search over the knowledge store.
- Multi-instance support (Redis-backed idempotency + rate limiting).
