<p align="center">
  <img src="images/function-displayer.svg" width="96" height="96" alt="函数显示器图标">
</p>

<h1 align="center">Function Displayer · 函数显示器</h1>

<p align="center">输入公式，实时绘制二维曲线和三维曲面，查看函数值并导出图片。</p>

<p align="center">
  <a href="https://github.com/MarkAssassin/Function-Displayer/releases/latest/download/Function-Displayer-Windows-x64.exe"><img src="images/download-windows.svg" width="300" alt="直接下载 Windows x64 版 EXE"></a>
</p>

<p align="center">
  <strong>免安装 · 离线使用 · 无需 Python</strong><br>
  <a href="https://github.com/MarkAssassin/Function-Displayer/releases/latest">发布说明与 SHA-256 校验值</a> ·
  <a href="#二维曲线">二维曲线</a> · <a href="#三维曲面">三维曲面</a> ·
  <a href="#输入公式">输入公式</a> · <a href="#从源码启动">从源码启动</a>
</p>

双击 `Function-Displayer-Windows-x64.exe` 即可启动，可能需要几秒钟。换电脑时只需复制这个文件。

## 二维曲线

选择 **载入示例 → 正弦与余弦**，在同一张图上比较 `sin(x)` 和 `cos(x)`。将鼠标移到曲线附近即可读取坐标，点击公式旁的彩色圆点可以隐藏或显示对应曲线。

![二维函数界面，蓝色正弦曲线与橙色余弦曲线叠加显示，左侧列出对应的函数值](images/preview-2d.png)

## 三维曲面

切换到 **三维曲面**，选择 **载入示例 → 径向波纹**，查看 `z = sinc(sqrt(x^2+y^2))`。按住鼠标左键拖动旋转曲面，滚动滚轮缩放，按 **Ctrl+S** 保存当前视角的 PNG 图片。

![三维函数界面，径向波纹曲面从黄色中心峰顶向外逐渐过渡到蓝色波谷](images/preview-3d.png)

## 函数值表

在左栏设置 x 起点和非零步长，即可查看 51 组数值。二维模式下，表头颜色与公式对应，隐藏的曲线不参与计算。三维模式下，可以固定 y，观察 z 随 x 的变化。

点击 **复制数据** 后，可将整张表粘贴到电子表格。没有有限实数值的单元格显示为破折号，复制时留空。窗口高度不足时，点击 **展开** 即可查看表格。

<details>
<summary>查看示例 · 比较底数为 2、3 和 1/2 的对数函数</summary>

在 **二维曲线 → 载入示例 → 不同底数的对数** 中，设置 x 起点为 1、步长为 1。观察表格第一行，三条曲线都经过 `(1, 0)`。

![三条对数曲线在横坐标为 1 的位置相交，左侧函数值表并列显示各列数值](images/preview-log.png)

</details>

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

## 调整视图与导出

| 操作 | 二维曲线 | 三维曲面 |
| --- | --- | --- |
| 绘图 | 最多叠加 6 条曲线 | 每次显示 1 个曲面 |
| 拖动 / 滚轮 | 平移 / 缩放 | 旋转 / 缩放 |
| 调整坐标 | **1:1** 让两轴单位长度相等，**适应曲线** 自动估计纵轴范围 | 设置 x、y 的采样范围，z 轴自动调整 |
| **Ctrl+S** | 导出绘图区为 PNG | 使用完整网格导出 PNG |

切换模式时，程序会在当前会话中保留各自的公式和坐标范围。载入示例会替换当前模式中的公式。按 **Ctrl+0** 可恢复当前示例的初始视图。

旋转或缩放曲面时，程序使用较稀疏的网格预览，停止操作后恢复完整网格。

程序使用实数数值采样。间断点、极窄的定义域或高频振荡处可能出现缺口或失真，可缩小坐标范围检查。当前支持显式函数，不支持直接输入隐式方程、参数方程、完整 LaTeX 或 MathType 文件。

## 从源码启动

只想使用软件？[直接下载 Windows x64 免安装版](https://github.com/MarkAssassin/Function-Displayer/releases/latest/download/Function-Displayer-Windows-x64.exe)。

项目使用 Python、PyQt5、NumPy 和 Matplotlib。建议使用 Python 3.11。在项目根目录打开 PowerShell，依次执行

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

安装依赖后，也可以双击 **启动函数显示器.bat**。脚本优先使用项目内的 `.venv`，否则使用系统路径中的 `python`。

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
