# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec: macOS STL Repair.app bundle
# Build on a Mac: ./scripts/build-mac.sh

import sys
from pathlib import Path

block_cipher = None
backend = Path(SPEC).resolve().parent
web_dir = backend / "web"

datas = []
if web_dir.is_dir():
    datas.append((str(web_dir), "web"))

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
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="STLRepair",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=True,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="STLRepair",
)

icon = backend / "resources" / "app.icns"
app = BUNDLE(
    coll,
    name="STL Repair.app",
    icon=str(icon) if icon.is_file() else None,
    bundle_identifier="com.stlrepair.app",
    info_plist={
        "CFBundleName": "STL Repair",
        "CFBundleDisplayName": "STL Repair",
        "CFBundleVersion": "1.0.0",
        "CFBundleShortVersionString": "1.0.0",
        "NSHighResolutionCapable": True,
    },
)
