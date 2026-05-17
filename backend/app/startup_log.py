"""Write startup diagnostics to a user-visible log file."""

from __future__ import annotations

import traceback
from datetime import datetime, timezone
from pathlib import Path

from app.paths import user_data_root

_LOG_PATH: Path | None = None


def log_path() -> Path:
    global _LOG_PATH
    if _LOG_PATH is None:
        root = user_data_root()
        root.mkdir(parents=True, exist_ok=True)
        _LOG_PATH = root / "startup.log"
    return _LOG_PATH


def log(message: str) -> None:
    line = f"{datetime.now(timezone.utc).isoformat()} {message}\n"
    try:
        with log_path().open("a", encoding="utf-8") as f:
            f.write(line)
    except OSError:
        pass


def log_exception(context: str, exc: BaseException) -> None:
    log(f"ERROR [{context}]: {exc}")
    log(traceback.format_exc())
