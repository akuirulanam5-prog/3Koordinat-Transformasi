"""Scientific Dark & Light Qt Style Sheets (QSS) for Koordinat Bola Langit v2.0.

Design system:
- Deep navy/graphite dark scientific theme (#0B111C canvas, #111927 panel, #182234 elevated)
- Crisp 1px hairline borders, high-contrast typography, color-coded coordinate accents:
  Horizon (#4A9EFF), Equatorial (#2DD4BF), Ecliptic (#F59E0B), Triangle (#A78BFA).
- Optimized for 1366x768 and 1920x1080 Windows displays.
"""

from __future__ import annotations

DARK_QSS = """
QMainWindow, QWidget {
    background-color: #0B111C;
    color: #E2E8F0;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 9pt;
}
QMenuBar {
    background-color: #0F1726;
    color: #E2E8F0;
    border-bottom: 1px solid #1E293B;
    padding: 2px 4px;
}
QMenuBar::item:selected {
    background-color: #1E293B;
    border-radius: 3px;
}
QMenu {
    background-color: #111927;
    color: #E2E8F0;
    border: 1px solid #263449;
}
QMenu::item:selected {
    background-color: #2563EB;
    color: #FFFFFF;
}
QToolBar {
    background-color: #111927;
    border-bottom: 1px solid #1E293B;
    spacing: 4px;
    padding: 3px 6px;
}
QStatusBar {
    background-color: #0F1726;
    color: #94A3B8;
    border-top: 1px solid #1E293B;
}
QDockWidget {
    titlebar-close-icon: none;
    color: #CBD5E1;
}
QDockWidget::title {
    background-color: #131D2E;
    padding: 5px 8px;
    border-bottom: 1px solid #1E293B;
    font-weight: 600;
}
QTabWidget::pane {
    border: 1px solid #1E293B;
    background-color: #111927;
    border-radius: 4px;
}
QTabBar::tab {
    background-color: #0F1726;
    color: #94A3B8;
    padding: 6px 10px;
    border: 1px solid #1E293B;
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background-color: #182234;
    color: #F8FAFC;
    border-bottom: 2px solid #4A9EFF;
    font-weight: 600;
}
QGroupBox {
    background-color: #111927;
    border: 1px solid #1F2D42;
    border-radius: 6px;
    margin-top: 10px;
    padding: 10px 8px 8px 8px;
    font-weight: 600;
    color: #CBD5E1;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
    color: #93C5FD;
}
QFrame#ViewportCard {
    background-color: #0B111C;
    border: 1px solid #223047;
    border-radius: 6px;
}
QFrame#ViewportHeader {
    background-color: #131C2D;
    border-bottom: 1px solid #1F2D42;
    border-top-left-radius: 5px;
    border-top-right-radius: 5px;
}
QLabel#ViewportTitle {
    color: #F1F5F9;
    font-weight: 600;
    font-size: 9pt;
    background: transparent;
}
QLabel#ViewportBadge {
    color: #94A3B8;
    background-color: #1E293B;
    border-radius: 3px;
    padding: 1px 5px;
    font-size: 8pt;
}
QFrame#CardBox {
    background-color: #141E30;
    border: 1px solid #223047;
    border-radius: 6px;
    padding: 6px;
}
QPushButton {
    background-color: #182336;
    color: #E2E8F0;
    border: 1px solid #2B3B55;
    border-radius: 4px;
    padding: 4px 10px;
}
QPushButton:hover {
    background-color: #21314B;
    border-color: #4A9EFF;
}
QPushButton:pressed {
    background-color: #1E3A5F;
}
QPushButton:checked {
    background-color: #1D4ED8;
    border-color: #60A5FA;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#PrimaryBtn {
    background-color: #2563EB;
    border-color: #3B82F6;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#PrimaryBtn:hover {
    background-color: #1D4ED8;
}
QPushButton#ViewportMiniBtn {
    padding: 2px 7px;
    font-size: 8pt;
    background-color: #1B273B;
}
QComboBox, QDoubleSpinBox, QSpinBox, QLineEdit, QDateTimeEdit {
    background-color: #0D1522;
    color: #F1F5F9;
    border: 1px solid #263449;
    border-radius: 4px;
    padding: 3px 6px;
    min-height: 22px;
}
QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus, QLineEdit:focus {
    border-color: #4A9EFF;
}
QComboBox QAbstractItemView {
    background-color: #111927;
    color: #E2E8F0;
    selection-background-color: #2563EB;
}
QComboBox#ViewportMiniCombo {
    min-height: 18px;
    padding: 1px 5px;
    font-size: 8pt;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QScrollBar:vertical {
    background: #0F1726;
    width: 8px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background: #2C3D58;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QCheckBox {
    spacing: 6px;
    background: transparent;
}
QTreeWidget, QListWidget, QTableWidget, QTextBrowser, QPlainTextEdit, QTextEdit {
    background-color: #0D1522;
    color: #E2E8F0;
    border: 1px solid #1F2D42;
    border-radius: 4px;
}
QHeaderView::section {
    background-color: #141E30;
    color: #93C5FD;
    border: 1px solid #1F2D42;
    padding: 4px;
    font-weight: 600;
}
QLabel#MonoValue {
    font-family: "Cascadia Mono", "Consolas", monospace;
    color: #F8FAFC;
    font-weight: 600;
    background: transparent;
}
QLabel#MutedText {
    color: #94A3B8;
    font-size: 8.5pt;
    background: transparent;
}
"""

LIGHT_QSS = """
QMainWindow, QWidget {
    background-color: #F4F7FB;
    color: #0F172A;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 9pt;
}
QMenuBar, QToolBar, QStatusBar {
    background-color: #FFFFFF;
    color: #0F172A;
    border-bottom: 1px solid #CBD5E1;
}
QGroupBox {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    margin-top: 10px;
    padding: 10px 8px 8px 8px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
    color: #1D4ED8;
}
QFrame#ViewportCard {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
}
QFrame#ViewportHeader {
    background-color: #EFF4FA;
    border-bottom: 1px solid #CBD5E1;
}
QFrame#CardBox {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px;
}
QPushButton {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #94A3B8;
    border-radius: 4px;
    padding: 4px 10px;
}
QPushButton:hover {
    background-color: #EFF6FF;
    border-color: #2563EB;
}
QPushButton:checked, QPushButton#PrimaryBtn {
    background-color: #2563EB;
    color: #FFFFFF;
    border-color: #1D4ED8;
    font-weight: 600;
}
QComboBox, QDoubleSpinBox, QSpinBox, QLineEdit {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 4px;
    padding: 3px 6px;
    min-height: 22px;
}
QTabBar::tab {
    background-color: #E2E8F0;
    color: #334155;
    padding: 6px 10px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}
QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #0F172A;
    border-bottom: 2px solid #2563EB;
    font-weight: 600;
}
QLabel#MonoValue {
    font-family: "Cascadia Mono", "Consolas", monospace;
    color: #0F172A;
    font-weight: 600;
}
QLabel#MutedText {
    color: #475569;
    font-size: 8.5pt;
}
"""


def get_stylesheet(theme: str) -> str:
    return LIGHT_QSS if theme == "light" else DARK_QSS
