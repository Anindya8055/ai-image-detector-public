#!/usr/bin/env bash
# One-command startup for AI Image Detector (macOS/Linux/Git Bash).
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

# --- Backend setup ---
if [ ! -d "venv" ]; then
  echo "Creating Python virtual environment..."
  python3 -m venv venv
fi

if [ -f "venv/bin/python" ]; then
  VENV_PY="venv/bin/python"
else
  VENV_PY="venv/Scripts/python.exe"
fi

echo "Installing backend dependencies..."
"$VENV_PY" -m pip install --upgrade pip >/dev/null
"$VENV_PY" -m pip install -r backend/requirements.txt

echo "Initializing database..."
export PYTHONPATH="$ROOT_DIR"
"$VENV_PY" -m backend.database.init_db

# --- Frontend setup ---
if [ ! -d "frontend/node_modules" ]; then
  echo "Installing frontend dependencies..."
  (cd frontend && npm install)
fi

# --- Run both concurrently ---
echo "Starting backend (http://127.0.0.1:8000) and frontend (http://127.0.0.1:5173)..."

"$VENV_PY" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload &
BACKEND_PID=$!

(cd frontend && npm run dev) &
FRONTEND_PID=$!

trap 'kill $BACKEND_PID $FRONTEND_PID 2>/dev/null' EXIT INT TERM

wait $BACKEND_PID $FRONTEND_PID
