"""应用入口：DPI 适配与主循环。"""

import sys
import tkinter as tk

from .settings import Settings
from .ui.main_window import MainWindow


def _enable_windows_dpi():
    """按系统能力链降级启用 DPI 感知，避免高分屏模糊。失败则交由系统默认。"""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        try:
            # Per-Monitor V2（Win10 1703+）
            if ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
                return
        except Exception:
            pass
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)  # Per-Monitor
            return
        except Exception:
            pass
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def main():
    _enable_windows_dpi()
    root = tk.Tk()
    MainWindow(root, Settings())
    root.mainloop()
