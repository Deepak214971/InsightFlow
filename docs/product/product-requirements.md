# Product Requirements (MVP)

## Scope

A runnable MVP demonstrating the full intelligence loop:

```text
Login -> Create Project -> Create Discussion -> AI Analysis
   -> Detect Action/Risk/Decision/Dependency -> Dashboard
```

## Functional Requirements

### F1. Authentication
- F1.1 Email + password registration
- F1.2 Login issuing a JWT access token
- F1.3 Password hashing (bcrypt)

### F2. Projects
- F2.1 Authenticated user can create a project
- F2.2 List projects the user belongs to
- F2.3 Project detail with discussion count and health summary

### F3. Discussions
- F3.1 Create a discussion within a project (title + body)
- F3.2 Fetch a discussion with its source text and metadata

### F4. AI Extraction
- F4.1 Trigger extraction on a discussion's body text
- F4.2 Extract intelligence objects: Action, Decision, Risk, Dependency, Question
- F4.3 Each object has: type, summary, owner (where applicable), deadline,
      confidence, source, status
- F4.4 Extraction runs through a provider abstraction; a rule-based fallback
      works without any API key so the MVP is fully runnable
- F4.5 LLM output is validated against a strict schema before persistence
- F4.6 Low-confidence items are marked `draft` and require confirmation

### F5. Dashboard
- F5.1 Project health: green/yellow/red indicators for schedule, dependencies,
      risks, team activity
- F5.2 Action center: open/overdue/in-progress/pending actions with owner + due date
- F5.3 Decision log: decisions with reason, participants, and source

### F6. GitHub Integration (stub)
- F6.1 Link a discussion to a GitHub issue reference
- F6.2 List linked issues with risk/age info (Phase 4 foundation)

## Non-Functional Requirements

- N1: API returns consistent JSON error envelopes
- N2: JWT auth on all business endpoints
- N3: Startup creates schema and seeds a demo project
- N4: Single-command startup (frontend proxy to backend)
- N5: Code structured so PostgreSQL/Redis/Celery can replace SQLite/inline processing

## Out of Scope for MVP

- OAuth, SSO, org/team management (Phase 1 later items)
- Notifications, mentions, attachments
- GitHub write-back / issue creation
- Vector search
