from snap_calc.font_config import FONT_FAMILY, FONT_RESOURCE, FONT_SIZE
from snap_calc.ui.theme import FONTS


def test_shared_font_settings_drive_tk_font_variants():
    assert FONT_SIZE == 13
    assert FONT_RESOURCE == "HYWenHei-65W.ttf"
    assert FONTS["ui"] == (FONT_FAMILY, FONT_SIZE)
    assert FONTS["ui_bold"] == (FONT_FAMILY, FONT_SIZE, "bold")
    assert FONTS["mono"] == (FONT_FAMILY, FONT_SIZE)
