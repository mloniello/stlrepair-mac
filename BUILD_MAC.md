# Build STL Repair.app (macOS)

## Requirements

- macOS 11+ (Apple Silicon or Intel)
- Python **3.10–3.12** (3.11 recommended for Open3D)
- Node.js 18+
- Xcode Command Line Tools: `xcode-select --install`

## Build steps

```bash
git clone https://github.com/mloniello/stlrepair-mac.git
cd stlrepair-mac
chmod +x scripts/*.sh
./scripts/setup-dev.sh
./scripts/build-mac.sh
```

Result: **`backend/dist/STL Repair.app`**

Install by dragging to **Applications**.

## Gatekeeper (unsigned app)

macOS may block the first launch:

1. Right-click **STL Repair.app** → **Open**
2. Confirm **Open** in the dialog

Or: **System Settings → Privacy & Security → Open Anyway**

## Code signing (optional)

```bash
codesign --deep --force --sign "Developer ID Application: Your Name" "backend/dist/STL Repair.app"
```

## Why build on Mac only?

PyInstaller bundles native libraries (numpy, pymeshfix, open3d) per OS/architecture. A `.app` must be produced on macOS; it cannot be built from Windows.

## Logs

Startup log: `~/Library/Application Support/STLRepair/startup.log`
