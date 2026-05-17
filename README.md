# STL Repair (macOS)

macOS port of **STL Repair** — import, analyze, repair, preview, and export STL meshes for 3D printing.

Same features as the [Windows version](https://github.com/mloniello/stlrepair): repair pipeline, side-by-side preview, repair-complete dialog, batch mode, presets, and JSON reports.

**Stack:** Python (FastAPI, trimesh, pymeshfix, open3d) · React + Three.js · PyInstaller → `STL Repair.app`

![Platform](https://img.shields.io/badge/platform-macOS-lightgrey)
![Python](https://img.shields.io/badge/python-3.10--3.12-green)

## Features

- Drag-and-drop STL import (single or batch)
- Model statistics and **Minimal / Standard / Aggressive** repair
- 3D preview (side-by-side by default), wireframe, orbit controls
- Repair-complete dialog with before/after stats + export
- Packaged **STL Repair.app** with startup splash

User data: `~/Library/Application Support/STLRepair/data`

## Quick start (development)

### Prerequisites

| Tool | Install |
|------|---------|
| Python 3.10–3.12 | `brew install python@3.11` |
| Node.js 18+ | `brew install node` |

### Setup

```bash
git clone https://github.com/mloniello/stlrepair-mac.git
cd stlrepair-mac
chmod +x scripts/*.sh
./scripts/setup-dev.sh
```

### Run

```bash
./scripts/start-app.sh
```

Or two terminals:

```bash
./scripts/run-backend.sh
./scripts/run-frontend.sh
```

Open http://localhost:5173

## Build `STL Repair.app`

**Must be built on a Mac** (PyInstaller cannot cross-compile macOS apps from Windows).

```bash
./scripts/build-mac.sh
```

Output: `backend/dist/STL Repair.app`

- First run: **Right-click → Open** if Gatekeeper blocks an unsigned build.
- Optional: sign with `codesign` and notarize for distribution.

See [BUILD_MAC.md](BUILD_MAC.md).

## Project structure

```
stlrepair-mac/
├── backend/           # FastAPI + mesh repair + launcher
├── frontend/          # React UI (shared with Windows port)
├── scripts/           # setup-dev.sh, build-mac.sh, start-app.sh
└── README.md
```

## Repair pipeline

Same as Windows — see [stlrepair](https://github.com/mloniello/stlrepair#repair-pipeline).

## Related repositories

| Repo | Platform |
|------|----------|
| [mloniello/stlrepair](https://github.com/mloniello/stlrepair) | Windows (.exe) |
| [mloniello/stlrepair-mac](https://github.com/mloniello/stlrepair-mac) | macOS (.app) |

## License

MIT — see [LICENSE](LICENSE).
