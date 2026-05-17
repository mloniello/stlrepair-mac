#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/frontend"
export VITE_API_URL="${VITE_API_URL:-http://127.0.0.1:8765}"
npm run dev
