"""Qt 主窗口：布局、交互与设置持久化。"""

import re

from PySide6.QtCore import QItemSelectionModel, Qt, QTimer
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QCloseEvent,
    QGuiApplication,
    QIcon,
    QKeySequence,
    QShortcut,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QStyle,
    QTableView,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..formatting import format_result
from . import theme
from .controller import Controller
from .resources import resource_path
from .result_model import ResultTableModel

_STATUS_FLASH_MS = 2000
_MIN_SIZE = (600, 430)
_DEFAULT_SIZE = (760, 580)
_GEOMETRY_RE = re.compile(r"^(\d+)x(\d+)([+-]\d+)([+-]\d+)$")
_ALIGNMENTS = ("left", "center", "right")
_ALIGNMENT_LABELS = {"left": "左对齐", "center": "居中", "right": "右对齐"}


class ResultsTableView(QTableView):
    """按稳定比例铺满可视区；窄窗口低于最小列宽时才出现横向滚动条。"""

    _MIN_WIDTHS = (220, 170, 140)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setCornerButtonEnabled(False)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(31)
        header = self.horizontalHeader()
        header.setSectionsClickable(False)
        header.setHighlightSections(False)
        header.setMinimumSectionSize(100)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._resize_columns()

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        self._resize_columns()

    def _resize_columns(self) -> None:
        available = self.viewport().width()
        minimum_total = sum(self._MIN_WIDTHS)
        if available < minimum_total:
            widths = self._MIN_WIDTHS
        else:
            result = max(self._MIN_WIDTHS[2], round(available * 0.24))
            expression = max(self._MIN_WIDTHS[1], round(available * 0.29))
            text = available - expression - result
            widths = (text, expression, result)
        for column, width in enumerate(widths):
            self.setColumnWidth(column, width)


class MainWindow(QMainWindow):
    def __init__(self, settings, parent=None, *, controller=None):
        super().__init__(parent)
        self.settings = settings
        self._data = {}
        self._summary_copy = ""
        self._alignment_actions = {}
        self._status_timer = QTimer(self)
        self._status_timer.setSingleShot(True)
        self._status_timer.timeout.connect(lambda: self.status_label.clear())

        app = QApplication.instance()
        if app is not None:
            theme.apply_font(app)
        self.setFont(theme.mono_font())
        self._build()
        self._restore_state()
        self.controller = controller or Controller(self)
        self._connect_controller()
        QTimer.singleShot(0, self._clamp_geometry)

    def _build(self) -> None:
        self.setWindowTitle("快捷算式计算器")
        self.setWindowIcon(QIcon(str(resource_path("assets/snap-calc.ico"))))
        self.resize(*_DEFAULT_SIZE)
        self.setMinimumSize(*_MIN_SIZE)

        central = QWidget(self)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 14, 16, 12)
        layout.setSpacing(7)

        input_label = QLabel("输入")
        input_label.setObjectName("sectionLabel")
        layout.addWidget(input_label)

        input_frame = QFrame()
        input_frame.setObjectName("workSurface")
        input_layout = QVBoxLayout(input_frame)
        input_layout.setContentsMargins(1, 1, 1, 1)
        self.input_text = QPlainTextEdit()
        self.input_text.setObjectName("inputText")
        self.input_text.setFont(theme.mono_font())
        self.input_text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.input_text.setUndoRedoEnabled(True)
        self.input_text.setMinimumHeight(105)
        self.input_text.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.input_text.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        input_layout.addWidget(self.input_text)
        layout.addWidget(input_frame, 2)

        result_header = QHBoxLayout()
        result_header.setSpacing(7)
        result_label = QLabel("结果")
        result_label.setObjectName("sectionLabel")
        result_header.addWidget(result_label)
        result_header.addStretch(1)
        align_label = QLabel("对齐")
        align_label.setObjectName("mutedLabel")
        result_header.addWidget(align_label)

        self.alignment_button = QToolButton()
        self.alignment_button.setObjectName("alignmentButton")
        self.alignment_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.alignment_button.setToolTip("结果表对齐方式")
        self.alignment_menu = QMenu(self.alignment_button)
        alignment_group = QActionGroup(self.alignment_menu)
        alignment_group.setExclusive(True)
        for key in _ALIGNMENTS:
            action = QAction(_ALIGNMENT_LABELS[key], alignment_group)
            action.setCheckable(True)
            action.setData(key)
            self.alignment_menu.addAction(action)
            self._alignment_actions[key] = action
        alignment_group.triggered.connect(self._on_alignment_selected)
        self.alignment_button.setMenu(self.alignment_menu)
        result_header.addWidget(self.alignment_button)

        self.group_checkbox = QCheckBox("千位符")
        self.group_checkbox.setToolTip("为计算结果添加千位分隔符")
        result_header.addWidget(self.group_checkbox)
        layout.addLayout(result_header)

        result_frame = QFrame()
        result_frame.setObjectName("workSurface")
        result_layout = QVBoxLayout(result_frame)
        result_layout.setContentsMargins(1, 1, 1, 1)
        self.result_model = ResultTableModel(self)
        self.result_table = ResultsTableView()
        self.result_table.setObjectName("resultTable")
        self.result_table.setFont(theme.mono_font())
        self.result_table.setModel(self.result_model)
        self.result_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        result_layout.addWidget(self.result_table)
        layout.addWidget(result_frame, 5)

        info_row = QHBoxLayout()
        info_row.setSpacing(8)
        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")
        self.status_label.setMinimumHeight(24)
        info_row.addWidget(self.status_label, 1)
        self.summary_button = QToolButton()
        self.summary_button.setObjectName("summaryButton")
        self.summary_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.summary_button.setToolTip("复制合计")
        self.summary_button.hide()
        info_row.addWidget(self.summary_button)
        layout.addLayout(info_row)

        button_row = QHBoxLayout()
        button_row.setSpacing(7)
        self.calculate_button = QPushButton("开始计算")
        self.calculate_button.setObjectName("accentButton")
        self.calculate_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
        button_row.addWidget(self.calculate_button)
        self.clear_button = QPushButton("清空")
        self.clear_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DialogResetButton)
        )
        button_row.addWidget(self.clear_button)
        self.theme_button = QPushButton("切换深色")
        self.theme_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DesktopIcon))
        button_row.addWidget(self.theme_button)
        button_row.addStretch(1)
        layout.addLayout(button_row)
        self.setCentralWidget(central)

        self.calculate_button.clicked.connect(self._submit_now)
        self.clear_button.clicked.connect(self.input_text.clear)
        self.theme_button.clicked.connect(self._toggle_theme)
        self.group_checkbox.toggled.connect(self._on_group_changed)
        self.summary_button.clicked.connect(lambda: self._copy(self._summary_copy))
        self.input_text.textChanged.connect(self._on_input_changed)
        self.result_table.doubleClicked.connect(self._copy_index)
        self.result_table.customContextMenuRequested.connect(self._show_context_menu)

        calculate_shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        calculate_shortcut.activated.connect(self._submit_now)
        refresh_shortcut = QShortcut(QKeySequence("F5"), self)
        refresh_shortcut.activated.connect(self._submit_now)
        copy_shortcut = QShortcut(QKeySequence.StandardKey.Copy, self.result_table)
        copy_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        copy_shortcut.activated.connect(lambda: self.copy_selection(True))

    def _connect_controller(self) -> None:
        self.controller.busy_changed.connect(self._set_busy)
        self.controller.status_changed.connect(self.show_status)
        self.controller.outcome_ready.connect(self._render)
        self.controller.cleared.connect(self._render_empty)

    def _on_input_changed(self) -> None:
        self.controller.input_changed(self.input_text.toPlainText())

    def _submit_now(self) -> None:
        self.controller.submit_now(self.input_text.toPlainText())

    def _set_busy(self, busy: bool) -> None:
        self.calculate_button.setEnabled(not busy)

    def show_status(self, message: str, sticky: bool = False) -> None:
        self._status_timer.stop()
        self.status_label.setText(message)
        if message and not sticky:
            self._status_timer.start(_STATUS_FLASH_MS)

    def _render(self, outcome) -> None:
        self.result_model.set_outcome(outcome)
        self._update_summary()
        self.show_status(f"完成，共 {outcome.summary.total} 行")

    def _render_empty(self) -> None:
        self.result_model.clear()
        self._summary_copy = ""
        self.summary_button.setText("")
        self.summary_button.hide()

    def _update_summary(self) -> None:
        outcome = self.result_model.outcome
        if outcome is None:
            self._render_empty()
            return
        summary = outcome.summary
        if summary.valid:
            display = format_result(summary.total_sum, group=self.group_checkbox.isChecked())
            self._summary_copy = display
            self.summary_button.setText(f"有效 {summary.valid}/{summary.total} 行 · 合计 {display}")
        else:
            self._summary_copy = ""
            self.summary_button.setText(f"{summary.total} 行" if summary.total else "")
        self.summary_button.setVisible(bool(self.summary_button.text()))

    def _on_alignment_selected(self, action: QAction) -> None:
        self.set_alignment(str(action.data()))

    def set_alignment(self, alignment: str) -> None:
        if alignment not in _ALIGNMENTS:
            alignment = "center"
        self.result_model.set_alignment(alignment)
        self._alignment_actions[alignment].setChecked(True)
        self.alignment_button.setText(_ALIGNMENT_LABELS[alignment])

    def _on_group_changed(self, enabled: bool) -> None:
        self.result_model.set_group_digits(enabled)
        self._update_summary()

    def _toggle_theme(self) -> None:
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self._apply_theme()

    def _apply_theme(self) -> None:
        app = QApplication.instance()
        if app is None:
            return
        colors = theme.apply(app, self.theme_name)
        self.result_model.set_error_colors(colors["error"], colors["error_surface"])
        self.theme_button.setText("切换浅色" if self.theme_name == "dark" else "切换深色")

    def _copy_index(self, index) -> None:
        self._copy(str(index.data() or ""))

    def _copy(self, text: str) -> None:
        if not text:
            return
        QApplication.clipboard().setText(text)
        self.show_status(f"已复制: {text}")

    def copy_selection(self, result_only: bool) -> None:
        row = self.result_table.currentIndex().row()
        if row < 0:
            return
        values = self.result_model.row_values(row)
        self._copy(values[2] if result_only else "\t".join(values))

    def copy_all_results(self) -> None:
        results = [
            self.result_model.row_values(row)[2] for row in range(self.result_model.rowCount())
        ]
        if results:
            self._copy("\n".join(results))

    def _show_context_menu(self, point) -> None:
        index = self.result_table.indexAt(point)
        if not index.isValid():
            return
        self.result_table.setCurrentIndex(index)
        selection = self.result_table.selectionModel()
        selection.select(
            index,
            QItemSelectionModel.SelectionFlag.ClearAndSelect
            | QItemSelectionModel.SelectionFlag.Rows,
        )
        menu = QMenu(self)
        menu.addAction("复制结果", lambda: self.copy_selection(True))
        menu.addAction("复制整行", lambda: self.copy_selection(False))
        menu.addSeparator()
        menu.addAction("复制全部结果", self.copy_all_results)
        menu.exec(self.result_table.viewport().mapToGlobal(point))

    def _restore_state(self) -> None:
        self._data = self.settings.load()
        self.theme_name = self._data.get("theme", "light")
        if self.theme_name not in theme.THEMES:
            self.theme_name = "light"
        self._apply_theme()

        alignment = self._data.get("alignment", "center")
        self.set_alignment(alignment if alignment in _ALIGNMENTS else "center")
        group_digits = self._data.get("group_digits", False)
        self.group_checkbox.setChecked(group_digits if isinstance(group_digits, bool) else False)

        geometry = self._data.get("geometry")
        match = _GEOMETRY_RE.fullmatch(geometry) if isinstance(geometry, str) else None
        if match:
            width, height, x, y = (int(value) for value in match.groups())
            self.resize(max(width, _MIN_SIZE[0]), max(height, _MIN_SIZE[1]))
            self.move(x, y)

    def _clamp_geometry(self) -> None:
        center = self.frameGeometry().center()
        if QGuiApplication.screenAt(center) is not None:
            return
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        self.move(
            available.x() + max(0, (available.width() - self.width()) // 2),
            available.y() + max(0, (available.height() - self.height()) // 2),
        )

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self.controller.shutdown()
        data = dict(self._data)
        data.update(
            {
                "theme": self.theme_name,
                "geometry": f"{self.width()}x{self.height()}{self.x():+d}{self.y():+d}",
                "alignment": self.result_model.alignment,
                "group_digits": self.group_checkbox.isChecked(),
            }
        )
        try:
            self.settings.save(data)
        except OSError:
            pass
        event.accept()
