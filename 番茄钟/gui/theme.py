# -*- coding: utf-8 -*-
"""界面主题：清新绿 + 奶油白的“花园”配色，以及全局 QSS 样式表。"""
from config import COLORS

FONT_CANDIDATES = ["Microsoft YaHei UI", "Microsoft YaHei", "Noto Sans SC", "DengXian", "SimHei",
                   "PingFang SC", "Arial"]
_font_cache = None


def ui_font_family():
    """按顺序挑选一款系统里真实存在的中文字体（离屏截图 / 不同电脑都能正常显示中文）。"""
    global _font_cache
    if _font_cache:
        return _font_cache
    try:
        from PyQt6.QtGui import QFontDatabase
        families = set(QFontDatabase.families())
        for name in FONT_CANDIDATES:
            if name in families:
                _font_cache = name
                break
    except Exception:
        pass
    if not _font_cache:
        _font_cache = "Microsoft YaHei UI"
    return _font_cache


def build_qss():
    font = ui_font_family()
    return f"""
* {{
    font-family: "{font}", "Segoe UI Emoji", "Segoe UI Symbol", "Microsoft YaHei", "PingFang SC", sans-serif;
    font-size: 14px;
    color: {COLORS['text']};
}}
QMainWindow, QDialog, QWidget#pageRoot {{
    background-color: {COLORS['bg']};
}}
QWidget#transparent {{
    background: transparent;
}}
QLabel#pageTitle {{
    font-size: 24px;
    font-weight: 700;
    color: {COLORS['text']};
}}
QLabel#pageSubtitle {{
    font-size: 13px;
    color: {COLORS['muted']};
}}
QLabel#sectionTitle {{
    font-size: 16px;
    font-weight: 700;
    color: {COLORS['text']};
}}
QLabel#muted {{
    color: {COLORS['muted']};
    font-size: 13px;
}}
QLabel#statValue {{
    font-size: 28px;
    font-weight: 700;
    color: {COLORS['primary_dark']};
}}
QLabel#statLabel {{
    font-size: 13px;
    color: {COLORS['muted']};
}}
QLabel#bigClock {{
    font-size: 46px;
    font-weight: 700;
    color: {COLORS['text']};
}}
QFrame#card {{
    background-color: {COLORS['card']};
    border-radius: 18px;
    border: 1px solid {COLORS['border']};
}}
QFrame#softCard {{
    background-color: {COLORS['primary_light']};
    border-radius: 14px;
    border: none;
}}
QFrame#sidebar {{
    background-color: #244D40;
    border: none;
}}
QFrame#topbar {{
    background-color: {COLORS['card']};
    border-bottom: 1px solid {COLORS['border']};
}}
QLabel#sidebarTitle {{
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 700;
}}
QLabel#sidebarSub {{
    color: #A9D6C2;
    font-size: 12px;
}}
QLabel#sidebarUser {{
    color: #E8F5EE;
    font-size: 13px;
}}
QPushButton {{
    background-color: {COLORS['primary']};
    color: #FFFFFF;
    border: none;
    border-radius: 10px;
    padding: 8px 16px;
    font-size: 14px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: #57BE88;
}}
QPushButton:pressed {{
    background-color: {COLORS['primary_dark']};
}}
QPushButton:disabled {{
    background-color: #C7D8CF;
    color: #F2F6F4;
}}
QPushButton#secondary {{
    background-color: {COLORS['primary_light']};
    color: {COLORS['primary_dark']};
}}
QPushButton#secondary:hover {{
    background-color: #D2EBDB;
}}
QPushButton#ghost {{
    background-color: transparent;
    color: {COLORS['primary_dark']};
    border: 1px solid {COLORS['border']};
}}
QPushButton#ghost:hover {{
    background-color: {COLORS['primary_light']};
}}
QPushButton#danger {{
    background-color: {COLORS['danger']};
    color: #FFFFFF;
}}
QPushButton#danger:hover {{
    background-color: #EE8170;
}}
QPushButton#danger:disabled, QPushButton#warn:disabled, QPushButton#secondary:disabled {{
    background-color: #E3ECE6;
    color: #9FB3A9;
}}
QPushButton#warn {{
    background-color: {COLORS['accent']};
    color: #5B3D00;
}}
QPushButton#warn:hover {{
    background-color: #FFC766;
}}
QPushButton#modeBtn {{
    background-color: #EAF4EE;
    color: {COLORS['primary_dark']};
    border-radius: 9px;
    padding: 6px 6px;
    font-size: 12.5px;
    font-weight: 600;
}}
QPushButton#modeBtn:hover {{
    background-color: #D8ECDF;
}}
QPushButton#modeBtn:checked {{
    background-color: {COLORS['primary']};
    color: #FFFFFF;
}}
QPushButton#modeBtn:disabled {{
    background-color: #EFF4F1;
    color: #9FB3A9;
}}
QPushButton#sideBtn {{
    background-color: rgba(255, 255, 255, 0.10);
    color: #DCEFE5;
    border-radius: 9px;
    padding: 7px 10px;
    font-size: 13px;
    font-weight: 500;
}}
QPushButton#sideBtn:hover {{
    background-color: rgba(255, 255, 255, 0.22);
    color: #FFFFFF;
}}
QLabel#chip {{
    background-color: {COLORS['primary_light']};
    color: {COLORS['primary_dark']};
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 600;
}}
QLabel#chipWarn {{
    background-color: #FFF0D6;
    color: #9A5B00;
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton#navBtn {{
    background-color: transparent;
    color: #CFE8DC;
    text-align: left;
    padding: 11px 16px;
    border-radius: 12px;
    font-size: 15px;
    font-weight: 500;
}}
QPushButton#navBtn:hover {{
    background-color: rgba(255, 255, 255, 0.10);
    color: #FFFFFF;
}}
QPushButton#navBtn:checked {{
    background-color: rgba(255, 255, 255, 0.20);
    color: #FFFFFF;
    font-weight: 700;
}}
QPushButton#homeBtn {{
    background-color: rgba(255, 255, 255, 0.95);
    color: {COLORS['primary_dark']};
    border: 2px solid {COLORS['primary']};
    border-radius: 18px;
    font-size: 20px;
    font-weight: 700;
    padding: 16px 28px;
}}
QPushButton#homeBtn:hover {{
    background-color: {COLORS['primary_light']};
    border-color: {COLORS['primary_dark']};
}}
QPushButton#homeQuit {{
    background-color: rgba(255, 255, 255, 0.75);
    color: #6A7A73;
    border: 2px solid #CBD9D0;
    border-radius: 18px;
    font-size: 18px;
    font-weight: 600;
    padding: 12px 28px;
}}
QPushButton#homeQuit:hover {{
    background-color: #FFFFFF;
}}
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {{
    background-color: #FFFFFF;
    border: 1px solid {COLORS['border']};
    border-radius: 9px;
    padding: 6px 10px;
    selection-background-color: {COLORS['primary']};
}}
QSpinBox {{
    padding: 6px 10px;
    padding-right: 8px;
}}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
    width: 0px;
    height: 0px;
    border: none;
}}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDateEdit:focus {{
    border: 1.5px solid {COLORS['primary']};
}}
QComboBox::drop-down {{
    border: none;
    width: 22px;
}}
QComboBox QAbstractItemView {{
    background: #FFFFFF;
    border: 1px solid {COLORS['border']};
    selection-background-color: {COLORS['primary_light']};
    selection-color: {COLORS['text']};
    outline: none;
}}
QTableWidget, QListWidget {{
    background-color: #FFFFFF;
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    gridline-color: #EDF3EE;
    alternate-background-color: #FAFCF9;
    outline: none;
}}
QTableWidget::item {{
    padding: 4px 6px;
}}
QTableWidget::item:selected {{
    background-color: {COLORS['primary_light']};
    color: {COLORS['text']};
}}
QHeaderView::section {{
    background-color: #EEF6F0;
    color: {COLORS['primary_dark']};
    border: none;
    border-bottom: 1px solid {COLORS['border']};
    padding: 8px 6px;
    font-weight: 700;
}}
QScrollArea {{
    border: none;
    background: transparent;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 9px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #BFD8C9;
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 9px;
}}
QScrollBar::handle:horizontal {{
    background: #BFD8C9;
    border-radius: 4px;
    min-width: 30px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}
QProgressBar {{
    border: none;
    border-radius: 6px;
    background-color: #E7F0EA;
    text-align: center;
    height: 12px;
    font-size: 11px;
    color: {COLORS['primary_dark']};
}}
QProgressBar::chunk {{
    background-color: {COLORS['primary']};
    border-radius: 6px;
}}
QToolTip {{
    background-color: #244D40;
    color: #FFFFFF;
    border: none;
    padding: 5px 8px;
}}
QCheckBox {{
    spacing: 6px;
}}
QMenu {{
    background: #FFFFFF;
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 20px;
    border-radius: 6px;
}}
QMenu::item:selected {{
    background: {COLORS['primary_light']};
}}
"""


def apply_theme(app):
    from PyQt6.QtGui import QFont
    app.setStyle("Fusion")
    font = QFont(ui_font_family(), 10)
    font.setFamilies([ui_font_family(), "Segoe UI Emoji", "Segoe UI Symbol"])
    app.setFont(font)
    app.setStyleSheet(build_qss())