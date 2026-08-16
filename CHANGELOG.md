# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Social login via Google OAuth alongside GitHub (provider-agnostic
  `oauth.py`, `OAUTH_GOOGLE_CLIENT_ID` / `OAUTH_GOOGLE_CLIENT_SECRET`).
- "Continue with Google" / "Continue with GitHub" buttons on the login page.

## [1.0.0] - 2026-08-12

### Added

- Phase 9 - Production readiness:
  - Security: GitHub OAuth login (config-driven), RBAC member management
    endpoints (add/change role/remove, owner/admin enforced), and full
    tenant isolation for search, knowledge, audit logs, GitHub issues, and
    discussion endpoints.
  - Reliability: exponential-backoff retries for LLM providers,
    `Idempotency-Key` support on analysis, and liveness/readiness health
    checks with a database probe.
  - Observability: structured JSON logging, a Prometheus-format `/metrics`
    endpoint (requests, latency, errors, rate-limit rejections), and AI
    cost/usage tracking.
  - AI safety: prompt-injection sanitization before LLM calls, on top of the
    existing schema validation, confidence scoring, and human approval flow.
- Phase 10 - Public launch:
  - v1.0 release: Dockerfiles for backend and frontend, docker-compose with
    PostgreSQL, CI release workflow, deployment guide, API reference, and
    new architecture decision records (ADR-006 through ADR-010).
  - Frontend: project members management panel, system status page
    (liveness/readiness/metrics), and "Continue with GitHub" on login.

## [0.6.0] - 2026-08-11

### Added

- Phase 1 collaboration: comments on discussions, project-scoped tags.
- Phase 4 GitHub intelligence: issue ingestion service with risk-level
  assessment and suggested owners; seeded sample when no token is configured.
- Phase 5 knowledge intelligence: full-text search and evidence-backed
  question answering over discussions and intelligence items.
- Phase 6 proactive intelligence: deadline/overdue monitoring, dependency and
  risk alerts, GitHub issue risk surfacing, and decision-conflict detection.
- Phase 8 open-source maturity: LICENSE, CONTRIBUTING, CODE_OF_CONDUCT,
  SECURITY, CHANGELOG, CI workflow, issue templates, and PR template.
- Phase 9 production readiness: request-ID middleware, fixed-window rate
  limiting, and audit logging of mutations.

## [0.1.0] - 2026-08-11

### Added

- Authentication: registration, login, JWT bearer tokens, bcrypt hashing.
- Projects with RBAC membership (owner/admin/member).
- Discussions with AI analysis.
- AI extraction pipeline: provider abstraction (rule-based fallback, OpenAI,
  Anthropic, Gemini compatible), schema validation, confidence scoring, and
  human confirmation workflow.
- Executive dashboard: project health, action center, decision log.
- Seed demo project and account.
