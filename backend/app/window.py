"""Open the app in a chromeless browser window on macOS."""

from __future__ import annotations

import logging
import subprocess
import sys

logger = logging.getLogger(__name__)

# Browser app names for `open -a` (first match wins).
_MAC_BROWSERS = (
    "Google Chrome",
    "Chromium",
    "Microsoft Edge",
    "Brave Browser",
    "Safari",
)


def open_app_window(url: str) -> bool:
    """
    Open URL in app-style window using Chrome/Edge --app via macOS `open`.
    Falls back to default browser.
    """
    if sys.platform != "darwin":
        return False

    for browser in _MAC_BROWSERS:
        try:
            # Chrome/Edge/Chromium: --args --app=URL
            if browser in ("Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser"):
                subprocess.Popen(
                    [
                        "open",
                        "-na",
                        browser,
                        "--args",
                        f"--app={url}",
                        "--new-window",
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
            else:
                # Safari: no true app mode; open in default Safari window
                subprocess.Popen(
                    ["open", "-a", browser, url],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
            logger.info("Opened with %s", browser)
            return True
        except Exception:
            continue

    try:
        subprocess.Popen(["open", url], start_new_session=True)
        return True
    except Exception:
        return False
