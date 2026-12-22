import math
import numpy as np

from PyQt5.QtCore import Qt, QPointF, QRectF, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QPen, QFont, QPixmap
from PyQt5.QtWidgets import QWidget
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from .mesh import SurfaceMesh, sample_surface


BLUE = '#3468e9'
COLORS = [BLUE, '#ec684b', '#0aa483', '#9755d4', '#dc9a17', '#ce4786']


def fmt(x):
    return '0' if x == 0 else f'{x:.7g}'


def valid(bounds):
    return all(math.isfinite(v) and abs(v) <= 1e10 for v in bounds) and all(
        b-a >= max(1e-8, max(abs(a), abs(b))*1e-6) for a, b in (bounds[:2], bounds[2:]))


def ticks(lo, hi, pixels, target):
    raw = (hi-lo)*target/max(pixels, 1)
    magnitude = 10**math.floor(math.log10(raw))
    step = next(n*magnitude for n in (1, 2, 2.5, 5, 10) if n*magnitude >= raw)
    for i in range(math.ceil(lo/step*2), math.floor(hi/step*2)+1):
        yield i*step/2, i % 2 == 0


def curve_samples(formula, bounds, pixels):
    left, right, low, high = bounds
    x = np.linspace(left, right, max(801, 4*pixels+1))
    y = formula(x)
    # Approach domain endpoints from their defined side. Keep the NaN
    # sample itself so that disjoint intervals never get joined.
    finite = np.isfinite(y)
    edges = np.flatnonzero(finite[:-1] != finite[1:])
    if 0 < len(edges) <= 64:
        inside = np.where(finite[edges], edges, edges+1)
        outside = np.where(finite[edges], edges+1, edges)
        a, b = x[inside], x[outside]
        for _ in range(16):
            middle = (a+b)*.5
            ok = np.isfinite(formula(middle))
            a, b = np.where(ok, middle, a), np.where(ok, b, middle)
        x = np.insert(x, edges+1, a)
        y = np.insert(y, edges+1, formula(a))
    # Probe steep segments at the midpoint. A pole deviates from a straight
    # chord, whereas even a very steep linear function should stay connected.
    with np.errstate(all='ignore'):
        jumps = np.flatnonzero(np.abs(np.diff(y)) > (high-low)*.15)
        mid = formula((x[jumps] + x[jumps+1])*.5)
        deviation = np.abs(mid - .5*(y[jumps]+y[jumps+1]))
        broken = jumps[(~np.isfinite(mid)) | (deviation > (high-low)*.08)]
    return x, y, broken


class Plane(QWidget):
    boundsChanged = pyqtSignal(tuple)
    readout = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.bounds = (-7, 7, -2, 2)
        self.grid = True
        self.curves = []
        self.drag = self.pointer = None
        self.cache = None
        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor)

    def refresh(self):
        self.cache = None
        self.update()

    def resizeEvent(self, event):
        self.refresh()

    def transform(self):
        l, r, b, t = self.bounds
        return self.width()/(r-l), self.height()/(t-b), l, t

    def draw(self, p):
        w, h = self.width(), self.height()
        sx, sy, l, t = self.transform()
        x0, y0 = -l*sx, t*sy
        p.fillRect(self.rect(), Qt.white)
        font = QFont('Segoe UI')
        font.setPixelSize(12)
        p.setFont(font)
        labels = []
        for vertical, values in (
            (True, ticks(l, self.bounds[1], w, 54 if abs(l)<1000 else 88)),
            (False, ticks(self.bounds[2], t, h, 48))
        ):
            for v, major in values:
                pos = round((v-l)*sx if vertical else (t-v)*sy)
                if self.grid:
                    p.setPen(QColor('#e0e7f1' if major else '#f1f4f9'))
                    if vertical:
                        p.drawLine(pos, 0, pos, h)
                    else:
                        p.drawLine(0, pos, w, pos)
                if not major or v == 0:
                    continue
                label = fmt(v)
                size = p.fontMetrics().horizontalAdvance(label)
                if vertical and size/2+3 < pos < w-size/2-5 and abs(pos-x0)>17:
                    labels.append((pos-size/2, min(h-6, max(16, y0+18)), label))
                if not vertical and 18 < pos < h-10 and abs(pos-y0)>16:
                    labels.append((max(6, min(x0-size-9, w-size-6)), pos+4, label))
        p.setPen(QPen(QColor('#8493ab'), 1))
        if 0 <= x0 <= w:
            x = round(x0)
            p.drawLine(x, 0, x, h)
            p.drawLine(x, 1, x-4, 9)
            p.drawLine(x, 1, x+4, 9)
        if 0 <= y0 <= h:
            y = round(y0)
            p.drawLine(0, y, w, y)
            p.drawLine(w-1, y, w-9, y-4)
            p.drawLine(w-1, y, w-9, y+4)
        if 15 < x0 < w and 0 <= y0 < h-18:
            labels.append((x0-14, y0+17, '0'))
        p.setPen(QColor('#62708a'))
        for x, y, label in labels:
            p.drawText(QPointF(x, y), label)
        font = QFont('Cambria')
        font.setItalic(True)
        font.setPixelSize(18)
        p.setFont(font)
        if 0 <= x0 <= w:
            p.drawText(QPointF(min(x0+9, w-15), 18), 'y')
        if 0 <= y0 <= h:
            p.drawText(QPointF(w-17, max(14, y0-10)), 'x')

        p.setRenderHint(QPainter.Antialiasing)
        for color, fn in self.curves:
            x, y, broken = curve_samples(fn, self.bounds, w)
            with np.errstate(all='ignore'):
                px, py = (x-l)*sx, (t-y)*sy
            # Skip off-screen runs but retain one neighbor for clipping.
            visible = np.isfinite(py) & (py >= -h) & (py <= 2*h)
            visible[:-1] |= visible[1:].copy()
            visible[1:] |= visible[:-1].copy()
            visible |= np.r_[np.signbit(py[:-1]) != np.signbit(py[1:]), False]
            visible[1:] |= visible[:-1].copy()
            visible &= np.isfinite(py)
            py = np.clip(py, -1e6, 1e6)
            breaks = set(broken + 1)
            path = QPainterPath()
            prev = -2
            for i in np.flatnonzero(visible):
                if i != prev+1 or i in breaks:
                    path.moveTo(px[i], py[i])
                else:
                    path.lineTo(px[i], py[i])
                prev = i
            p.setPen(QPen(QColor(color), 2.65, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(path)

    def paintEvent(self, event):
        if self.cache is None:
            dpr = self.devicePixelRatioF()
            self.cache = QPixmap(self.size()*dpr)
            self.cache.setDevicePixelRatio(dpr)
            painter = QPainter(self.cache)
            self.draw(painter)
            painter.end()
        p = QPainter(self)
        p.drawPixmap(0, 0, self.cache)
        if self.pointer is not None and self.drag is None:
            self.trace(p)

    def trace(self, p):
        sx, sy, l, t = self.transform()
        a, b = self.pointer.x(), self.pointer.y()
        x = l+a/sx
        best = 45
        point = None
        for color, fn in self.curves:
            y = float(fn(x))
            pos = (t-y)*sy
            if 0 <= pos <= self.height() and abs(pos-b) < best:
                point, best = (color, y, pos), abs(pos-b)
        if point:
            color, y, pos = point
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(Qt.white, 2))
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(a, pos), 5.5, 5.5)
            label = f'({x:.5g}, {y:.5g})'
            w = p.fontMetrics().horizontalAdvance(label)+20
            rect = QRectF(min(a+10, self.width()-w-6), max(5, pos-40), w, 30)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor('#1d2b45'))
            p.drawRoundedRect(rect, 6, 6)
            p.setPen(Qt.white)
            p.drawText(rect, Qt.AlignCenter, label)

    def export(self, path):
        pic = QPixmap(self.size()*2)
        p = QPainter(pic)
        p.scale(2, 2)
        self.draw(p)
        p.end()
        return pic.save(path, 'PNG')

    def zoom(self, factor, center=None):
        sx, sy, l, t = self.transform()
        center = center if center is not None else self.rect().center()
        x, y = l+center.x()/sx, t-center.y()/sy
        self.set_bounds(tuple(c+(v-c)*factor for c, v in zip((x,x,y,y), self.bounds)))

    def set_bounds(self, bounds):
        if valid(bounds):
            self.bounds = bounds
            self.boundsChanged.emit(bounds)
            self.refresh()

    def wheelEvent(self, event):
        self.zoom(.8 if event.angleDelta().y() > 0 else 1.25, event.position())

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag = event.pos(), self.bounds
            self.setCursor(Qt.ClosedHandCursor)

    def mouseReleaseEvent(self, event):
        self.drag = None
        self.setCursor(Qt.CrossCursor)

    def mouseMoveEvent(self, event):
        self.pointer = event.pos()
        sx, sy, l, t = self.transform()
        if self.drag:
            origin, bounds = self.drag
            delta = event.pos()-origin
            dx, dy = -delta.x()/sx, delta.y()/sy
            self.set_bounds(tuple(v+d for v, d in zip(bounds, (dx,dx,dy,dy))))
        else:
            self.readout.emit(f'x  {l+event.x()/sx:.4g}     y  {t-event.y()/sy:.4g}')
            self.update()

    def leaveEvent(self, event):
        self.pointer = None
        self.readout.emit('')
        self.update()


class Surface(FigureCanvasQTAgg):
    def __init__(self):
        super().__init__(Figure(figsize=(6, 5), dpi=100))
        self.ax = self.figure.add_axes([.02, .08, .96, .9], projection='3d')
        self.grid = True
        self.scale = 1
        self.cmap = LinearSegmentedColormap.from_list('sea', [
            '#39318e', '#305ad2', '#248fdb', '#10bac6', '#54d8b2', '#f6e67f'])
        self.mesh = None
        self.aspect = (1, 1, .74)
        self.mpl_connect('scroll_event', lambda e: self.zoom(.88 if e.step>0 else 1.14))
        self.ax.view_init(32, -56)

    def zoom(self, factor):
        self.scale = min(1.65, max(.45, self.scale/factor))
        self.ax.set_box_aspect(self.aspect, zoom=self.scale)
        self.draw_idle()

    def reset(self):
        self.scale = 1
        self.ax.view_init(32, -56)
        self.zoom(1)

    def plot(self, fn, bounds):
        self.mesh = None
        self.aspect = (1, 1, .74)
        ax = self.ax
        elev, azim = ax.elev, ax.azim
        ax.clear()
        ax.view_init(elev, azim)
        l, r, b, t = bounds
        ax.set_xlim(l, r)
        ax.set_ylim(b, t)
        for axis, name in zip((ax.xaxis, ax.yaxis, ax.zaxis), 'xyz'):
            axis.set_pane_color((.97, .98, 1, 1))
            axis.line.set_color('#a1aec4')
            axis.set_label_text(name, color='#293c62', fontsize=13, fontstyle='italic')
        ax.tick_params(colors='#536684', labelsize=9, pad=1)
        ax.grid(self.grid)
        if fn is not None:
            points, faces = sample_surface(fn, bounds)
            if len(faces):
                self.mesh = SurfaceMesh(points, faces, self.cmap)
                ax.add_collection(self.mesh, autolim=False)
                z = self.mesh.vertices[:, 2]
                low, high = z.min(), z.max()
                if low == high:
                    pad = max(1, abs(low)*.05)
                    low, high = low-pad, high+pad
                elif 0 < low < high*1e-7:
                    low = 0
                elif 0 > high > low*1e-7:
                    high = 0
                ax.set_zlim(low, high)
                # Preserve equal units when all three ranges are comparable.
                spans = r-l, t-b, high-low
                if min(spans) >= .25*max(spans):
                    self.aspect = spans
        ax.set_box_aspect(self.aspect, zoom=self.scale)
        self.draw_idle()
        return self.mesh is not None

    def export(self, path):
        self.figure.savefig(path, dpi=200, format='png', bbox_inches='tight', pad_inches=.25)
        return True
