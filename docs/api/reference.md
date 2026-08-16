# API Reference

Base URL: `/api/v1` · Auth: `Authorization: Bearer <jwt>` · Docs: `/api/docs`

All business endpoints require a JWT. Some endpoints return `501` when a
feature is not configured (e.g. OAuth).

## Authentication

### Register

`POST /auth/register`

```json
{ "email": "user@example.com", "password": "password123", "full_name": "Jane" }
```

### Login

`POST /auth/login`

```json
{ "email": "user@example.com", "password": "password123" }
```

Response:

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "user": { "id": 1, "email": "user@example.com", "full_name": "Jane", "created_at": "..." }
}
```

### OAuth (Phase 9)

| Method | Path                              | Description                     |
|--------|-----------------------------------|---------------------------------|
| GET    | `/auth/oauth/github?redirect_uri=`| Returns `{ authorize_url }`     |
| POST   | `/auth/oauth/github/callback`     | Exchange code for a JWT         |
| GET    | `/auth/oauth/google?redirect_uri=`| Returns `{ authorize_url }`     |
| POST   | `/auth/oauth/google/callback`     | Exchange code for a JWT         |

Callback body: `{ "code": "...", "state": "...", "redirect_uri": "..." }`.

`state` is single-use and expires after 10 minutes (CSRF protection). Each
provider requires its own client id/secret pair
(`OAUTH_GITHUB_*` / `OAUTH_GOOGLE_*`) to be configured, otherwise returns
`501`.

## Projects & Members

| Method | Path                                      | Description               |
|--------|-------------------------------------------|---------------------------|
| GET    | `/projects`                                | List my projects          |
| POST   | `/projects`                                | Create project            |
| GET    | `/projects/{id}`                           | Project detail            |
| GET    | `/projects/{id}/discussions`               | List discussions          |
| GET    | `/projects/{id}/tags`                      | List project tags         |
| GET    | `/projects/{id}/members`                   | List members (any member) |
| POST   | `/projects/{id}/members`                   | Add member (owner/admin)  |
| PATCH  | `/projects/{id}/members/{userId}`          | Change role (owner/admin) |
| DELETE | `/projects/{id}/members/{userId}`          | Remove member (owner/admin) |

Member role values: `owner`, `admin`, `member`. The project owner cannot be
demoted or removed. Non-member requests to any project endpoint return `403`
(tenant isolation).

## Discussions & Intelligence

| Method | Path                                        | Description                      |
|--------|---------------------------------------------|----------------------------------|
| POST   | `/projects/{id}/discussions`                | Create discussion (with tags)    |
| GET    | `/discussions/{id}`                         | Discussion + analysis            |
| POST   | `/discussions/{id}/analyze`                 | Run AI extraction                |
| GET    | `/discussions/{id}/intelligence`            | Extracted intelligence items     |
| POST   | `/discussions/{id}/comments`                | Add comment                      |
| GET    | `/discussions/{id}/comments`                | List comments                    |
| POST   | `/intelligence/{itemId}/confirm`            | Confirm/reject draft (`confirmed`/`rejected`) |

`POST /discussions/{id}/analyze` accepts an optional `Idempotency-Key` header;
replaying the same key returns the stored result without re-running
extraction. Extraction output is validated against a strict schema, deduplicated,
confidence-scored, and stored as `draft` until human confirmation.

## Dashboard, Alerts & Knowledge

| Method | Path                          | Description                    |
|--------|-------------------------------|--------------------------------|
| GET    | `/dashboard/projects/{id}`    | Project health + action center + decision log |
| GET    | `/alerts/projects/{id}`       | Proactive alerts               |
| GET    | `/search?q=`                  | Full-text search (scoped to my projects) |
| GET    | `/knowledge/ask?q=`           | Evidence-backed answer         |
| GET    | `/github/issues`              | Linked GitHub issues (scoped)  |
| GET    | `/audit/logs`                 | Audit trail (scoped)           |

Search, knowledge, GitHub issues, and audit logs are all scoped to the caller's
projects (tenant isolation).

## Operational (Phase 9)

| Method | Path          | Description                                      |
|--------|---------------|--------------------------------------------------|
| GET    | `/health`     | Liveness summary                                 |
| GET    | `/health/live`| Liveness: process is serving                      |
| GET    | `/health/ready`| Readiness: database reachable                    |
| GET    | `/metrics`    | Prometheus text-format metrics (requests, latency, AI cost) |

## Errors

```json
{ "detail": "Not a member of this project" }
```

| Status | Meaning                                  |
|--------|------------------------------------------|
| 400    | Invalid request body / bad state         |
| 401    | Missing or invalid token                 |
| 403    | Not a member / insufficient role         |
| 404    | Resource not found                       |
| 409    | Conflict (duplicate email / member)      |
| 429    | Rate limit exceeded                      |
| 501    | Feature not configured (e.g. OAuth)      |
