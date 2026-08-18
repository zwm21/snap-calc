"""Qt 结果模型的基础契约。"""

from decimal import Decimal

from PySide6.QtCore import Qt

from snap_calc.extract import CalculationOutcome, LineResult, Status, Summary
from snap_calc.qt_ui.result_model import ResultTableModel


def _outcome():
    rows = [
        LineResult("订单", "1000+2", Status.OK, Decimal("1002")),
        LineResult("坏行", None, Status.PARSE_ERROR, None),
    ]
    return CalculationOutcome(rows, Summary(1, 2, Decimal("1002")))


def test_model_roles_and_display(qtbot):
    model = ResultTableModel()
    outcome = _outcome()
    model.set_outcome(outcome)

    assert model.rowCount() == 2
    assert model.columnCount() == 3
    assert model.headerData(0, Qt.Orientation.Horizontal) == "文本内容"
    assert model.data(model.index(0, 2)) == "1002"
    assert model.data(model.index(1, 2)) == "[解析错误]"
    assert model.data(model.index(1, 0), Qt.ItemDataRole.ForegroundRole).isValid()
    assert model.data(model.index(1, 0), Qt.ItemDataRole.UserRole) is outcome.rows[1]


def test_display_options_emit_targeted_updates(qtbot):
    model = ResultTableModel()
    model.set_outcome(_outcome())

    with qtbot.waitSignal(model.dataChanged) as group_signal:
        model.set_group_digits(True)
    assert group_signal.args[0].column() == 2
    assert group_signal.args[1].column() == 2
    assert model.data(model.index(0, 2)) == "1,002"

    with qtbot.waitSignal(model.dataChanged) as align_signal:
        model.set_alignment("right")
    assert Qt.ItemDataRole.TextAlignmentRole in align_signal.args[2]
    assert model.alignment == "right"
