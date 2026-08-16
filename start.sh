#!/usr/bin/env bash
set -euo pipefail

# Start backend server in background
cd backend
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Start frontend server (this will be the exposed port)
cd ../frontend
npm run dev

# Cleanup on exit
trap 'kill "$BACKEND_PID"' EXIT
