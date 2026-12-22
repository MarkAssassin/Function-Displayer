"""A typeset view of a QLineEdit. Offsets always refer to the plain expression."""
import re

from PyQt5.QtCore import Qt, QPointF, QRectF, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QFontMetricsF, QIcon, QPainter, QPen, QColor, QPainterPath, QPixmap
from PyQt5.QtWidgets import QLineEdit

from .formula import NUMBER


def math_font(size, italic=False):
    f = QFont('Cambria')
    f.setPixelSize(round(size))
    f.setItalic(italic)
    return f


class Box:
    """All coordinates are relative to the horizontal math axis."""
    def __init__(self):
        self.width = self.up = self.down = 0
        self.parts = []
        self.carets = {}

    def add(self, box, x, y=0):
        self.width = max(self.width, x + box.width)
        self.up = max(self.up, box.up - y)
        self.down = max(self.down, box.down + y)
        self.parts.extend((a+x, b+y, *args) for a, b, *args in box.parts)
        self.carets.update({i: (a+x, b+y, s) for i, (a, b, s) in box.carets.items()})

    def glyph(self, i, ch, size):
        italic = ch in 'xyπ'
        font = math_font(size, italic)
        symbol = {'*': '·', '-': '−'}.get(ch, ch)
        metrics = QFontMetricsF(font)
        pad = size * (.12 if ch in '+-=*×' else .035 if italic else 0)
        self.carets[i] = (self.width, 0, size)
        advance = metrics.horizontalAdvance(symbol) + 2 * pad
        self.parts.append((self.width + pad, 0, 'text', i, size, (font, symbol, advance)))
        self.width += advance
        self.up = max(self.up, size * .55)
        self.down = max(self.down, size * .52)
        self.carets[i+1] = (self.width, 0, size)


def typeset(text, size=23):
    pairs, commas, stack = {}, {}, []
    for i, c in enumerate(text):
        if c == '(':
            stack.append(i)
        elif stack and c == ')':
            pairs[stack.pop()] = i
        elif stack and c == ',':
            commas[stack[-1]] = i

    def row(start, stop, s, depth=0):
        b = Box()
        i = start
        if i == stop:
            b.width, b.up, b.down = .64*s, s*.5, s*.5
            b.parts.append((0, 0, 'slot', i, s, None))
            b.carets[i] = (.32*s, 0, s)
        while i < stop:
            if depth < 10 and text[i:i+3].lower() == 'log':
                base = i + 3
                legacy = base in commas and base in pairs
                if legacy:
                    start_base, end_base = base+1, commas[base]
                    after = end_base+1
                elif text.startswith('_(', base) and base+1 in pairs:
                    start_base, end_base = base+2, pairs[base+1]
                    after = end_base+1
                else:
                    start_base = base + int(text.startswith('_', base))
                    number = NUMBER.match(text, start_base, stop)
                    if number:
                        end_base = number.end()
                    elif start_base > base and text.startswith('pi', start_base):
                        end_base = start_base+2
                    else:
                        end_base = start_base + int(start_base > base and text[start_base:start_base+1].isalpha())
                    after = end_base
                if start_base < after <= stop:
                    for j in range(i, base):
                        b.glyph(j, text[j], s)
                    sub = row(start_base, end_base, max(12, .7*s), depth+1)
                    b.add(sub, b.width+1, .36*s)
                    b.width += 2
                    if legacy:
                        # Map the old comma to a visible opening parenthesis
                        # without losing the caret at the end of the base.
                        caret = b.carets[end_base]
                        b.glyph(end_base, '(', s)
                        b.carets[end_base] = caret
                        if after == pairs[base]:
                            b.add(row(after, after, s), b.width)
                    i = after
                    b.carets.setdefault(i, (b.width, 0, s))
                    continue
            match = re.match(r'(frac|sqrt|abs|\^)\(', text[i:stop]) if depth < 10 else None
            if match and match[1] == 'frac' and i+4 not in commas:
                match = None
            if match and (end := pairs.get(i + len(match[1]), stop)) < stop:
                name = match[1]
                arg = i + len(name) + 1
                x = b.width
                b.carets[i] = (x, 0, s)
                if name == 'frac':
                    sep = commas[arg-1]
                    top = row(arg, sep, max(13, s*.84), depth+1)
                    bottom = row(sep+1, end, max(13, s*.84), depth+1)
                    w = max(top.width, bottom.width) + 10
                    b.parts.append((x+2, 0, 'line', i, s, (w-4, 0)))
                    b.add(top, x+(w-top.width)/2, -top.down-2)
                    b.add(bottom, x+(w-bottom.width)/2, bottom.up+2)
                    b.width = x+w
                elif name == '^':
                    power = row(arg, end, max(13, .72*s), depth+1)
                    b.add(power, x+1, -.47*s)
                    b.width += 2
                else:
                    inside = row(arg, end, s, depth+1)
                    if name == 'abs':
                        b.add(inside, x+6)
                        for pos in (x+2, b.width+4):
                            b.parts.append((pos, -inside.up, 'line', i, s, (0, inside.up+inside.down)))
                        b.width += 6
                    else:
                        b.add(inside, x+s*.69)
                        b.up = max(b.up, inside.up+3)
                        b.parts.append((x, 0, 'radical', i, s, (inside.up+2, inside.down, b.width-x+1)))
                        b.width += 4
                i = end+1
                b.carets[i] = (b.width, 0, s)
            elif depth < 10 and text[i] == '^' and (power := re.match(r'[+-]?(?:\d+(?:\.\d+)?|[xyπe])', text[i+1:stop])):
                end = i+1+len(power[0])
                b.carets[i] = (b.width, 0, s)
                b.add(row(i+1, end, max(13, s*.72), depth+1), b.width+1, -.47*s)
                i = end
            elif text.startswith('pi', i) and i+2 <= stop:
                b.glyph(i, 'π', s)
                i += 2
                b.carets[i] = b.carets.pop(i-1)
            else:
                slot = b.carets.get(i) if i > start and text[i-1:i+1] == '()' else None
                b.glyph(i, text[i], s)
                if slot:
                    b.carets[i] = slot
                if text[i:i+2] == '()' and i+1 < stop:
                    b.add(row(i+1, i+1, s), b.width)
                i += 1
        return b
    return row(0, len(text), size)


def draw_box(p, box, selected=()):
    for x, y, kind, index, size, data in box.parts:
        p.setPen(QPen(QColor('#1c2942'), 1.4))
        if kind == 'text':
            font, ch, w = data
            if index in selected:
                p.fillRect(QRectF(x, y-size*.52, w, size*1.04), QColor('#c9dfff'))
            p.setFont(font)
            p.drawText(QPointF(x, y+size*.26), ch)
        elif kind == 'line':
            p.drawLine(QPointF(x, y), QPointF(x+data[0], y+data[1]))
        elif kind == 'slot':
            p.setPen(QPen(QColor('#547ee5'), 1, Qt.DashLine))
            p.drawRoundedRect(QRectF(x+1, y-size*.4, size*.64-2, size*.8), 2, 2)
        elif kind == 'radical':
            up, down, w = data
            path = QPainterPath(QPointF(x, y))
            for a, b in ((.14*size, -.08*size), (.32*size, down-1), (.58*size, -up), (w, -up)):
                path.lineTo(x+a, y+b)
            p.drawPath(path)


def template_icon(expression):
    box = typeset(expression, 16 if expression.startswith('frac') else 18)
    pm = QPixmap(144, 96)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(3, 3)
    p.translate(24-box.width/2, 16+(box.up-box.down)/2)
    draw_box(p, box)
    p.end()
    return QIcon(pm)


class MathEdit(QLineEdit):
    activated = pyqtSignal()

    def __init__(self, text):
        super().__init__(text)
        self.setMaxLength(512)
        self.setMinimumWidth(40)
        self.setFixedHeight(64)
        self.setFont(math_font(20))
        self.setStyleSheet('QLineEdit {background: transparent; border: none; padding:0px;}')
        self.raw = False
        self.offset = 0
        self.anchor = 0
        self.blink = True
        self.timer = QTimer(self, interval=530)
        self.timer.timeout.connect(self.flash)
        self.textChanged.connect(self.rebuild)
        self.cursorPositionChanged.connect(self.cursor_moved)
        self.rebuild()

    def flash(self):
        self.blink = not self.blink
        self.update()

    def cursor_moved(self):
        self.blink = True
        self.update()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.timer.start()
        self.blink = True
        self.activated.emit()

    def focusOutEvent(self, event):
        self.timer.stop()
        super().focusOutEvent(event)
        self.update()

    def rebuild(self):
        self.box = typeset(self.text())
        self.scale = min(1., 58 / (self.box.up + self.box.down))
        self.axis = (self.height()/self.scale + self.box.up - self.box.down)/2
        self.update()

    def paintEvent(self, event):
        if self.raw:
            return super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self.scale, self.scale)
        carets = self.box.carets
        i = min(carets, key=lambda j: abs(j-self.cursorPosition()))
        x, y, size = carets[i]
        width = self.width()/self.scale-6
        self.offset = max(0, min(self.offset, x, self.box.width-width), x-width)
        p.translate(3-self.offset, self.axis)
        start = self.selectionStart()
        draw_box(p, self.box, range(start, start+len(self.selectedText())))
        if self.hasFocus() and self.blink and start < 0:
            p.setPen(QPen(QColor('#3167df'), 1.6))
            p.drawLine(QPointF(x, y-size*.5), QPointF(x, y+size*.5))

    def position_at(self, point):
        def distance(index):
            x, y, size = self.box.carets[index]
            return (x-point.x()/self.scale+3-self.offset)**2 + (y+self.axis-point.y()/self.scale)**2
        return min(self.box.carets, key=distance)

    def mousePressEvent(self, event):
        if self.raw or event.button() != Qt.LeftButton:
            return super().mousePressEvent(event)
        self.anchor = self.position_at(event.pos())
        self.setCursorPosition(self.anchor)

    def mouseMoveEvent(self, event):
        if self.raw:
            return super().mouseMoveEvent(event)
        if event.buttons() & Qt.LeftButton:
            self.setSelection(self.anchor, self.position_at(event.pos())-self.anchor)

    def mouseDoubleClickEvent(self, event):
        self.selectAll()

    def insert_template(self, pattern):
        self.setFocus()
        selection = self.selectedText()
        pos = self.selectionStart() if selection else self.cursorPosition()
        if pattern == 'log_(@)()':
            # A selected expression supplies the argument, leaving the base editable.
            self.insert('log_()(' + selection + ')')
            self.setCursorPosition(pos + 5)
            return
        if pattern.startswith('^'):
            if selection:
                pattern = '(' + selection + ')' + pattern
                selection = ''
            elif not pos or self.text()[pos-1] in '(,+-*/^':
                pattern = 'x' + pattern
        content = pattern.replace('@', selection, 1) if '@' in pattern else pattern
        self.insert(content)
        if '@' in pattern:
            self.setCursorPosition(pos + pattern.index('@') + len(selection))
            if selection:
                self.next_slot()

    def next_slot(self):
        text = self.text()
        cursor = self.cursorPosition()
        if text.startswith(')(', cursor):
            base = text.rfind('log_(', 0, cursor)
            if base >= 0 and text[base:cursor].count('(') == text[base:cursor].count(')') + 1:
                self.setCursorPosition(cursor+2)
                return
        for i in range(cursor+1, len(text)):
            if text[i-1] in '(,' and text[i] in ',)':
                self.setCursorPosition(i)
                return
        end = text.find(')', cursor)
        self.setCursorPosition(end+1 if end >= 0 else len(text))

    def event(self, event):
        if event.type() == event.KeyPress and event.key() == Qt.Key_Tab and not self.raw:
            if self.cursorPosition() < len(self.text()):
                self.next_slot()
                return True
        return super().event(event)

    def keyPressEvent(self, event):
        if not self.raw and not self.hasSelectedText():
            pos = self.cursorPosition()
            text = self.text()
            if (event.text() == ')' and text[pos:pos+1] == ')'
                    and text.count('(') <= text.count(')')):
                self.setCursorPosition(pos+1)
                return
            if event.key() in (Qt.Key_Left, Qt.Key_Right) and not event.modifiers():
                stops = sorted(self.box.carets)
                if event.key() == Qt.Key_Left:
                    self.setCursorPosition(max((i for i in stops if i < pos), default=0))
                else:
                    self.setCursorPosition(min((i for i in stops if i > pos), default=len(text)))
                return
            if event.key() == Qt.Key_Backspace:
                # Step back into a typeset structure instead of removing its
                # invisible closing parenthesis or fraction separator.
                if pos and text[pos-1] in '),':
                    depth = 0
                    for j in range(pos-2, -1, -1):
                        if text[j] == ')':
                            depth += 1
                        elif text[j] == '(':
                            if depth:
                                depth -= 1
                                continue
                            if re.search(r'(frac|sqrt|abs|log_|\^)$', text[:j]):
                                self.setCursorPosition(pos-1)
                                return
                            break
                if text[:pos].endswith('log_(') and text[pos:].startswith(')()'):
                    self.setSelection(pos-5, 8)
                    return super().keyPressEvent(event)
                prefix = re.search(r'(frac\(|sqrt\(|abs\(|\^\(|[a-z]+\()$', text[:pos])
                if prefix:
                    suffix = ',)' if prefix[0] == 'frac(' else ')'
                    if text[pos:].startswith(suffix):
                        self.setSelection(prefix.start(), len(prefix[0])+len(suffix))
        super().keyPressEvent(event)
