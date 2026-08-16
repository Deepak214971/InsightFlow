# Security Policy

## Reporting a Vulnerability

We take security seriously. If you discover a security vulnerability in this
project, please report it privately rather than through a public issue.

Send details to the maintainers via a private channel (for example, GitHub
security advisories under *Security* > *Report a vulnerability*).

Please include:

- The affected component and version
- Steps to reproduce
- Impact description

We will acknowledge reports within 5 business days and work on a fix before
disclosing details publicly.

## Security Principles

This project follows these security practices:

- **Secrets**: Never commit API keys, tokens, or passwords. All secrets come
  from environment variables.
- **AI output is untrusted**: LLM provider output passes through schema
  validation and business rules before persisting to the database.
- **Authentication**: Passwords are hashed with bcrypt; access tokens are short
  lived JWTs signed with HS256.
- **Authorization**: Project membership (RBAC) is enforced server-side on every
  project-scoped route.
- **SQL safety**: All queries are parameterized through SQLAlchemy.
- **Rate limiting**: Global fixed-window rate limiting protects the API.
- **Audit logging**: Mutations are recorded for traceability.

## Supported Versions

Only the latest release on `main` receives security fixes.

## Dependency Management

Dependencies are pinned in `backend/requirements.txt` and `frontend/package.json`.
Run dependency update checks regularly and review for known vulnerabilities.
