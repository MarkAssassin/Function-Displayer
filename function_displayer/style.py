from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QIcon, QPainter, QPixmap
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QPushButton

ICONS = {
    'logo': '<rect x="0" y="0" width="24" height="24" rx="6" fill="#3267e8" stroke="none"/><path d="M4 15C8 15 7 6 12 6S15 18 20 18"/>',
    'curve': '<path d="M3 3v18h18M6 15c4 0 4-10 8-10s3 8 7 8"/>',
    'cube': '<path d="M12 2 3 7v10l9 5 9-5V7ZM3 7l9 5 9-5M12 12v10"/>',
    'help': '<circle cx="12" cy="12" r="9.5"/><path d="M9 9a3 3 0 1 1 4 2.8q-1 .4-1 2M12 17h.01"/>',
    'download': '<path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/>',
    'reset': '<path d="M4 10a8.2 8.2 0 1 1 1.2 7M4 4v6h6"/>',
    'grid': '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 3v18M15 3v18"/>',
    'plus': '<path d="M5 12h14M12 5v14"/>',
    'minus': '<path d="M5 12h14"/>',
    'close': '<path d="M6 6l12 12M18 6 6 18"/>',
    'down': '<path d="m6 9 6 6 6-6"/>',
    'move': '<path d="M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3M19 9l3 3-3 3"/>',
    'fit': '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5M4 13c6 0 6-5 10-5s2 6 6 6"/>',
    'code': '<path d="M7 7l-5 5 5 5M17 7l5 5-5 5M14 4l-4 16"/>',
    'undo': '<path d="M4 10h10a6 6 0 0 1 6 6v2M9 5l-5 5 5 5"/>',
    'redo': '<path d="M20 10H10a6 6 0 0 0-6 6v2M15 5l5 5-5 5"/>',
}


def icon(name, color='#50617e'):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
           f'fill="none" stroke="{color}" stroke-width="1.85" stroke-linecap="round" '
           f'stroke-linejoin="round">{ICONS[name]}</svg>')
    pm = QPixmap(96, 96)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    QSvgRenderer(svg.encode()).render(p)
    p.end()
    return QIcon(pm)


def button(text='', glyph=None, tip='', kind='', color='#50617e', size=17):
    btn = QPushButton(text)
    btn.setObjectName(kind)
    btn.setFocusPolicy(Qt.NoFocus)
    btn.setCursor(Qt.PointingHandCursor)
    if glyph:
        btn.setIcon(icon(glyph, color))
        btn.setIconSize(QSize(size, size))
    if tip:
        btn.setToolTip(tip)
        btn.setAccessibleName(tip)
    return btn


STYLE = """
QWidget {color:#1c2942; font-family:"Microsoft YaHei UI","Microsoft YaHei","Noto Sans CJK SC",sans-serif; font-size:14px;}
QWidget#window, QScrollArea#sidebar, QWidget#controls {background:#f3f6fb;}
QFrame#header {background:white; border-bottom:1px solid #dee5f0;}
QFrame#card {background:white; border:1px solid #dfe5ef; border-radius:13px;}
QFrame#segment {background:#edf1f8; border-radius:9px;}
QFrame#divider {background:#e7ecf4; border:none;}
QLabel#brand {font-size:20px; font-weight:bold; color:#172643;}
QLabel#heading {font-weight:bold; font-size:15px;}
QLabel#muted {font-size:12px; color:#78859b;}
QLabel#alert {font-size:13px; color:#c94432;}
QLabel#axis {font-family:Cambria; font-size:19px; font-style:italic;}
QLabel#prefix {font-family:Cambria; font-size:22px; font-style:italic;}
QPushButton {background:transparent; border:none; border-radius:6px; min-height:30px; padding:0 7px; color:#51627c;}
QPushButton:hover {background:#edf2fa; color:#255bd6;}
QPushButton:checked {background:#eaf1ff; color:#225cd8;}
QPushButton:pressed {background:#dce7fc;}
QPushButton#mode {min-width:104px; min-height:34px; font-weight:bold;}
QPushButton#mode:checked {background:white; color:#245dd8;}
QPushButton#primary {background:#3267e8; color:white; padding:0 16px; min-height:36px; font-weight:bold;}
QPushButton#primary:hover {background:#2257d4;}
QPushButton#link {color:#2960dc; font-size:13px;}
QPushButton#add {background:#ebf2ff; color:#2960dc; font-size:13px;}
QPushButton#add:hover {background:#dae8ff;}
QPushButton#tiny {padding:0; min-width:26px; min-height:26px;}
QPushButton#tab {font-size:13px; min-height:27px; padding:0 10px;}
QPushButton#key {font-family:Cambria; font-size:18px; background:#f7f9fd; color:#263955;
    border:1px solid #e5eaf3; min-height:36px; padding:0;}
QPushButton#key:hover {background:#eaf1ff; border-color:#a7c2ff;}
QPushButton#key:pressed {background:#d7e5ff;}
QPushButton::menu-indicator {image:none; width:0;}
QLineEdit#bound {background:#f8fafd; border:1px solid #dfe6f1; border-radius:6px;
    padding:0 9px; min-height:32px; font-family:'Segoe UI'; font-size:14px;}
QLineEdit#bound:focus {background:white; border-color:#477bf1;}
QTableWidget {border:1px solid #e5ebf5; background:white; alternate-background-color:#f7faff;
    selection-background-color:#dbe8ff; selection-color:#1d3969; font-family:'Segoe UI'; font-size:13px;}
QHeaderView::section {background:#eef3fb; border:none; font-family:Cambria; font-size:16px;}
QScrollArea {border:none; background:transparent;}
QScrollBar:vertical {background:transparent; width:7px; margin:0;}
QScrollBar::handle:vertical {background:#cbd5e6; min-height:20px; border-radius:3px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QMenu {background:white; padding:6px; border:1px solid #e0e6ef;}
QMenu::item {padding:8px 20px; border-radius:4px;}
QMenu::item:selected {background:#eaf1ff; color:#285fdd;}
QToolTip {background:#223150; color:white; padding:5px; border:none; border-radius:4px;}
"""
