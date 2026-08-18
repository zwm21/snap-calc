"""Qt 主窗口的关键用户流程。"""

import json
import threading
import time
from decimal import Decimal

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from snap_calc.extract import CalculationOutcome, LineResult, Status, Summary
from snap_calc.font_config import FONT_FAMILY, FONT_RESOURCE, FONT_SIZE
from snap_calc.qt_ui.controller import Controller
from snap_calc.qt_ui.main_window import MainWindow
from snap_calc.qt_ui.resources import resource_path
from snap_calc.qt_ui.theme import font_family
from snap_calc.settings import Settings


def _outcome():
    rows = [LineResult("订单", "1000+2", Status.OK, Decimal("1002"))]
    return CalculationOutcome(rows, Summary(1, 1, Decimal("1002")))


def test_calculation_controls_and_copy(qtbot, tmp_path):
    window = MainWindow(Settings(tmp_path / "settings.json"))
    qtbot.addWidget(window)
    window.show()
    window.input_text.setPlainText("订单 1000+2")

    with qtbot.waitSignal(window.controller.outcome_ready, timeout=1500):
        qtbot.mouseClick(window.calculate_button, Qt.MouseButton.LeftButton)
    assert window.result_model.rowCount() == 1
    assert window.result_model.data(window.result_model.index(0, 2)) == "1002"

    window.group_checkbox.setChecked(True)
    assert window.result_model.data(window.result_model.index(0, 2)) == "1,002"
    assert "合计 1,002" in window.summary_button.text()

    window.result_table.setCurrentIndex(window.result_model.index(0, 0))
    previous_clipboard = QApplication.clipboard().text()
    try:
        window.copy_selection(True)
        assert QApplication.clipboard().text() == "1,002"
    finally:
        QApplication.clipboard().setText(previous_clipboard)


def test_settings_restore_theme_and_alignment(qtbot, tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps(
            {
                "theme": "dark",
                "geometry": "680x500+20+30",
                "alignment": "right",
                "group_digits": True,
                "future_key": "preserve",
            }
        ),
        encoding="utf-8",
    )
    window = MainWindow(Settings(path))
    qtbot.addWidget(window)
    window.show()

    assert window.theme_name == "dark"
    assert window.result_model.alignment == "right"
    assert window.alignment_button.text() == "右对齐"
    assert window.group_checkbox.isChecked() is True
    assert window.width() >= 680
    assert window.height() >= 500

    window.close()
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["future_key"] == "preserve"
    assert saved["alignment"] == "right"
    assert saved["group_digits"] is True


def test_theme_and_column_layout(qtbot, tmp_path):
    window = MainWindow(Settings(tmp_path / "settings.json"))
    qtbot.addWidget(window)
    window.resize(760, 580)
    window.show()
    window.result_model.set_outcome(_outcome())
    qtbot.wait(20)

    viewport_width = window.result_table.viewport().width()
    columns_width = sum(window.result_table.columnWidth(i) for i in range(3))
    assert abs(columns_width - viewport_width) <= 2

    qtbot.mouseClick(window.theme_button, Qt.MouseButton.LeftButton)
    assert window.theme_name == "dark"
    assert window.theme_button.text() == "切换浅色"


def test_clear_resets_visible_results(qtbot, tmp_path):
    window = MainWindow(Settings(tmp_path / "settings.json"))
    qtbot.addWidget(window)
    window.show()
    window.result_model.set_outcome(_outcome())
    window._update_summary()
    window.input_text.setPlainText("订单 1000+2")

    qtbot.mouseClick(window.clear_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.result_model.rowCount() == 0)
    assert window.summary_button.isVisible() is False


def test_custom_window_icon_is_loaded(qtbot, tmp_path):
    window = MainWindow(Settings(tmp_path / "settings.json"))
    qtbot.addWidget(window)

    assert resource_path("assets/snap-calc.ico").is_file()
    assert not window.windowIcon().isNull()


def test_bundled_font_is_used_for_application_text(qtbot, tmp_path):
    window = MainWindow(Settings(tmp_path / "settings.json"))
    qtbot.addWidget(window)

    assert FONT_SIZE == 13
    assert resource_path(FONT_RESOURCE).is_file()
    family = font_family()
    assert family.startswith(FONT_FAMILY)
    assert QApplication.font().pointSize() == FONT_SIZE
    assert window.input_text.font().family() == family
    assert window.input_text.font().pointSize() == FONT_SIZE
    assert window.result_table.font().family() == family
    assert window.result_table.font().pointSize() == FONT_SIZE
    assert window.calculate_button.font().pointSize() == FONT_SIZE
    assert window.alignment_button.font().pointSize() == FONT_SIZE


def test_close_while_calculation_is_active_is_bounded(qtbot, tmp_path):
    started = threading.Event()
    release = threading.Event()

    def slow_calculate(text):
        started.set()
        assert release.wait(2)
        return _outcome()

    controller = Controller(calculate_fn=slow_calculate)
    window = MainWindow(Settings(tmp_path / "settings.json"), controller=controller)
    qtbot.addWidget(window)
    window.show()
    controller.submit_now("订单 1+1")
    qtbot.waitUntil(started.is_set, timeout=1000)

    before = time.perf_counter()
    window.close()
    elapsed = time.perf_counter() - before
    release.set()
    controller._pool.waitForDone(1000)

    assert elapsed < 0.6
    assert window.isVisible() is False
