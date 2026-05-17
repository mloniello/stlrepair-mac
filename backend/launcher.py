"""
STL Repair — macOS launcher.

Startup splash, local FastAPI server, opens UI in browser app window.
"""

from __future__ import annotations

import logging
import multiprocessing
import os
import socket
import sys
import threading
import time
import webbrowser

multiprocessing.freeze_support()

from app.uvicorn_logging import configure_root_logging

configure_root_logging(logging.INFO)
logger = logging.getLogger("stl_repair.launcher")

_server_error: list[str] = []


def find_free_port(host: str = "127.0.0.1") -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return s.getsockname()[1]


def wait_for_server(url: str, timeout: float = 5.0) -> bool:
    import urllib.error
    import urllib.request

    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def run_server(host: str, port: int) -> None:
    from app.startup_log import log, log_exception

    try:
        import uvicorn
        from app.main import app
        from app.uvicorn_logging import frozen_safe_log_config

        log(f"Starting uvicorn on {host}:{port}")
        config = uvicorn.Config(
            app,
            host=host,
            port=port,
            log_level="warning",
            access_log=False,
            loop="asyncio",
            log_config=frozen_safe_log_config(),
            use_colors=None,
        )
        uvicorn.Server(config).run()
    except Exception as exc:
        log_exception("run_server", exc)
        _server_error.append(str(exc))
        raise


def bootstrap(update) -> int:
    from app.deps_check import ensure_dependencies, show_message_box
    from app.paths import is_frozen
    from app.startup_log import log, log_path
    from app.window import open_app_window

    log("=== STL Repair bootstrap (macOS) ===")
    log(f"frozen={is_frozen()} log={log_path()}")

    if is_frozen():
        update(
            5,
            "Preparing application…",
            "First launch may take 30–60 seconds while files are extracted.",
        )
        time.sleep(0.3)
    else:
        update(5, "Starting STL Repair…", "Development mode")

    update(8, "Loading mesh repair engine…", "")

    try:
        log("Preloading application modules…")
        from app.main import app  # noqa: F401
        log("Preload OK")
    except Exception as exc:
        from app.startup_log import log_exception

        log_exception("preload", exc)
        show_message_box(
            "STL Repair — Startup error",
            f"Failed to load application:\n\n{exc}\n\nDetails: {log_path()}",
        )
        return 1

    if not ensure_dependencies(on_progress=update):
        return 1

    update(70, "Starting local server…", "")
    host = "127.0.0.1"
    port = find_free_port(host)
    base_url = f"http://{host}:{port}"

    os.environ["STL_REPAIR_PORT"] = str(port)
    os.environ["STL_REPAIR_HOST"] = host
    log(f"Using port {port}")

    _server_error.clear()
    server_thread = threading.Thread(
        target=run_server,
        args=(host, port),
        daemon=True,
        name="uvicorn",
    )
    server_thread.start()

    update(78, "Waiting for server to respond…", f"Port {port}")
    health_url = f"{base_url}/api/health"

    deadline = time.time() + 120.0
    while time.time() < deadline:
        if _server_error:
            show_message_box(
                "STL Repair — Server error",
                f"The server crashed during startup:\n\n{_server_error[0]}\n\nLog: {log_path()}",
            )
            return 1

        if not server_thread.is_alive():
            show_message_box(
                "STL Repair — Server stopped",
                f"The server exited unexpectedly.\n\nLog: {log_path()}",
            )
            return 1

        if wait_for_server(health_url, timeout=2.0):
            log("Health check OK")
            break

        elapsed = int(time.time() - (deadline - 120.0))
        update(
            min(88, 78 + elapsed // 4),
            "Starting server…",
            f"Loading libraries ({elapsed}s)",
        )
        time.sleep(0.5)
    else:
        show_message_box(
            "STL Repair",
            f"The server failed to start.\n\nSee log:\n{log_path()}",
        )
        return 1

    update(95, "Opening application window…", "")
    app_url = base_url + "/"

    if not open_app_window(app_url):
        webbrowser.open(app_url)

    update(100, "Ready", "")
    log("Bootstrap complete")

    global _server_thread
    _server_thread = server_thread
    return 0


_server_thread: threading.Thread | None = None


def main() -> int:
    from app.splash import SplashScreen

    splash = SplashScreen()
    code = splash.run_mainloop(bootstrap)

    if code != 0:
        return code

    thread = _server_thread
    if thread:
        try:
            while thread.is_alive():
                time.sleep(1)
        except KeyboardInterrupt:
            pass

    return 0


if __name__ == "__main__":
    sys.exit(main())
