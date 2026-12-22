"""Value table for visible curves or a horizontal slice of a surface."""
import numpy as np
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QSizePolicy, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .plots import BLUE, fmt
from .style import button


class ValuePanel(QWidget):
    ROWS = 51
    OPEN_HEIGHT = 176
    expanded = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.curves = []
        self.surface = False
        self.manual = None
        self.setMinimumHeight(56)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.card = QFrame()
        self.card.setObjectName('card')
        outer.addWidget(self.card)
        column = QVBoxLayout(self.card)
        column.setContentsMargins(16, 11, 16, 12)
        column.setSpacing(9)
        heading = QHBoxLayout()
        title = QLabel('函数值表')
        title.setObjectName('heading')
        heading.addWidget(title)
        heading.addStretch()
        self.copy = button('复制数据', tip='复制全部 51 行，可粘贴到电子表格', kind='link', color=BLUE)
        self.copy.clicked.connect(self.copy_values)
        self.fold = button(kind='tab')
        self.fold.clicked.connect(self.toggle)
        heading.addWidget(self.copy)
        heading.addWidget(self.fold)
        column.addLayout(heading)
        self.body = QWidget()
        column.addWidget(self.body, 1)
        form = QVBoxLayout(self.body)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(9)
        inputs = QHBoxLayout()
        inputs.setSpacing(7)
        self.fields = []
        for name, value in [('x 起点', '0'), ('步长', '1'), ('固定 y', '0')]:
            label = QLabel(name)
            label.setObjectName('muted')
            inputs.addWidget(label)
            field = QLineEdit(value)
            field.setObjectName('bound')
            field.setAccessibleName(name)
            field.setMinimumWidth(42)
            field.setMaxLength(20)
            field.textChanged.connect(self.populate)
            self.fields.append(field)
            inputs.addWidget(field, 1)
        self.y_label = label
        form.addLayout(inputs)
        self.message = QLabel()
        self.message.setObjectName('muted')
        self.message.setAlignment(Qt.AlignCenter)
        form.addWidget(self.message, 1)
        self.table = table = QTableWidget(self.ROWS, 0)
        table.setAccessibleName('函数值表')
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.verticalHeader().hide()
        table.verticalHeader().setDefaultSectionSize(28)
        table.horizontalHeader().setMinimumSectionSize(78)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.horizontalHeader().setFixedHeight(28)
        table.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        form.addWidget(table, 1)
        self.set_open(False)

    def resizeEvent(self, event):
        if self.manual is None:
            self.set_open(self.height() >= self.OPEN_HEIGHT)

    def toggle(self):
        self.manual = self.body.isHidden()
        self.setMinimumHeight(244 if self.manual else 56)
        self.set_open(self.manual)
        if self.manual:
            QTimer.singleShot(0, self.expanded.emit)

    def set_open(self, opened):
        if opened == (not self.body.isHidden()) and self.fold.text():
            return
        self.body.setVisible(opened)
        self.copy.setVisible(opened)
        self.fold.setText('收起' if opened else '展开')
        self.card.setMaximumHeight(16777215 if opened else 56)
        self.layout().setAlignment(self.card, Qt.Alignment() if opened else Qt.AlignTop)
        if opened:
            self.populate()

    def set_functions(self, curves, surface):
        self.curves = curves
        self.surface = surface
        self.y_label.setVisible(surface)
        self.fields[2].setVisible(surface)
        self.populate()

    def populate(self):
        if self.body.isHidden():
            return
        try:
            start, step, y = [float(field.text()) if self.surface or i < 2 else 0
                              for i, field in enumerate(self.fields)]
            if step == 0 or not all(abs(v) <= 1e10 for v in (start, step, y)):
                raise ValueError()
            error = '' if self.curves else '请先输入并显示有效函数'
        except ValueError:
            error = '请输入有效数值，步长不能为零'
        self.message.setText(error)
        self.message.setVisible(bool(error))
        self.table.setVisible(not error)
        self.copy.setEnabled(not error)
        if error:
            return
        x = start + np.arange(self.ROWS) * step
        columns = [('x', '#51627c', x)]
        for index, color, fn in self.curves:
            title = 'z' if self.surface else f'y{index}'
            columns.append((title, color, fn(x, y)))
        table = self.table
        table.setUpdatesEnabled(False)
        table.setColumnCount(len(columns))
        lines = []
        for col, (name, color, values) in enumerate(columns):
            header = QTableWidgetItem(name.translate(str.maketrans('123456', '₁₂₃₄₅₆')))
            header.setForeground(QColor(color))
            table.setHorizontalHeaderItem(col, header)
            lines.append([name])
            for row, v in enumerate(values):
                item = QTableWidgetItem(fmt(v) if np.isfinite(v) else '—')
                item.setTextAlignment(Qt.AlignCenter)
                item.setForeground(QColor(color))
                item.setToolTip(str(v) if np.isfinite(v) else '无有限实数值')
                table.setItem(row, col, item)
                lines[col].append(str(v) if np.isfinite(v) else '')
        table.setUpdatesEnabled(True)
        if self.surface:
            lines.insert(1, ['y'] + [str(y)]*self.ROWS)
        self.tsv = '\n'.join('\t'.join(row) for row in zip(*lines))

    def copy_values(self):
        QApplication.clipboard().setText(self.tsv)
        self.copy.setText('已复制')
        QTimer.singleShot(1200, lambda: self.copy.setText('复制数据'))
