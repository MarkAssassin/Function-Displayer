"""用 PyInstaller 构建 Windows 单文件程序。"""
from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPainter
from PyQt5.QtSvg import QSvgRenderer

root = Path(SPECPATH).parent
logo = root / 'images' / 'function-displayer.svg'
renderer = QSvgRenderer(str(logo))
if not renderer.isValid():
    raise ValueError(f'Invalid icon: {logo}')

# Render the same vector artwork used by Qt. PyInstaller embeds multiple ICO sizes.
png = Path(workpath) / 'function-displayer.png'
image = QImage(512, 512, QImage.Format_ARGB32_Premultiplied)
image.fill(Qt.transparent)
painter = QPainter(image)
renderer.render(painter)
painter.end()
if not image.save(str(png)):
    raise OSError(f'Cannot create icon: {png}')

a = Analysis(
    [str(root / 'main.py')],
    datas=[(str(logo), 'images')],
    hiddenimports=['mpl_toolkits.mplot3d'],
    hooksconfig={'matplotlib': {'backends': ['QtAgg']}},
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name='Function Displayer',
    icon=str(png),
    console=False,
    upx=False,
)
