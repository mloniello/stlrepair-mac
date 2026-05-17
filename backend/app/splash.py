"""
Startup splash window with status text and progress bar (tkinter).

Runs on the main thread; background work posts updates via a thread-safe queue.
"""

from __future__ import annotations

import logging
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk
from typing import Callable

ProgressCallback = Callable[[float, str, str], None]


class SplashScreen:
    """Modal-style startup window shown while the EXE initializes."""

    def __init__(self, title: str = "STL Repair") -> None:
        self._title = title
        self._queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._root: tk.Tk | None = None
        self._status: tk.Label | None = None
        self._detail: tk.Label | None = None
        self._bar: ttk.Progressbar | None = None
        self._percent: tk.Label | None = None
        self._closed = False
        self._indeterminate = False

    def _destroy_early_splash(self) -> None:
        early = getattr(sys, "_stl_repair_early_root", None)
        if early is not None:
            try:
                early.destroy()
            except Exception:
                pass
            delattr(sys, "_stl_repair_early_root")

    def _build(self) -> None:
        self._destroy_early_splash()
        root = tk.Tk()
        root.title(self._title)
        root.resizable(False, False)
        root.configure(bg="#0f1117")

        # Center on screen
        w, h = 480, 220
        sw = root.winfo_screenwidth()
        sh = root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        root.geometry(f"{w}x{h}+{x}+{y}")

        frame = tk.Frame(root, bg="#0f1117", padx=28, pady=24)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            frame,
            text=self._title,
            font=("Segoe UI", 16, "bold"),
            fg="#e8eaef",
            bg="#0f1117",
        ).pack(anchor=tk.W)

        tk.Label(
            frame,
            text="Preparing application…",
            font=("Segoe UI", 9),
            fg="#9aa3b5",
            bg="#0f1117",
        ).pack(anchor=tk.W, pady=(4, 16))

        self._status = tk.Label(
            frame,
            text="Starting…",
            font=("Segoe UI", 10),
            fg="#e8eaef",
            bg="#0f1117",
            wraplength=420,
            justify=tk.LEFT,
        )
        self._status.pack(anchor=tk.W)

        self._detail = tk.Label(
            frame,
            text="",
            font=("Segoe UI", 9),
            fg="#9aa3b5",
            bg="#0f1117",
            wraplength=420,
            justify=tk.LEFT,
        )
        self._detail.pack(anchor=tk.W, pady=(6, 12))

        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(
            "Splash.Horizontal.TProgressbar",
            troughcolor="#252836",
            background="#5b8def",
            bordercolor="#2e3348",
            lightcolor="#5b8def",
            darkcolor="#5b8def",
            thickness=10,
        )

        bar_frame = tk.Frame(frame, bg="#0f1117")
        bar_frame.pack(fill=tk.X)

        self._bar = ttk.Progressbar(
            bar_frame,
            style="Splash.Horizontal.TProgressbar",
            mode="determinate",
            maximum=100,
            value=0,
            length=424,
        )
        self._bar.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self._percent = tk.Label(
            bar_frame,
            text="0%",
            font=("Segoe UI", 9),
            fg="#9aa3b5",
            bg="#0f1117",
            width=5,
        )
        self._percent.pack(side=tk.RIGHT, padx=(8, 0))

        root.protocol("WM_DELETE_WINDOW", self._on_close_attempt)
        root.update_idletasks()
        self._root = root

    def _on_close_attempt(self) -> None:
        # Discourage closing during setup; allow after error is shown.
        pass

    def update(self, progress: float, message: str, detail: str = "") -> None:
        """Thread-safe progress update (0.0 – 100.0)."""
        if self._closed:
            return
        self._queue.put(("progress", (max(0.0, min(100.0, progress)), message, detail)))

    def set_indeterminate(self, active: bool, message: str | None = None) -> None:
        if self._closed:
            return
        self._queue.put(("indeterminate", (active, message)))

    def show_error(self, message: str, detail: str = "") -> None:
        self._queue.put(("error", (message, detail)))

    def request_close(self) -> None:
        self._queue.put(("close", None))

    def _apply_progress(self, progress: float, message: str, detail: str) -> None:
        if not self._root or not self._bar:
            return
        if self._indeterminate:
            self._bar.stop()
            self._bar.configure(mode="determinate")
            self._indeterminate = False
        self._bar["value"] = progress
        if self._percent:
            self._percent.configure(text=f"{int(progress)}%")
        if self._status:
            self._status.configure(text=message)
        if self._detail:
            self._detail.configure(text=detail)

    def _apply_indeterminate(self, active: bool, message: str | None) -> None:
        if not self._root or not self._bar:
            return
        if active:
            self._bar.configure(mode="indeterminate")
            self._bar.start(12)
            self._indeterminate = True
            if message and self._status:
                self._status.configure(text=message)
            if self._percent:
                self._percent.configure(text="…")
        else:
            self._bar.stop()
            self._bar.configure(mode="determinate")
            self._indeterminate = False

    def _process_queue(self) -> None:
        try:
            while True:
                kind, payload = self._queue.get_nowait()
                if kind == "progress":
                    p, msg, det = payload  # type: ignore
                    self._apply_progress(p, msg, det)
                elif kind == "indeterminate":
                    active, msg = payload  # type: ignore
                    self._apply_indeterminate(active, msg)
                elif kind == "error":
                    msg, det = payload  # type: ignore
                    self._apply_progress(0, msg, det)
                    if self._status:
                        self._status.configure(fg="#f56565")
                elif kind == "close":
                    self._close()
                    return
        except queue.Empty:
            pass
        if self._root and not self._closed:
            self._root.after(50, self._process_queue)

    def _close(self) -> None:
        if self._closed or not self._root:
            return
        self._closed = True
        try:
            self._root.destroy()
        except tk.TclError:
            pass
        self._root = None

    def run_mainloop(self, bootstrap_fn: Callable[[ProgressCallback], int]) -> int:
        """
        Show splash, run bootstrap_fn(update) in a background thread, then close splash.
        Returns bootstrap_fn exit code.
        """
        self._build()
        result: list[int] = [1]
        done = threading.Event()

        def worker() -> None:
            try:
                result[0] = bootstrap_fn(self.update)
            except Exception as exc:
                import traceback

                detail = traceback.format_exc()
                logger = __import__("logging").getLogger("stl_repair.splash")
                logger.error("Bootstrap failed: %s", detail)
                self.show_error("Startup failed", str(exc))
                result[0] = 1
                time.sleep(4)
            finally:
                done.set()
                self.request_close()

        threading.Thread(target=worker, daemon=True, name="bootstrap").start()

        if self._root:
            self._root.after(50, self._process_queue)
            self._root.mainloop()
            # If worker still running briefly, wait
            done.wait(timeout=2.0)

        return result[0]

    def as_callback(self) -> ProgressCallback:
        return self.update
