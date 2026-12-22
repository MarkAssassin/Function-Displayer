"""Run with python -m unittest -v."""
import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import numpy as np
from PyQt5.QtCore import Qt, QPoint, QEvent, QPointF
from PyQt5.QtGui import QImage, QMouseEvent
from PyQt5.QtTest import QTest

from function_displayer.app import create_app, Window, EXAMPLES
from function_displayer.editor import typeset
from function_displayer.formula import Formula, FormulaError
from function_displayer.mesh import sample_surface
from function_displayer.plots import curve_samples


class Evaluation(unittest.TestCase):
    def test_hemisphere_geometry(self):
        fn = Formula('sqrt(9-x^2-y^2)', True)
        for bounds in [(-3, 3, -3, 3), (-4, 5, -5, 4)]:
            points, faces = sample_surface(fn, bounds)
            used = points[np.unique(faces)]
            self.assertTrue(np.isfinite(used).all())
            self.assertGreaterEqual(used[:, 2].min(), 0)
            np.testing.assert_allclose(np.sum(used*used, axis=1), 9, rtol=1e-13)
            # Every non-degenerate edge must be shared by two faces, except
            # for a single circular boundary on the equatorial plane.
            edges = np.stack((faces, np.roll(faces, -1, axis=1)), axis=-1).reshape(-1, 2)
            edges = edges[edges[:, 0] != edges[:, 1]]
            pairs, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
            self.assertLessEqual(counts.max(), 2)
            boundary = pairs[counts == 1]
            ids, degrees = np.unique(boundary, return_counts=True)
            self.assertGreater(len(ids), 80)
            np.testing.assert_array_equal(degrees, 2)
            rim = points[ids]
            np.testing.assert_allclose(rim[:, 2], 0, atol=1e-6)
            np.testing.assert_allclose(np.hypot(*rim[:, :2].T), 3, atol=1e-12)

    def test_logarithms(self):
        for source, expected in [('log_2(8)', 3), ('log_(1/2)(8)', -3),
                                 ('log_(x+1)(9)', 2), ('log_2(log_3(81))', 2),
                                 ('log(2,8)', 3), ('log10(1000)', 3),
                                 ('log3(27)', 3), ('log₂(8)', 3)]:
            self.assertAlmostEqual(float(Formula(source)(2)), expected)
        for base in ('0', '1', '-2'):
            self.assertTrue(np.isnan(Formula(f'log_({base})(8)')(1)))
        for invalid in ('log_2', 'log_()(8)', 'log_(2)()', 'log_2x', 'log_2(3,4)'):
            with self.assertRaises(FormulaError):
                Formula(invalid)

    def test_operators(self):
        cases = {
            'y = -x^2': -4, '2^-x': .25, '2^3^2': 512,
            'f(x)=(x+1)(x-1)': 3, '2πx': 4*np.pi,
            'x² + x³': 12, '2sin(π/2)+cos(0)': 3, '|x-4|': 2,
            'sqrt(4)+frac(3,2)': 3.5, 'ln(e)+log(2,8)': 4,
            'max(1, min(10,x))': 2, 'root(3,-8)': -2, 'sinc(0)': 1,
            '1.5e-2*x': .03, '√（x×x）': 2,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertAlmostEqual(float(Formula(text)(2)), expected)

    def test_invalid(self):
        for text in ('','x++','sin()', 'sqrt(-)', 'log(2,)', 'root(x)',
                     'foo(x)', 'y+1', 'x=1', 'x;print(1)', '__import__("os")',
                     'x.__class__', '2.3.4', '1e999', '(' * 200, 'sin(1,2)', '|x'):
            with self.subTest(text=text), self.assertRaises(FormulaError):
                Formula(text)

    def test_surface_and_broadcast(self):
        x = np.arange(4)[:, None]
        y = np.arange(3)[None, :]
        np.testing.assert_allclose(Formula('z=x^2-2xy+y^2', True)(x,y), (x-y)**2)
        np.testing.assert_allclose(Formula('7', True)(x,y), np.full((4,3), 7))
        self.assertTrue(np.isnan(Formula('1/x')(0)))
        self.assertTrue(np.isnan(Formula('sqrt(x)')(-1)))
        self.assertTrue(np.isnan(Formula('root(0,x)')(2)))

    def test_sampling(self):
        for expr in ('1/(x-0.123)', 'tan(x)'):
            _, _, cuts = curve_samples(Formula(expr), (-3, 3, -2, 2), 412)
            self.assertGreater(len(cuts), 0)
        _, _, cuts = curve_samples(Formula('10000x'), (-3, 3, -2, 2), 412)
        self.assertEqual(len(cuts), 0)
        _, y, _ = curve_samples(Formula('sqrt(9-x^2)'), (-5, 5, -4, 4), 453)
        self.assertLess(np.nanmin(y), .002)


class Interface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()

    def setUp(self):
        self.w = Window()
        self.w.resize(1100,740)
        self.w.show()
        self.app.processEvents()

    def tearDown(self):
        self.w.close()
        self.w.deleteLater()
        self.app.processEvents()

    def test_subscript_input(self):
        w = self.w
        e = w.active.edit
        e.clear()
        w.tab_group.buttons()[1].click()
        key = w.keyboards.currentWidget().layout().itemAt(12).widget()
        key.click()
        self.assertGreater(e.box.carets[e.cursorPosition()][1], 0)
        QTest.keyClicks(e, '2')
        QTest.keyClick(e, Qt.Key_Tab)
        QTest.keyClicks(e, 'x')
        QTest.keyClick(e, Qt.Key_Return)
        self.assertEqual(e.text(), 'log_(2)(x)')
        self.assertAlmostEqual(float(w.plane.curves[0][1](8)), 3)
        for text in (e.text(), 'log_2(x)', 'log2(x)', 'log(2,x)'):
            glyphs = [(y, data[1]) for x,y,k,i,s,data in typeset(text).parts if k == 'text']
            self.assertEqual(''.join(ch for _,ch in glyphs), 'log2(x)')
            self.assertGreater(glyphs[3][0], glyphs[2][0])
        e.setText('x+1')
        e.selectAll()
        key.click()
        QTest.keyClicks(e, '10')
        self.assertEqual(e.text(), 'log_(10)(x+1)')

    def test_same_mesh_during_drag_zoom_and_export(self):
        w = self.w
        w.switch(1)
        w.example_at(4)
        self.app.processEvents()
        s = w.surface
        mesh = s.mesh
        faces = mesh.faces.copy()
        before = mesh.xy.copy()
        np.testing.assert_allclose(s.ax.get_box_aspect()/s.ax.get_box_aspect()[0], [1, 1, .5])
        self.assertEqual(s.ax.get_zlim(), (0, 3))
        center = s.rect().center()
        angle = s.ax.azim
        QTest.mousePress(s, Qt.LeftButton, pos=center)
        to = center + QPoint(32, 14)
        self.app.sendEvent(s, QMouseEvent(QEvent.MouseMove, QPointF(to),
                                         Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
        self.app.processEvents()
        self.assertIs(mesh, s.mesh)
        np.testing.assert_array_equal(mesh.faces, faces)
        self.assertFalse(np.allclose(before, mesh.xy))
        self.assertNotEqual(s.ax.azim, angle)
        rotated = s.ax.azim
        QTest.mouseRelease(s, Qt.LeftButton, pos=to)
        QTest.qWait(160)
        self.assertIs(mesh, s.mesh)
        np.testing.assert_array_equal(mesh.faces, faces)
        self.assertEqual(s.ax.azim, rotated)
        s.zoom(.9)
        self.app.processEvents()
        self.assertIs(mesh, s.mesh)
        self.assertEqual(len(s.ax.collections), 1)
        with tempfile.TemporaryDirectory() as tmp:
            s.export(str(Path(tmp) / 'full.png'))
            self.assertIs(mesh, s.mesh)
            np.testing.assert_array_equal(mesh.faces, faces)

    def test_value_panel(self):
        w = self.w
        panel = w.values
        self.assertTrue(panel.body.isHidden())
        w.resize(1500, 1010)
        self.app.processEvents()
        self.assertTrue(panel.table.isVisible())
        self.assertEqual(w.scroll.verticalScrollBar().maximum(), 0)
        self.assertEqual(panel.table.item(0, 2).text(), '1')
        w.entries[0].dot.click()
        self.assertEqual(panel.table.columnCount(), 2)
        w.switch(1)
        w.active.edit.setText('x^2+y')
        w.redraw()
        for field, value in zip(panel.fields, ('2', '.5', '3')):
            field.setText(value)
        self.assertEqual(panel.table.item(1,1).text(), '9.25')
        self.assertEqual(panel.tsv.splitlines()[2], '2.5\t3.0\t9.25')
        panel.fields[1].setText('0')
        self.assertFalse(panel.copy.isEnabled())
        panel.fields[1].setText('1')
        w.resize(1100, 740)
        self.app.processEvents()
        self.assertTrue(panel.body.isHidden())
        panel.fold.click()
        for _ in range(3):
            self.app.processEvents()
        self.assertTrue(panel.table.isVisible())
        self.assertGreater(w.scroll.verticalScrollBar().value(), 0)

    def test_templates(self):
        w = self.w
        e = w.active.edit
        e.clear()
        keys = w.keyboards.currentWidget().layout()
        keys.itemAt(5).widget().click()
        QTest.keyClicks(e, '1')
        QTest.keyClick(e, Qt.Key_Tab)
        keys.itemAt(8).widget().click()
        QTest.keyClicks(e, '1+x^2')
        QTest.keyClick(e, Qt.Key_Tab)
        QTest.keyClick(e, Qt.Key_Tab)
        self.assertEqual(e.text(), 'frac(1,sqrt(1+x^2))')
        self.assertEqual(e.cursorPosition(), len(e.text()))
        QTest.keyClick(e, Qt.Key_Return)
        self.assertFalse(w.warning.isVisible())
        self.assertAlmostEqual(float(w.plane.curves[0][1](0)), 1)
        e.selectAll()
        keys.itemAt(6).widget().click()
        self.assertEqual(e.text(), '(frac(1,sqrt(1+x^2)))^2')
        e.clear()
        keys.itemAt(8).widget().click()
        QTest.keyClicks(e, 'sin(x)')
        self.assertEqual(e.text(), 'sqrt(sin(x))')
        QTest.keyClick(e, Qt.Key_End)
        QTest.keyClick(e, Qt.Key_Backspace)
        self.assertEqual(e.cursorPosition(), len(e.text())-1)
        w.source.click()
        self.assertTrue(e.raw)
        e.setText('sin(')
        QTest.keyClick(e, Qt.Key_Return)
        self.assertTrue(w.warning.isVisible())
        self.assertEqual(len(w.plane.curves), 1)

    def test_modes_and_rows(self):
        w = self.w
        w.entries[0].dot.click()
        self.assertEqual(len(w.plane.curves), 1)
        w.add.click()
        w.active.edit.setText('3x')
        w.redraw()
        self.assertEqual(len(w.plane.curves), 2)
        w.plane.zoom(.8, QPoint(30, 70))
        bounds = w.bounds
        w.modes.button(1).click()
        self.assertEqual(len(w.entries), 1)
        w.active.edit.setText('x*y')
        w.modes.button(0).click()
        self.assertEqual(w.bounds, bounds)
        self.assertFalse(w.entries[0].dot.isChecked())
        self.assertEqual(w.entries[2].edit.text(), '3x')
        w.remove_entry(w.entries[0])
        self.assertEqual(len(w.entries), 2)
        w.equal.click()
        self.assertAlmostEqual(*w.plane.transform()[:2])
        w.fields[0].setText('invalid')
        w.apply_bounds()
        self.assertTrue(w.range_warning.isVisible())
        w.reset()
        self.assertFalse(w.range_warning.isVisible())
        w.modes.button(1).click()
        self.assertEqual(w.active.edit.text(), 'x*y')

    def test_examples_and_exports(self):
        w = self.w
        with tempfile.TemporaryDirectory() as tmp:
            for mode, examples in enumerate(EXAMPLES):
                w.switch(mode)
                for i in range(len(examples)):
                    w.example_at(i)
                    self.app.processEvents()
                    self.assertFalse(w.warning.isVisible())
                w.grid.click()
                canvas = w.canvas.currentWidget()
                canvas.zoom(.9)
                filename = str(Path(tmp) / f'plot{mode}.png')
                self.assertTrue(canvas.export(filename))
                img = QImage(filename)
                self.assertGreater(img.width(), 500)
                self.assertGreater(img.height(), 500)


if __name__ == '__main__':
    unittest.main()
