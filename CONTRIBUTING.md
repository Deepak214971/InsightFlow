# Contributing

Thank you for contributing to the Collaboration Intelligence Platform.

## Code of Conduct

This project follows the [Code of Conduct](CODE_OF_CONDUCT.md). By participating,
you agree to uphold it.

## How to Contribute

1. Fork the repository.
2. Create a feature branch: `git checkout -b feat/your-change`
3. Make your changes following the project conventions.
4. Run the checks below.
5. Open a pull request against `main`.

## Development Setup

### Backend

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Checks

```bash
# Backend tests
cd backend && .venv/bin/python -m pytest tests/ -q

# Frontend type-check and build
cd frontend && npm run build
```

All pull requests must pass the CI workflow.

## Style Guide

- Python: PEP 8, type hints on public functions.
- TypeScript: strict mode is enabled; do not disable it.
- No commented-out dead code or leftover debug logging.
- Every new feature must include tests.

## Architecture Notes

- AI provider output is untrusted. New extraction logic must pass through
  schema validation and business rules before touching the database.
- Keep the service layer free of HTTP concerns; routes stay thin.
