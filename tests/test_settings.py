"""设置持久化测试（全部重定向到临时目录，不碰真实用户配置）。"""

import json

from snap_calc.settings import Settings


def test_missing_file_returns_defaults(tmp_path):
    data = Settings(tmp_path / "settings.json").load()
    assert data["theme"] == "light"
    assert data["version"] == 1
    assert data["geometry"] is None


def test_roundtrip_and_unknown_preserved(tmp_path):
    p = tmp_path / "settings.json"
    s = Settings(p)
    s.save({"theme": "dark", "geometry": "720x520+100+50"})
    # 模拟未来版本或手工编辑写入的未知字段
    raw = json.loads(p.read_text(encoding="utf-8"))
    raw["future_key"] = "x"
    p.write_text(json.dumps(raw), encoding="utf-8")

    data = s.load()
    assert data["theme"] == "dark"
    assert data["geometry"] == "720x520+100+50"
    assert data["future_key"] == "x"  # 未知字段保留


def test_save_is_incremental_merge(tmp_path):
    s = Settings(tmp_path / "settings.json")
    s.save({"theme": "dark"})
    s.save({"geometry": "100x100"})  # 只传部分字段
    data = s.load()
    assert data["theme"] == "dark"  # 旧值未被覆盖
    assert data["geometry"] == "100x100"


def test_corrupt_file_falls_back(tmp_path):
    p = tmp_path / "settings.json"
    p.write_text("{not json", encoding="utf-8")
    assert Settings(p).load()["theme"] == "light"
