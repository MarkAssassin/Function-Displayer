# Function Displayer（函数显示器）

用 Python、PyQt5、NumPy 和 Matplotlib 实现的离线桌面程序。支持二维实函数 `y = f(x)` 和三维实函数 `z = f(x,y)`。

## Windows 单文件版

**[下载 Windows x64 版（EXE）](https://github.com/MarkAssassin/Function-Displayer/releases/latest/download/Function-Displayer-Windows-x64.exe)** · [查看发布说明与校验值](https://github.com/MarkAssassin/Function-Displayer/releases/latest)

下载后双击 `Function-Displayer-Windows-x64.exe` 即可离线使用，无需安装 Python。复制到其他电脑时只需带上这一个文件。启动时程序会将内置运行库解压到系统临时目录，可能需要几秒钟。

## 从源码启动

安装依赖后，Windows 用户可双击 **启动函数显示器.bat**。也可以在项目目录运行 `python main.py`。

在新电脑上建议使用 Python 3.11。在项目目录打开 PowerShell，依次执行

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

启动脚本优先使用项目内的 `.venv`，否则使用系统路径中的 `python`。

## 输入公式

点击一个公式框，按 **Ctrl+A** 选中原式，直接输入新公式。编辑后自动绘制，回车可立即更新。等号左边可以省略。

试着用模板输入一个分式

1. 清空公式框，点击公式键盘的分式按钮。
2. 在分子输入 `sin(x)`，按 **Tab** 移到分母。
3. 点击根号按钮，在根号里输入 `1+x^2`。按回车绘图。
4. 按 **F2** 可查看或编辑纯文本 `frac(sin(x),sqrt(1+x^2))`，再按一次恢复数学排版。

也可以直接点击分子、分母和指数位置编辑。选中已有内容后点击根号、平方或函数键，可将所选内容套入模板。用 **Ctrl+Z** 撤销，**Ctrl+Y** 重做，**F1** 查看帮助。

| 类型 | 可直接输入的示例 |
| --- | --- |
| 四则运算、乘方与隐式乘法 | `2x^2-3x+1`、`(x+1)(x-2)`、`x**3` |
| 分式、根式与绝对值 | `1/x`、`frac(x,1+x^2)`、`sqrt(x)`、`root(3,x)`、`abs(x)` |
| 三角函数与反三角函数 | `sin(πx)`、`cos(x)`、`tan(x)`、`asin(x)`、`atan(x)` |
| 指数与对数 | `e^(-x^2)`、`exp(x)`、`ln(x)`、`lg(x)`、`log_2(x)` |
| 其他常用函数 | `sinh(x)`、`sinc(x)`、`floor(x)`、`min(x,1)`、`max(0,x)` |
| 三维曲面 | `sin(x)cos(y)`、`x^2-y^2`、`sqrt(9-x^2-y^2)` |

在 **公式键盘 → 函数** 中点击 **logₐ**，先在右下角输入底数，按 **Tab** 再输入真数。选中一段公式后点击此键，所选内容会作为真数保留。也可以输入 `log_2(x)`、`log_(1/2)(x)` 或粘贴 `log₂(x)`。底数必须为正且不等于 1，真数必须为正。可从 **载入示例 → 不同底数的对数** 查看对比。

三角函数使用弧度。`pi` 和 `π` 等价。`log(x)` 是自然对数，`lg(x)` 是常用对数。`sinc(x)` 表示 sin(x)/x 在零点延拓为 1。复杂分母和指数请加括号，例如 `1/(2x)`、`2^(x+1)`。

## 查看图像

- 二维模式可叠加六条曲线。点击彩色圆点切换可见性，拖动平移，滚轮缩放，鼠标移近曲线读取坐标。点击 **1:1** 让两轴当前单位长度相等，**适应曲线** 根据当前横轴范围估计合适的纵轴范围。
- 三维模式每次显示一个曲面。按住鼠标左键拖动旋转，滚轮缩放。操作期间使用较稀疏的网格预览，静止后自动恢复完整网格。导出始终使用完整网格。左下方的 x、y 范围决定采样区域，z 轴自动调整。
- 左栏的 **函数值表** 在高度足够时自动展开，也可手动展开或收起。设置 x 起点和非零步长，查看 51 组数值。二维列号和颜色对应上方的表达式，隐藏的曲线不参与计算。三维模式可固定 y 来查看 z 的变化。点击 **复制数据** 后可直接粘贴到电子表格。无有限实数值的格子显示为破折号，复制时留空。
- 切换模式会在当前会话中保留各自的公式和坐标范围。载入示例会替换当前模式中的公式。**Ctrl+0** 恢复当前示例的初始视图，**Ctrl+S** 导出绘图区为 PNG。

程序使用实数数值采样。间断点、极窄的定义域或高频振荡处可能出现缺口或失真，可缩小坐标范围检查。当前支持显式函数，不支持直接输入隐式方程、参数方程、完整 LaTeX 或 MathType 文件。

[二维界面预览](images/preview-2d.png) · [对数与函数值表](images/preview-log.png) · [三维界面预览](images/preview-3d.png)

## 项目结构

- [main.py](main.py) 是程序入口。
- [function_displayer/](function_displayer/) 包含主窗口、公式编辑与计算、绘图、曲面网格、样式和函数值表。
- [images/](images/) 存放应用图标、界面预览和绘图检查截图。
- [tests/](tests/) 存放自动化测试。
- [tools/windows.spec](tools/windows.spec) 配置 Windows 单文件打包。

## 构建 Windows 单文件版

在 64 位 Windows 上按上文创建虚拟环境并安装依赖，然后在项目根目录执行

```powershell
.\.venv\Scripts\python.exe -m pip install "pyinstaller>=6.12,<7"
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm tools\windows.spec
```

成品为 `dist\Function Displayer.exe`。程序窗口和 EXE 图标共用 [SVG 源文件](images/function-displayer.svg)。

## 验证

执行 `python -m unittest -v` 运行计算、数值采样和离屏界面测试。

可用 PowerShell 检查打包后的图标加载、二维和三维绘图及 PNG 导出。退出码为 0 表示通过。

```powershell
(Start-Process -FilePath '.\dist\Function Displayer.exe' -ArgumentList '--self-test' -WindowStyle Hidden -Wait -PassThru).ExitCode
```
