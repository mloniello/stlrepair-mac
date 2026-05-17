"""
macOS dependency checks for STL Repair.

No Windows redistributables; optional Xcode CLI tools notice for building from source.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    ProgressCallback = Callable[[float, str, str], None]

logger = logging.getLogger(__name__)


def show_message_box(title: str, text: str) -> None:
    """Native alert on macOS via AppleScript."""
    if sys.platform == "darwin":
        try:
            safe_title = title.replace('"', '\\"')
            safe_text = text.replace('"', '\\"').replace("\n", "\\n")
            script = f'display alert "{safe_title}" message "{safe_text}" as warning'
            subprocess.run(["osascript", "-e", script], check=False)
            return
        except Exception:
            pass
    print(f"{title}: {text}", file=sys.stderr)


def _xcode_clt_available() -> bool:
    return shutil.which("xcode-select") is not None and Path(
        "/Library/Developer/CommandLineTools"
    ).exists()


def ensure_dependencies(
    *,
    use_webview: bool = False,
    on_progress: "ProgressCallback | None" = None,
) -> bool:
    del use_webview

    def report(p: float, msg: str, detail: str = "") -> None:
        if on_progress:
            on_progress(p, msg, detail)

    if sys.platform != "darwin":
        report(65, "Dependencies ready", "")
        return True

    report(12, "Checking macOS environment…", "")

    if _xcode_clt_available():
        report(25, "Developer tools: OK", "")
    else:
        report(
            22,
            "Xcode Command Line Tools not detected",
            "Install with: xcode-select --install (optional for running the app)",
        )

    report(65, "Ready", "")
    return True
