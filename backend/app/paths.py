"""Resolve bundle, static web, and user data directories (dev vs frozen app)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "STLRepair"
APP_VERSION = "1.0.0"


def is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def bundle_dir() -> Path:
    """PyInstaller extract dir (_MEIPASS) or backend root in development."""
    if is_frozen():
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def user_data_root() -> Path:
    """Persistent per-user storage (uploads, repaired meshes, presets)."""
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    return base / APP_NAME


def data_dir() -> Path:
    d = user_data_root() / "data"
    d.mkdir(parents=True, exist_ok=True)
    (d / "uploads").mkdir(exist_ok=True)
    (d / "repaired").mkdir(exist_ok=True)
    (d / "presets").mkdir(exist_ok=True)
    return d


def static_web_dir() -> Path | None:
    web = bundle_dir() / "web"
    if web.is_dir() and (web / "index.html").is_file():
        return web
    return None


def install_cache_dir() -> Path:
    d = user_data_root() / "cache" / APP_VERSION
    d.mkdir(parents=True, exist_ok=True)
    return d
