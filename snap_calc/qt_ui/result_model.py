"""结果表的 Qt Model/View 适配层。"""

from PySide6.QtCore import QAbstractTableModel, Qt
from PySide6.QtGui import QColor

from ..extract import CalculationOutcome, LineResult, Status

_HEADERS = ("文本内容", "算式", "计算结果")
_ALIGNMENTS = {
    "left": Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
    "center": Qt.AlignmentFlag.AlignCenter,
    "right": Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
}


class ResultTableModel(QAbstractTableModel):
    """只读结果模型；显示选项变化不触发重新计算。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows: list[LineResult] = []
        self._outcome: CalculationOutcome | None = None
        self._group_digits = False
        self._alignment = "center"
        self._error_foreground = QColor("#b65f62")
        self._error_background = QColor("#fbefee")

    @property
    def outcome(self) -> CalculationOutcome | None:
        return self._outcome

    @property
    def group_digits(self) -> bool:
        return self._group_digits

    @property
    def alignment(self) -> str:
        return self._alignment

    def rowCount(self, parent=None) -> int:  # noqa: N802
        return 0 if parent is not None and parent.isValid() else len(self._rows)

    def columnCount(self, parent=None) -> int:  # noqa: N802
        return 0 if parent is not None and parent.isValid() else len(_HEADERS)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._rows):
            return None
        row = self._rows[index.row()]
        column = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            return self._display_value(row, column)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return _ALIGNMENTS[self._alignment]
        if role == Qt.ItemDataRole.ForegroundRole and row.status is not Status.OK:
            return self._error_foreground
        if role == Qt.ItemDataRole.BackgroundRole and row.status is not Status.OK:
            return self._error_background
        if role == Qt.ItemDataRole.UserRole:
            return row
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):  # noqa: N802
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
            and 0 <= section < len(_HEADERS)
        ):
            return _HEADERS[section]
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return _ALIGNMENTS[self._alignment]
        return None

    def flags(self, index):
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable

    def set_outcome(self, outcome: CalculationOutcome) -> None:
        self.beginResetModel()
        self._outcome = outcome
        self._rows = outcome.rows
        self.endResetModel()

    def clear(self) -> None:
        self.beginResetModel()
        self._outcome = None
        self._rows = []
        self.endResetModel()

    def set_group_digits(self, enabled: bool) -> None:
        enabled = bool(enabled)
        if enabled == self._group_digits:
            return
        self._group_digits = enabled
        if self._rows:
            self.dataChanged.emit(
                self.index(0, 2),
                self.index(len(self._rows) - 1, 2),
                [Qt.ItemDataRole.DisplayRole],
            )

    def set_alignment(self, alignment: str) -> None:
        if alignment not in _ALIGNMENTS or alignment == self._alignment:
            return
        self._alignment = alignment
        self.headerDataChanged.emit(Qt.Orientation.Horizontal, 0, len(_HEADERS) - 1)
        if self._rows:
            self.dataChanged.emit(
                self.index(0, 0),
                self.index(len(self._rows) - 1, len(_HEADERS) - 1),
                [Qt.ItemDataRole.TextAlignmentRole],
            )

    def set_error_colors(self, foreground: str, background: str) -> None:
        self._error_foreground = QColor(foreground)
        self._error_background = QColor(background)
        if self._rows:
            self.dataChanged.emit(
                self.index(0, 0),
                self.index(len(self._rows) - 1, len(_HEADERS) - 1),
                [Qt.ItemDataRole.ForegroundRole, Qt.ItemDataRole.BackgroundRole],
            )

    def row_values(self, row_index: int) -> tuple[str, str, str]:
        row = self._rows[row_index]
        return tuple(self._display_value(row, column) for column in range(3))

    def _display_value(self, row: LineResult, column: int) -> str:
        if column == 0:
            return row.text
        if column == 1:
            return row.source or ""
        if column == 2:
            return row.display(group=self._group_digits)
        return ""
