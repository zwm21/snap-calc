"""运行时资源定位，兼容源码运行与 PyInstaller onedir。"""

import sys
from pathlib import Path


def resource_path(relative_path: str) -> Path:
    """返回项目资源路径；冻结后从 PyInstaller 临时根目录读取。"""
    if getattr(sys, "frozen", False):
        root = Path(sys._MEIPASS)
    else:
        root = Path(__file__).resolve().parents[2]
    return root / relative_path
