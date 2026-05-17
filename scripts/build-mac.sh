#!/usr/bin/env bash
# Build STL Repair.app on macOS (must run on a Mac with Apple Silicon or Intel)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
WEB_OUT="$BACKEND/web"
APP_OUT="$BACKEND/dist/STL Repair.app"

if [[ "$(uname)" != "Darwin" ]]; then
  echo "ERROR: This script must run on macOS."
  exit 1
fi

echo "=== 1/4 Build React frontend ==="
cd "$FRONTEND"
npm install
export VITE_API_URL=""
npm run build

echo "=== 2/4 Copy web assets ==="
rm -rf "$WEB_OUT"
cp -R "$FRONTEND/dist" "$WEB_OUT"

echo "=== 3/4 Python venv + PyInstaller ==="
cd "$BACKEND"
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements-build.txt

echo "=== 4/4 PyInstaller (.app bundle) ==="
pyinstaller --noconfirm stl_repair_mac.spec

if [[ -d "$APP_OUT" ]]; then
  echo ""
  echo "SUCCESS: $APP_OUT"
  echo "Copy to Applications or double-click from Finder."
  echo "First launch: right-click → Open if Gatekeeper blocks unsigned build."
else
  echo "Build failed."
  exit 1
fi
