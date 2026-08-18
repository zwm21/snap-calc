"""Qt 调色板与小范围样式表。"""

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

from ..font_config import FONT_FAMILY, FONT_RESOURCE, FONT_SIZE
from .resources import resource_path

_FONT_ID = None
_REGISTERED_FONT_FAMILY = FONT_FAMILY

LIGHT = {
    "bg": "#f4f5f2",
    "surface": "#ffffff",
    "surface_alt": "#eef1ee",
    "border": "#d8ded9",
    "fg": "#28322d",
    "muted": "#69756f",
    "accent": "#527765",
    "accent_hover": "#456654",
    "accent_fg": "#ffffff",
    "selection": "#dceae2",
    "error": "#b95f64",
    "error_surface": "#fbeeee",
    "scroll": "#aeb9b2",
}

DARK = {
    "bg": "#202421",
    "surface": "#292f2b",
    "surface_alt": "#313833",
    "border": "#465049",
    "fg": "#e7ece8",
    "muted": "#a6b0a9",
    "accent": "#89b29b",
    "accent_hover": "#9ac0aa",
    "accent_fg": "#17231c",
    "selection": "#3d594a",
    "error": "#f09a9d",
    "error_surface": "#4a3033",
    "scroll": "#657168",
}

THEMES = {"light": LIGHT, "dark": DARK}


def font_family() -> str:
    """Register the bundled font and return its Qt family name."""
    global _FONT_ID, _REGISTERED_FONT_FAMILY
    if _FONT_ID is not None:
        return _REGISTERED_FONT_FAMILY

    font_path = resource_path(FONT_RESOURCE)
    _FONT_ID = QFontDatabase.addApplicationFont(str(font_path))
    if _FONT_ID >= 0:
        families = QFontDatabase.applicationFontFamilies(_FONT_ID)
        if families:
            _REGISTERED_FONT_FAMILY = families[0]
    return _REGISTERED_FONT_FAMILY


def apply_font(app: QApplication) -> None:
    """Set the shared application font before widgets are constructed."""
    app.setFont(QFont(font_family(), FONT_SIZE))


def apply(app: QApplication, name: str) -> dict[str, str]:
    """将主题应用到应用级 palette/QSS，并返回当前颜色表。"""
    colors = THEMES.get(name, LIGHT)
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(colors["bg"]))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(colors["fg"]))
    palette.setColor(QPalette.ColorRole.Base, QColor(colors["surface"]))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(colors["surface_alt"]))
    palette.setColor(QPalette.ColorRole.Text, QColor(colors["fg"]))
    palette.setColor(QPalette.ColorRole.Button, QColor(colors["surface"]))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(colors["fg"]))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(colors["selection"]))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(colors["fg"]))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(colors["muted"]))
    app.setPalette(palette)
    apply_font(app)
    app.setStyleSheet(_stylesheet(colors))
    return colors


def mono_font() -> QFont:
    return QFont(font_family(), FONT_SIZE)


def _stylesheet(c: dict[str, str]) -> str:
    return f"""
QWidget {{
    background: {c["bg"]};
    color: {c["fg"]};
}}
QLabel#sectionLabel {{
    font-weight: 600;
}}
QLabel#mutedLabel, QLabel#statusLabel {{
    color: {c["muted"]};
}}
QFrame#workSurface {{
    background: {c["surface"]};
    border: 1px solid {c["border"]};
    border-radius: 6px;
}}
QPlainTextEdit, QTableView {{
    background: {c["surface"]};
    color: {c["fg"]};
    border: 0;
    selection-background-color: {c["selection"]};
    selection-color: {c["fg"]};
}}
QTableView {{
    alternate-background-color: {c["surface_alt"]};
    gridline-color: {c["border"]};
}}
QHeaderView::section {{
    background: {c["surface_alt"]};
    color: {c["fg"]};
    border: 0;
    border-bottom: 1px solid {c["border"]};
    padding: 8px 10px;
    font-weight: 600;
}}
QPushButton, QToolButton {{
    min-height: 30px;
    padding: 0 12px;
    background: {c["surface"]};
    color: {c["fg"]};
    border: 1px solid {c["border"]};
    border-radius: 6px;
}}
QPushButton:hover, QToolButton:hover {{
    background: {c["surface_alt"]};
}}
QPushButton:pressed, QToolButton:pressed {{
    border-color: {c["accent"]};
}}
QPushButton:disabled, QToolButton:disabled {{
    color: {c["muted"]};
    background: {c["surface_alt"]};
}}
QPushButton#accentButton {{
    background: {c["accent"]};
    color: {c["accent_fg"]};
    border-color: {c["accent"]};
    font-weight: 600;
}}
QPushButton#accentButton:hover {{
    background: {c["accent_hover"]};
    border-color: {c["accent_hover"]};
}}
QToolButton#alignmentButton {{
    min-width: 76px;
    padding-right: 8px;
}}
QToolButton#alignmentButton::menu-indicator {{
    subcontrol-origin: padding;
    subcontrol-position: right center;
    right: 5px;
}}
QToolButton#summaryButton {{
    min-height: 24px;
    padding: 0;
    color: {c["accent"]};
    background: transparent;
    border: 0;
    font-weight: 600;
}}
QCheckBox {{
    spacing: 6px;
    padding: 4px 2px;
}}
QMenu {{
    background: {c["surface"]};
    color: {c["fg"]};
    border: 1px solid {c["border"]};
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 24px 6px 10px;
    border-radius: 4px;
}}
QMenu::item:selected {{
    background: {c["selection"]};
}}
QScrollBar:vertical {{
    width: 10px;
    margin: 1px;
    background: transparent;
}}
QScrollBar:horizontal {{
    height: 10px;
    margin: 1px;
    background: transparent;
}}
QScrollBar::handle {{
    min-width: 28px;
    min-height: 28px;
    background: {c["scroll"]};
    border-radius: 5px;
}}
QScrollBar::add-line, QScrollBar::sub-line,
QScrollBar::add-page, QScrollBar::sub-page {{
    width: 0;
    height: 0;
    background: transparent;
}}
QSplitter::handle {{
    background: transparent;
}}
"""
