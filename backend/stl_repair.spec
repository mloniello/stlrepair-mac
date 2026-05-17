# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec: single-file STL Repair desktop EXE
# Build via: scripts\build-exe.ps1

import sys
from pathlib import Path

block_cipher = None
backend = Path(SPEC).resolve().parent
web_dir = backend / "web"
redist_dir = backend / "resources" / "redist"

datas = []
if web_dir.is_dir():
    datas.append((str(web_dir), "web"))
if redist_dir.is_dir():
    for f in redist_dir.iterdir():
        if f.is_file():
            datas.append((str(f), "redist"))

hiddenimports = [
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "uvicorn.lifespan.off",
    "email_validator",
    "multipart",
    "trimesh.exchange.stl",
    "trimesh.exchange",
    "pymeshfix",
    "open3d",
    "tkinter",
    "tkinter.ttk",
]

# Collect heavy native packages when present.
from PyInstaller.utils.hooks import collect_all

binaries = []
for pkg in ("trimesh", "numpy", "pymeshfix"):
    try:
        tmp = collect_all(pkg)
        datas += tmp[0]
        binaries += tmp[1]
        hiddenimports += tmp[2]
    except Exception:
        pass

try:
    tmp = collect_all("open3d")
    datas += tmp[0]
    binaries += tmp[1]
    hiddenimports += tmp[2]
except Exception:
    pass

a = Analysis(
    [str(backend / "launcher.py")],
    pathex=[str(backend)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[str(backend / "pyi_rth_splash.py")],
    excludes=["matplotlib", "pytest"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="STLRepair",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(backend / "resources" / "app.ico") if (backend / "resources" / "app.ico").is_file() else None,
)
