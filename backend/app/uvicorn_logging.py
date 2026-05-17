"""
Minimal logging config for uvicorn inside a PyInstaller EXE.

Uvicorn's DefaultFormatter/AccessFormatter often fail when frozen.
Use standard logging.Formatter and use_colors=None on uvicorn.Config.
"""

from __future__ import annotations

import copy

# Mirrors uvicorn.config.LOGGING_CONFIG but with stdlib formatters only.
UVICORN_LOG_CONFIG: dict = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "()": "logging.Formatter",
            "fmt": "%(levelname)s %(message)s",
        },
        "access": {
            "()": "logging.Formatter",
            "fmt": "%(levelname)s %(message)s",
        },
    },
    "handlers": {
        "default": {
            "formatter": "default",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stderr",
        },
        "access": {
            "formatter": "access",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stderr",
        },
    },
    "loggers": {
        "uvicorn": {"handlers": ["default"], "level": "WARNING", "propagate": False},
        "uvicorn.error": {"level": "WARNING"},
        "uvicorn.access": {"handlers": ["access"], "level": "WARNING", "propagate": False},
    },
}


def configure_root_logging(level: int = 20) -> None:
    """Single basic setup for app code (INFO=20, WARNING=30)."""
    import logging
    import sys

    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stderr,
        force=True,
    )


def frozen_safe_log_config() -> dict:
    """Return a copy so uvicorn cannot mutate the module-level dict unexpectedly."""
    return copy.deepcopy(UVICORN_LOG_CONFIG)
