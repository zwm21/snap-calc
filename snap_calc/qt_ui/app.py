"""Qt 应用入口与进程级初始化。"""

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from .resources import resource_path


def create_application(argv=None) -> QApplication:
    """创建或复用 QApplication，便于测试与正式入口共享初始化。"""
    app = QApplication.instance()
    if app is not None:
        return app

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(list(sys.argv if argv is None else argv))
    app.setApplicationName("snap-calc")
    app.setApplicationDisplayName("快捷算式计算器")
    app.setOrganizationName("snap-calc")
    app.setStyle("Fusion")
    app.setWindowIcon(QIcon(str(resource_path("assets/snap-calc.ico"))))
    return app


def main() -> int:
    from ..settings import Settings
    from .main_window import MainWindow

    app = create_application()
    window = MainWindow(Settings())
    window.show()
    return app.exec()
