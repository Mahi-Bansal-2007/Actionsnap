"""Lightweight Windows-native ctypes helpers (capture exclusion, DPI, dark titlebar)."""

from __future__ import annotations

import logging
import sys

logger = logging.getLogger(__name__)

IS_WINDOWS = sys.platform == "win32"

WDA_NONE = 0x00000000
WDA_EXCLUDEFROMCAPTURE = 0x00000011
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_EXTENDED_FRAME_BOUNDS = 9


def exclude_window_from_capture(hwnd: int, exclude: bool = True) -> bool:
    """Prevent a window from appearing in screenshots/screen captures on Windows 10 2004+."""
    if not IS_WINDOWS or not hwnd:
        return False
    try:
        import ctypes

        user32 = ctypes.windll.user32
        affinity = WDA_EXCLUDEFROMCAPTURE if exclude else WDA_NONE
        result = user32.SetWindowDisplayAffinity(ctypes.c_void_p(int(hwnd)), affinity)
        return bool(result)
    except Exception as exc:  # pragma: no cover - Win32 runtime guard
        logger.debug("SetWindowDisplayAffinity failed for hwnd=%s: %s", hwnd, exc)
        return False


def set_window_dark_titlebar(hwnd: int, dark: bool) -> bool:
    """Sync the native Windows 10/11 caption bar with our Material 3 theme."""
    if not IS_WINDOWS or not hwnd:
        return False
    try:
        import ctypes

        dwmapi = ctypes.windll.dwmapi
        value = ctypes.c_int(1 if dark else 0)
        hr = dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(int(hwnd)),
            DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(value),
            ctypes.sizeof(value),
        )
        return hr == 0
    except Exception as exc:  # pragma: no cover - Win32 runtime guard
        logger.debug("DwmSetWindowAttribute dark mode failed: %s", exc)
        return False


def get_system_prefers_dark() -> bool:
    """Detect whether Windows app theme is currently set to Dark mode."""
    if not IS_WINDOWS:
        return False
    try:
        import winreg

        key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return int(value) == 0
    except Exception:
        return False


def get_foreground_window_rect() -> tuple[int, int, int, int] | None:
    """Return (left, top, right, bottom) visible bounds of the active window in physical px."""
    if not IS_WINDOWS:
        return None
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        dwmapi = ctypes.windll.dwmapi
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None

        rect = wintypes.RECT()
        hr = dwmapi.DwmGetWindowAttribute(
            hwnd,
            DWMWA_EXTENDED_FRAME_BOUNDS,
            ctypes.byref(rect),
            ctypes.sizeof(rect),
        )
        if hr != 0:
            if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return None

        if rect.right <= rect.left or rect.bottom <= rect.top:
            return None
        return (rect.left, rect.top, rect.right, rect.bottom)
    except Exception as exc:  # pragma: no cover - Win32 runtime guard
        logger.debug("get_foreground_window_rect failed: %s", exc)
        return None
