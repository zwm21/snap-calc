"""应用设置持久化（JSON，增量合并保留未知字段）。

测试时通过构造参数把路径重定向到临时目录，绝不触碰真实用户配置。
"""

import json
import os
from pathlib import Path

_VERSION = 1
_DEFAULTS = {
    "version": _VERSION,
    "theme": "light",
    "geometry": None,
    "alignment": "center",
    "group_digits": False,
}


def default_path() -> Path:
    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / "snap-calc" / "settings.json"
    return Path.home() / ".snap-calc" / "settings.json"


class Settings:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else default_path()

    def load(self) -> dict:
        """读取设置：文件缺失或损坏时回退默认值；未知字段原样保留。"""
        data = dict(_DEFAULTS)
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return data
        if isinstance(raw, dict):
            data.update(raw)
        return data

    def save(self, data: dict) -> None:
        """保存设置：与现值增量合并（未提供的键保留旧值），原子写入。"""
        merged = dict(_DEFAULTS)
        try:
            current = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(current, dict):
                merged.update(current)
        except (OSError, ValueError):
            pass
        merged.update(data)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        os.replace(tmp, self.path)
