"""启动函数显示器。"""
import sys

from function_displayer.app import Window, create_app


def self_test(app, window):
    """验证独立程序能加载图标并导出两种图像。"""
    from pathlib import Path
    from tempfile import TemporaryDirectory

    from PyQt5.QtGui import QImage

    if window.windowIcon().pixmap(32, 32).isNull():
        return 2
    with TemporaryDirectory() as folder:
        for mode in (0, 1):
            window.switch(mode)
            app.processEvents()
            canvas = window.canvas.currentWidget()
            path = str(Path(folder) / f'plot-{mode}.png')
            if window.warning.isVisible() or not canvas.export(path) or QImage(path).isNull():
                return 3 + mode
    return 0


if __name__ == '__main__':
    application = create_app()
    window = Window()
    window.show()
    if '--self-test' in sys.argv:
        sys.exit(self_test(application, window))
    sys.exit(application.exec_())
