"""函数显示器主窗口与应用初始化。"""
import sys
from pathlib import Path

import numpy as np
from PyQt5.QtCore import Qt, QTimer, QSize
from PyQt5.QtGui import QFontDatabase, QIcon, QKeySequence
from PyQt5.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QVBoxLayout, QWidget, QButtonGroup,
    QStackedWidget, QLabel, QMenu, QScrollArea, QLineEdit, QGridLayout,
    QFileDialog, QMessageBox, QShortcut, QSizePolicy,
)

from .editor import MathEdit, template_icon
from .formula import Formula, FormulaError
from .plots import Plane, Surface, BLUE, COLORS, fmt, valid
from .style import icon, button, STYLE
from .values import ValuePanel

DEFAULTS = [(-7., 7., -2., 2.), (-6., 6., -6., 6.)]
EXAMPLES = [
    [
        ('正弦与余弦', ['sin(x)', 'cos(x)'], DEFAULTS[0]),
        ('二次函数与直线', ['x^2-2', 'x+1'], (-5, 5, -4, 8)),
        ('分式与渐近线', ['frac(1,x)'], (-5, 5, -4, 4)),
        ('阻尼振荡', ['e^(-0.2x)cos(3x)'], (0, 14, -1.2, 1.2)),
        ('指数与对数', ['e^x', 'ln(x)', 'x'], (-3, 6, -3, 6)),
        ('半圆', ['sqrt(9-x^2)', '-sqrt(9-x^2)'], (-5, 5, -4, 4)),
        ('不同底数的对数', ['log_2(x)', 'log_3(x)', 'log_(1/2)(x)'], (-1, 9, -4, 4)),
    ],
    [
        ('径向波纹', ['sinc(sqrt(x^2+y^2))'], DEFAULTS[1]),
        ('波浪曲面', ['sin(x)cos(y)'], DEFAULTS[1]),
        ('马鞍面', ['x^2-y^2'], (-3, 3, -3, 3)),
        ('高斯曲面', ['e^(-(x^2+y^2))'], (-3, 3, -3, 3)),
        ('上半球', ['sqrt(9-x^2-y^2)'], (-3, 3, -3, 3)),
        ('抛物面', ['x^2+y^2'], (-4, 4, -4, 4)),
    ],
]

KEYS = [
    [('x', 'x'), ('y', 'y'), ('π', 'π'), ('e', 'e'), ('(  )', '(@)'),
     ('ᵃ⁄ᵦ', 'frac(@,)'), ('x²', '^2'), ('xⁿ', '^(@)'), ('√x', 'sqrt(@)'), ('|x|', 'abs(@)'),
     ('+', '+'), ('−', '-'), ('×', '*'), ('÷', '/'), ('eˣ', 'e^(@)')],
    [(f, f + '(@)') for f in ('sin','cos','tan','cot','sec','asin','acos','atan','sinh','cosh',
                               'ln','lg')] + [('logₐ','log_(@)()'), ('exp','exp(@)'), ('sinc','sinc(@)')],
    [('∛x','cbrt(@)'), ('ⁿ√x','root(@,)'), ('log₂','log_2(@)'), ('csc','csc(@)'), ('tanh','tanh(@)'),
     ('min','min(@,)'), ('max','max(@,)'), ('mod','mod(@,)'), ('sign','sign(@)'), ('round','round(@)'),
     ('⌊x⌋','floor(@)'), ('⌈x⌉','ceil(@)'), ('1/x','frac(1,@)'), ('10ˣ','10^(@)'), (',',',')],
]


def layout(widget=None, horizontal=False, margins=0, gap=8):
    box = (QHBoxLayout if horizontal else QVBoxLayout)(widget)
    box.setContentsMargins(*((margins,)*4 if isinstance(margins, int) else margins))
    box.setSpacing(gap)
    return box


def frame(name='card'):
    f = QFrame()
    f.setObjectName(name)
    return f


def label(text, kind=''):
    w = QLabel(text)
    w.setObjectName(kind)
    w.setTextFormat(Qt.PlainText)
    return w


def divider(vertical=False):
    line = frame('divider')
    if vertical:
        line.setFixedSize(1, 18)
    else:
        line.setFixedHeight(1)
    return line


class Entry(QFrame):
    def __init__(self, app, text, color, shown):
        super().__init__()
        self.setObjectName('entry')
        self.color = color
        self.error = ''
        self.setFixedHeight(68)
        row = layout(self, True, (9, 1, 7, 1), 6)
        self.dot = button(tip='显示或隐藏此曲线')
        self.dot.setFixedSize(22, 22)
        self.dot.setCheckable(True)
        self.dot.setChecked(shown)
        self.dot.setStyleSheet(f"""
            QPushButton {{ border:2px solid {color}; border-radius:8px; margin:3px;
                           padding:0; min-height:0; background:white; }}
            QPushButton:checked {{ background:{color}; }}
        """)
        self.dot.clicked.connect(app.redraw)
        if app.mode:
            self.dot.setDisabled(True)
            self.dot.setCursor(Qt.ArrowCursor)
            self.dot.setToolTip('三维曲面')
        row.addWidget(self.dot)
        row.addWidget(label('z =' if app.mode else 'y =', 'prefix'))
        self.edit = MathEdit(text)
        self.edit.setAccessibleName('函数表达式')
        self.edit.activated.connect(lambda: app.activate(self))
        self.edit.textChanged.connect(lambda: app.timer.start())
        self.edit.returnPressed.connect(app.redraw)
        self.edit.raw = app.source.isChecked()
        row.addWidget(self.edit, 1)
        remove = button(glyph='close', tip='删除函数' if not app.mode else '清空公式', kind='tiny', size=15)
        remove.clicked.connect(lambda: app.remove_entry(self))
        row.addWidget(remove)

    def mark(self, active):
        border = '#e37b65' if self.error else '#6895f4' if active else '#dde4ef'
        bg = '#fff9f8' if self.error else '#f7faff' if active else 'white'
        self.setStyleSheet(f'QFrame#entry {{background:{bg};border:1px solid {border};border-radius:9px;}}')
        self.setToolTip(self.error)


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName('window')
        self.setWindowTitle('函数显示器')
        self.setMinimumSize(880, 570)
        avail = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1260, avail.width()-44), min(818, avail.height()-80))
        self.timer = QTimer(self, singleShot=True, interval=190)
        self.timer.timeout.connect(self.redraw)
        self.mode = 0
        self.entries = []
        self.active = None
        self.presets = [list(b) for b in DEFAULTS]
        self.saved = [([(s, COLORS[i], True) for i,s in enumerate(ex[0][1])], DEFAULTS[m])
                      for m,ex in enumerate(EXAMPLES)]
        root = layout(self, gap=0)
        root.addWidget(self.header())
        body = layout(horizontal=True, margins=(18,16,18,18), gap=16)
        root.addLayout(body, 1)
        body.addWidget(self.sidebar())
        body.addWidget(self.plot_card(), 1)
        self.switch(0)
        QShortcut(QKeySequence('Ctrl+S'), self, self.export)
        QShortcut(QKeySequence('F2'), self, self.source.click)
        QShortcut(QKeySequence('F1'), self, self.help)
        QShortcut(QKeySequence('Ctrl+0'), self, self.reset)

    def header(self):
        bar = frame('header')
        bar.setFixedHeight(68)
        h = layout(bar, True, (22,0,22,0), 10)
        logo = label('')
        logo.setPixmap(self.windowIcon().pixmap(QSize(35, 35)))
        h.addWidget(logo)
        h.addWidget(label('函数显示器','brand'))
        h.addSpacing(44)
        h.addStretch()
        segment = frame('segment')
        segment.setFixedHeight(42)
        buttons = layout(segment, True, 4, 3)
        self.modes = QButtonGroup(self)
        for i, (text, glyph) in enumerate(((' 二维曲线', 'curve'), (' 三维曲面', 'cube'))):
            btn = button(text, glyph, kind='mode')
            btn.setCheckable(True)
            self.modes.addButton(btn, i)
            buttons.addWidget(btn)
            btn.clicked.connect(lambda checked, m=i: self.switch(m) if m != self.mode else None)
        h.addWidget(segment)
        h.addStretch()
        help_btn = button(' 帮助', 'help', '输入说明与快捷键  F1')
        help_btn.clicked.connect(self.help)
        h.addWidget(help_btn)
        export = button(' 导出图片', 'download', '保存 PNG 图片  Ctrl+S','primary','white')
        export.clicked.connect(self.export)
        h.addWidget(export)
        return bar

    def sidebar(self):
        scroll = QScrollArea()
        scroll.setObjectName('sidebar')
        scroll.setFixedWidth(372)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        controls = QWidget()
        controls.setObjectName('controls')
        scroll.setWidget(controls)
        self.scroll = scroll
        column = layout(controls, gap=12)
        card = frame()
        column.addWidget(card)
        top = layout(card, margins=(16,13,16,15), gap=10)
        title = layout(horizontal=True)
        top.addLayout(title)
        title.addWidget(label('函数表达式', 'heading'))
        title.addStretch()
        self.example = button('载入示例', 'down', kind='link', color=BLUE, size=15)
        self.example.setLayoutDirection(Qt.RightToLeft)
        self.menu = QMenu(self.example)
        self.example.setMenu(self.menu)
        title.addWidget(self.example)
        self.add = button(' 添加', 'plus', '添加一条曲线', 'add', BLUE, 15)
        self.add.clicked.connect(lambda: self.add_entry())
        title.addWidget(self.add)
        self.list_layout = layout()
        top.addLayout(self.list_layout)
        self.warning = label('', 'alert')
        self.warning.setWordWrap(True)
        top.addWidget(self.warning)
        tools = layout(horizontal=True, gap=3)
        tools.addWidget(label('公式键盘','heading'))
        tools.addStretch()
        for glyph, tip, action in [('undo','撤销  Ctrl+Z','undo'), ('redo','重做  Ctrl+Y','redo')]:
            btn = button(glyph=glyph, tip=tip, kind='tiny')
            btn.clicked.connect(lambda _, name=action: getattr(self.active.edit, name)())
            tools.addWidget(btn)
        self.source = button(glyph='code', tip='切换纯文本编辑  F2',kind='tiny')
        self.source.setCheckable(True)
        self.source.clicked.connect(self.toggle_source)
        tools.addWidget(self.source)
        top.addSpacing(1)
        top.addWidget(divider())
        top.addLayout(tools)
        tabs = layout(horizontal=True, gap=4)
        top.addLayout(tabs)
        self.keyboards = QStackedWidget()
        self.tab_group = QButtonGroup(self)
        self.y_key = None
        for i, name in enumerate(('常用', '函数', '更多')):
            tab = button(name, kind='tab')
            tab.setCheckable(True)
            tab.setChecked(i == 0)
            self.tab_group.addButton(tab)
            tab.clicked.connect(lambda _, idx=i: self.keyboards.setCurrentIndex(idx))
            tabs.addWidget(tab)
            panel = QWidget()
            grid = QGridLayout(panel)
            grid.setContentsMargins(0,0,0,0)
            grid.setSpacing(6)
            for j, (caption, pattern) in enumerate(KEYS[i]):
                key = button(caption, tip=pattern.replace('@', '□'), kind='key')
                sample = {'frac(@,)': 'frac(a,b)', 'sqrt(@)': 'sqrt(x)', 'abs(@)': 'abs(x)',
                          '^(@)': 'x^(n)', 'frac(1,@)': 'frac(1,x)',
                          'log_(@)()': 'log_a', 'log_2(@)': 'log_2'}.get(pattern)
                if pattern.startswith('log_'):
                    key.setToolTip('先输入底数，按 Tab 填写真数' if '()' in pattern else '以 2 为底的对数')
                    key.setAccessibleName(caption)
                if sample:
                    key.setText('')
                    key.setIcon(template_icon(sample))
                    key.setIconSize(QSize(48,32))
                key.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
                if caption == 'y':
                    self.y_key = key
                    key.clicked.connect(lambda: self.active.edit.insert_template('y' if self.mode else '^3'))
                else:
                    key.clicked.connect(lambda _, template=pattern: self.active.edit.insert_template(template))
                grid.addWidget(key, j//5, j%5)
                grid.setColumnStretch(j%5,1)
            self.keyboards.addWidget(panel)
        tabs.addStretch()
        top.addWidget(self.keyboards)
        top.addWidget(label('Tab 跳至下一处填空，回车立即绘图', 'muted'))
        ranges = frame()
        column.addWidget(ranges)
        inner = layout(ranges, margins=(16,12,16,16), gap=9)
        heading = layout(horizontal=True)
        heading.addWidget(label('坐标范围', 'heading'))
        heading.addStretch()
        self.auto = button('适应曲线', 'fit', '按当前 x 范围调整纵轴', 'link', BLUE, 16)
        self.auto.clicked.connect(self.fit)
        heading.addWidget(self.auto)
        inner.addLayout(heading)
        self.fields = []
        for axis in ('x', 'y'):
            row = layout(horizontal=True, gap=10)
            name = label(axis, 'axis')
            name.setFixedWidth(18)
            row.addWidget(name)
            for idx in range(2):
                if idx:
                    row.addWidget(label('至', 'muted'))
                edit = QLineEdit()
                edit.setObjectName('bound')
                edit.setAccessibleName(axis + ('最大值' if idx else '最小值'))
                edit.setMinimumWidth(50)
                edit.setMaxLength(24)
                edit.editingFinished.connect(self.apply_bounds)
                self.fields.append(edit)
                row.addWidget(edit, 1)
            inner.addLayout(row)
        self.range_warning = label('', 'alert')
        self.range_warning.hide()
        inner.addWidget(self.range_warning)
        self.values = ValuePanel()
        self.values.expanded.connect(lambda: scroll.ensureWidgetVisible(self.values, 0, 0))
        column.addWidget(self.values, 1)
        return scroll

    def plot_card(self):
        card = frame()
        col = layout(card, margins=(1,1,1,1), gap=0)
        bar = layout(horizontal=True, margins=(17,10,12,10), gap=5)
        col.addLayout(bar)
        self.plot_title = label('绘图区域', 'heading')
        bar.addWidget(self.plot_title)
        bar.addStretch()
        self.equal = button('1:1', tip='让 x、y 轴单位长度相同')
        self.equal.clicked.connect(self.equal_axes)
        bar.addWidget(self.equal)
        self.grid = button(' 网格', 'grid', '显示或隐藏网格')
        self.grid.setCheckable(True)
        self.grid.setChecked(True)
        self.grid.clicked.connect(self.toggle_grid)
        bar.addWidget(self.grid)
        bar.addSpacing(5)
        bar.addWidget(divider(True))
        for glyph, tip, factor in (('minus','缩小',1.25), ('plus','放大',.8)):
            zoom = button(glyph=glyph, tip=tip, size=18)
            zoom.clicked.connect(lambda _, f=factor: self.canvas.currentWidget().zoom(f))
            bar.addWidget(zoom)
        reset = button(' 复位', 'reset', '恢复初始视图  Ctrl+0')
        reset.clicked.connect(self.reset)
        bar.addWidget(reset)
        col.addWidget(divider())
        self.canvas = QStackedWidget()
        self.plane = Plane()
        self.surface = Surface()
        self.canvas.addWidget(self.plane)
        self.canvas.addWidget(self.surface)
        col.addWidget(self.canvas, 1)
        col.addWidget(divider())
        footer = layout(horizontal=True, margins=(17,11,17,11))
        move = label('')
        move.setPixmap(icon('move','#8392a9').pixmap(15,15))
        footer.addWidget(move)
        self.hint = label('', 'muted')
        footer.addWidget(self.hint)
        footer.addStretch()
        self.coords = label('', 'muted')
        footer.addWidget(self.coords)
        self.plane.readout.connect(self.coords.setText)
        self.plane.boundsChanged.connect(self.sync_bounds)
        col.addLayout(footer)
        return card

    def activate(self, entry):
        self.active = entry
        for row in self.entries:
            row.mark(row is entry)

    def add_entry(self, text='', color=None, shown=True):
        if len(self.entries) >= len(COLORS):
            return
        color = color or next(c for c in COLORS if all(e.color != c for e in self.entries))
        entry = Entry(self, text, color, shown)
        self.list_layout.addWidget(entry)
        self.entries.append(entry)
        self.activate(entry)
        entry.edit.setFocus()
        self.add.setEnabled(len(self.entries) < len(COLORS))
        if not text:
            QTimer.singleShot(0, self.ensure_visible)

    def ensure_visible(self):
        self.scroll.ensureWidgetVisible(self.active, 0, 10)

    def remove_entry(self, entry):
        if len(self.entries) == 1:
            entry.edit.clear()
            entry.dot.setChecked(True)
        else:
            self.entries.remove(entry)
            self.list_layout.removeWidget(entry)
            entry.hide()
            entry.deleteLater()
            self.add.setEnabled(True)
            if entry is self.active:
                self.activate(self.entries[-1])
        self.active.edit.setFocus()
        self.redraw()

    def load(self, rows, bounds):
        while self.entries:
            old = self.entries.pop()
            self.list_layout.removeWidget(old)
            old.hide()
            old.deleteLater()
        for args in rows:
            self.add_entry(*args)
        self.activate(self.entries[0])
        self.active.edit.setFocus()
        self.scroll.verticalScrollBar().setValue(0)
        self.sync_bounds(bounds)
        self.redraw()

    def switch(self, mode):
        if self.entries:
            rows = [(e.edit.text(), e.color, e.dot.isChecked()) for e in self.entries]
            self.saved[self.mode] = (rows, self.bounds)
        self.mode = mode
        self.modes.button(mode).setChecked(True)
        self.canvas.setCurrentIndex(mode)
        self.add.setVisible(not mode)
        self.auto.setVisible(not mode)
        self.equal.setVisible(not mode)
        self.y_key.setText('y' if mode else 'x³')
        self.y_key.setToolTip('y' if mode else '三次方')
        self.hint.setText('拖动旋转视角    ·    滚轮缩放' if mode else '拖动平移    ·    滚轮缩放    ·    悬停查看坐标')
        self.coords.clear()
        self.menu.clear()
        for i, (title, _, _) in enumerate(EXAMPLES[mode]):
            action = self.menu.addAction(title)
            action.triggered.connect(lambda _, idx=i: self.example_at(idx))
        self.load(*self.saved[mode])

    def example_at(self, i):
        _, texts, bounds = EXAMPLES[self.mode][i]
        self.presets[self.mode] = bounds
        if self.mode:
            self.surface.reset()
        self.load([(s, COLORS[j], True) for j, s in enumerate(texts)], bounds)

    def toggle_source(self, checked):
        for row in self.entries:
            row.edit.raw = checked
            row.edit.update()
        self.active.edit.setFocus()

    def toggle_grid(self, checked):
        self.plane.grid = self.surface.grid = checked
        self.plane.refresh()
        if self.mode:
            self.surface.ax.grid(checked)
            self.surface.draw_idle()

    def sync_bounds(self, bounds):
        self.bounds = tuple(bounds)
        for edit, value in zip(self.fields, bounds):
            edit.setText(fmt(value))
        self.range_warning.hide()

    def apply_bounds(self):
        try:
            values = tuple(float(e.text()) for e in self.fields)
            if not valid(values):
                raise ValueError()
        except ValueError:
            self.range_warning.setText('请填入有效范围，左端需小于右端')
            self.range_warning.show()
            return
        self.range_warning.hide()
        if values != self.bounds:
            self.sync_bounds(values)
            self.redraw()

    def fit(self):
        self.redraw()
        l, r = self.bounds[:2]
        curves = [fn(np.linspace(l, r, 1601)) for _, fn in self.plane.curves]
        if curves:
            values = np.concatenate(curves)
            finite = values[np.isfinite(values)]
            if finite.size:
                low, high = np.percentile(finite, [1, 99])
                margin = max((high-low)*.13, .1)
                self.plane.set_bounds((l, r, low-margin, high+margin))

    def equal_axes(self):
        l, r, b, t = self.bounds
        half = (r-l)*self.plane.height()/(2*self.plane.width())
        center = (t+b)/2
        self.plane.set_bounds((l, r, center-half, center+half))

    def reset(self):
        self.sync_bounds(self.presets[self.mode])
        if self.mode:
            self.surface.reset()
        self.redraw()

    def redraw(self):
        self.timer.stop()
        curves, warnings, table = [], [], []
        for i, row in enumerate(self.entries):
            row.error = ''
            if row.dot.isChecked() and row.edit.text().strip():
                try:
                    fn = Formula(row.edit.text(), self.mode)
                    curves.append((row.color, fn))
                    table.append((i+1, row.color, fn))
                except FormulaError as error:
                    row.error = str(error)
                    warnings.append(f'第 {i+1} 行  {error}')
            row.mark(row is self.active)
        if self.mode:
            ok = self.surface.plot(curves[0][1] if curves else None, self.bounds)
            if curves and not ok:
                warnings.append('当前范围内没有可显示的实数值')
        else:
            self.plane.bounds = self.bounds
            self.plane.curves = curves
            self.plane.refresh()
            if curves and not any(np.isfinite(fn(np.linspace(*self.bounds[:2], 401))).any()
                                  for _,fn in curves):
                warnings.append('当前范围内没有可显示的实数值')
        self.values.set_functions(table, bool(self.mode))
        self.warning.setText('\n'.join(warnings))
        self.warning.setVisible(bool(warnings))

    def export(self):
        self.redraw()
        filename, _ = QFileDialog.getSaveFileName(self, '导出图片', str(Path.home()/'函数图像.png'), 'PNG 图片 (*.png)')
        if filename:
            if not filename.lower().endswith('.png'):
                filename += '.png'
            try:
                if not self.canvas.currentWidget().export(filename):
                    raise OSError('无法写入该文件')
            except OSError as error:
                QMessageBox.warning(self, '导出失败', str(error))

    def help(self):
        QMessageBox.information(self, '使用帮助',
            '二维模式输入 y = f(x)，三维模式输入 z = f(x,y)。可省略等号左侧。'
            '二维最多叠加六条曲线，点击彩色圆点可隐藏或显示曲线。\n\n'
            '点击公式键盘插入模板，选中文字后可套用根号、分式等。'
            '用方向键或鼠标移动光标，Tab 跳到下一处填空。F2 切换纯文本模式。\n\n'
            '输入示例\n2x、(x+1)(x-2)、x^2、sqrt(x)、frac(1,x)、|x|\n'
            'sin(x)、cos(πx)、ln(x)、lg(x)、log₂(x)、root(3,x)\n'
            '三角函数使用弧度。log(x) 是自然对数。使用函数页的对数模板，'
            '在右下角输入底数，按 Tab 填写真数。纯文本可输入 log_2(x)。\n\n'
            '编辑后自动绘制。回车立即更新，Ctrl+0 复位，Ctrl+S 导出 PNG。\n'
            '曲线和曲面采用数值采样。间断点、振荡密集处可缩小坐标范围查看。')


def create_app():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parents[1] / 'images' / 'function-displayer.svg')))
    app.setStyle('Fusion')
    if app.platformName() == 'offscreen' and sys.platform == 'win32':
        for face in ['msyh.ttc','msyhbd.ttc','cambria.ttc','cambriai.ttf','segoeui.ttf']:
            QFontDatabase.addApplicationFont('C:/Windows/Fonts/' + face)
    app.setStyleSheet(STYLE)
    return app
