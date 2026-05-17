#!/usr/bin/env bash
# One-time development setup for macOS
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"

echo "=== Python backend ==="
cd "$BACKEND"
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-build.txt

echo "=== Frontend ==="
cd "$FRONTEND"
if ! command -v npm &>/dev/null; then
  echo "ERROR: Install Node.js from https://nodejs.org/ or: brew install node"
  exit 1
fi
npm install

echo "=== Root (optional Tauri CLI) ==="
cd "$ROOT"
npm install 2>/dev/null || true

echo ""
echo "Done. Run:"
echo "  ./scripts/start-app.sh"
echo "  or: ./scripts/run-backend.sh  +  ./scripts/run-frontend.sh"
