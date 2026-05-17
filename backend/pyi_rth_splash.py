"""
PyInstaller runtime hook — show splash as early as possible (after one-file extract).

Runs before launcher.py; the main splash continues in launcher with full progress.
"""

from __future__ import annotations

import os
import sys

_EARLY = "_stl_repair_early_splash"


def _show_early() -> None:
    if not getattr(sys, "frozen", False):
        return
    if os.environ.get(_EARLY):
        return
    os.environ[_EARLY] = "1"
    try:
        import tkinter as tk
        from tkinter import ttk

        root = tk.Tk()
        root.title("STL Repair")
        root.resizable(False, False)
        root.configure(bg="#0f1117")
        w, h = 480, 160
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

        f = tk.Frame(root, bg="#0f1117", padx=28, pady=24)
        f.pack(fill=tk.BOTH, expand=True)
        tk.Label(
            f,
            text="STL Repair",
            font=("Segoe UI", 16, "bold"),
            fg="#e8eaef",
            bg="#0f1117",
        ).pack(anchor=tk.W)
        tk.Label(
            f,
            text="Unpacking application…",
            font=("Segoe UI", 10),
            fg="#e8eaef",
            bg="#0f1117",
        ).pack(anchor=tk.W, pady=(12, 8))
        tk.Label(
            f,
            text="Please wait — first launch may take up to a minute.",
            font=("Segoe UI", 9),
            fg="#9aa3b5",
            bg="#0f1117",
            wraplength=420,
            justify=tk.LEFT,
        ).pack(anchor=tk.W)

        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(
            "Early.Horizontal.TProgressbar",
            troughcolor="#252836",
            background="#5b8def",
            thickness=10,
        )
        bar = ttk.Progressbar(
            f,
            style="Early.Horizontal.TProgressbar",
            mode="indeterminate",
            length=424,
        )
        bar.pack(fill=tk.X, pady=(12, 0))
        bar.start(10)
        root.update()
        # Store on sys so launcher can destroy it
        sys._stl_repair_early_root = root  # type: ignore[attr-defined]
    except Exception:
        pass


_show_early()
