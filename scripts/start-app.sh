#!/usr/bin/env bash
# Start API + Vite dev server (two terminals worth in one script)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"

cleanup() {
  [[ -n "${BACKEND_PID:-}" ]] && kill "$BACKEND_PID" 2>/dev/null || true
  [[ -n "${FRONTEND_PID:-}" ]] && kill "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

source "$BACKEND/.venv/bin/activate"
cd "$BACKEND"
python run.py &
BACKEND_PID=$!

sleep 2
cd "$FRONTEND"
export VITE_API_URL=http://127.0.0.1:8765
npm run dev &
FRONTEND_PID=$!

echo "API:      http://127.0.0.1:8765/docs"
echo "UI:       http://localhost:5173"
echo "Press Ctrl+C to stop."
wait
