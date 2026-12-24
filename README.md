# CATIA 7-View Renderer

把指定目录下的 `.CATProduct` / `.3DXML` 批量导入 CATIA V5，自动切到 CATIA 预置的
7 个视角，输出白底、正交视图的 PNG：左/右/前/后/上/下/轴（轴测/isometric），
并生成一张带标注的 7 视图联系单（contact sheet）、逐文件报告和总览报告。

CATIA 负责打开、解析装配/部件、显示可见性和渲染；这个工具只用 COM 驱动 CATIA，
再把 BMP 转成 PNG。Python 只做文件发现、UI 和图像拼接。

## 适用环境

- Windows 10/11 64 位。
- 已安装并授权的 CATIA V5（64 位），MCP/COM 要求 CATIA 与工具在同一 Windows
  主机。macOS/Linux 不能用这个 CATIA 驱动版打开 `.CATProduct`。
- 当前用户有交互式桌面会话（不是 Windows 服务/锁屏会话）；CATIA 需要可见窗口
  才能截图。
- CATIA V5 版本差异会影响摄像机/属性；工具优先使用摄像机名称，失败时回退到
  CATIA 文档固定的前 7 个摄像机：1 iso、2 front、3 back、4 left、5 right、
  6 top、7 bottom。
- `.CATProduct` 的外部零件/装配引用必须能解析；否则打开或显示会失败，工具会
  记录该文件错误并继续处理下一个。
- `.3DXML` 交给 CATIA 导入；CATIA 导入选项/模态对话框可能出现（见限制）。

## 输出

对于输入 `D:\CAD\assembly.CATProduct`，默认输出到：

```
D:\VIEWS\assembly\
  01_left.png
  02_right.png
  03_front.png
  04_back.png
  05_top.png
  06_bottom.png
  07_axis.png          # CATIA "* iso"，轴测/三维视图
  _contact_sheet.png   # 2 列 4 行，带视图名/文件名
  _report.json
```

批量总览：`D:\VIEWS\_summary.json`。递归模式会保留输入的相对子目录结构；
同名文件冲突时会自动加后缀。每个 `_report.json` 包含每个视图的摄像机名/索引、
图像尺寸/字节、内容非白区域、`show_all` 处理数、警告、耗时；总览包含成功/失败/
跳过统计。

自测试示例（合成图，不是真实 CAD）：[![7-view contact sheet](docs/sample-contact-sheet.png)](docs/sample-contact-sheet.png)

图片是 PNG 无损；白底由 CATIA 背景设为纯白，Alpha 如有会合成白。默认全屏捕获，
分辨率等于 CATIA 屏幕/窗口分辨率；**不会自动放大**。可用 `--width/--height`
指定 CATIA 窗口尺寸（需同时指定），或 `--no-fullscreen` 使用当前窗口大小。
“最高画质”等于 CATIA 实际捕获分辨率 + 无损 PNG + 阴影/边缘显示；不能突破屏幕/
窗口像素上限。

## 视图与显示

- 左/右/前/后/上/下：CATIA 预置摄像机（名称优先）。
- 轴（axis）：CATIA `"* iso"` 轴测视图，不是正交轴投影；如果你需要真正的
  沿轴正交视图，告诉我，我可以加“沿 X/Y/Z 轴”的 3D 视图。
- 每张图：清除选择 -> 摄像机 -> 平行投影（尽量） -> `Reframe` -> 刷新 -> 捕获。
  `Reframe` 适应模型；如果模型全隐藏/为空/出屏，检测到纯白图像会标记该文件
  错误，而不是输出一张空图。
- 默认尝试递归显示所有 Product 组件/Part  body（`VisProperties.SetShow(1)`）；
  这是 best-effort：如果 API 不暴露或没有可显示对象，报告警告，不失败。用
  `--keep-hidden` 保留原有可见性。
- 默认不保存源文件。CATIA 文档干净时会在处理后关闭（只丢内存里的相机/显示
  状态）；如果打开时文档已经是脏的，工具不会关闭它，避免丢弃你未保存的修改，
  并在报告中警告。

## 安装与使用

### 发布版（推荐）

从 GitHub Releases 下载 `Catia7Views-Setup-1.0.0-win64.exe`，双击安装（每用户、
无需管理员；安装到 `%LOCALAPPDATA%\Programs\CATIA 7-View Renderer`）。开始菜单
会有“CATIA 7-View Renderer”和“Command Line”。

GUI 里：

1. 选择输入目录（含 `.CATProduct`/`.3DXML` 的目录）。
2. 选择输出目录。
3. 选项：递归子目录、全屏捕获、显示所有组件/实体、联系单、覆盖已有输出、
   首个错误即停。
4. 点 Start；日志/进度在窗口底部。Stop 只在文件之间生效，不能中断一个已经
   进入 COM 调用的文件（CATIA 模态框问题见下）。

命令行（GUI 版也可直接双击；CLI 适合批量/脚本）：

```bat
Catia7ViewsCLI.exe "D:\CAD" "D:\VIEWS" -r
```

或源码运行：

```bat
python -m catia_7views "D:\CAD" "D:\VIEWS" -r --log-file D:\VIEWS\run.log
```

常用参数：

- `-r, --recursive`：递归子目录。
- `--no-fullscreen`：使用当前 CATIA 窗口大小（配合 `--width/--height`）。
- `--width 1920 --height 1080`：设置 CATIA 窗口尺寸（需成对）。
- `--keep-hidden`：不尝试显示所有组件/实体。
- `--no-contact-sheet`：不生成联系单。
- `--no-overwrite`：输出已完整存在则跳过。
- `--stop-on-error`：首个文件失败就停止（默认继续）。
- `--dry-run`：只列输入/输出，不启动 CATIA。
- `--selftest OUTPUT_DIR`：离线生成 7 张合成图 + 联系单，验证输出流程（不需
  CATIA，但不是真实 CAD 渲染）。
- `--log-file PATH`：日志同时写文件。

退出码：`0` 全部成功（或 dry-run）、`1` 部分失败/有错误、`2` 没有输入、
`3` 无法启动/附加 CATIA。

### 源码运行

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -q
python -m catia_7views "D:\CAD" "D:\VIEWS" -r
```

Linux/macOS 只能跑单元测试/自测试（`--selftest`）；真实 CATIA 模式需要 Windows。

## 限制与风险

- **CATIA 模态对话框会阻塞 COM 调用。** 如果导入选项、错误、许可、显示/文件
  对话框弹出，COM 调用可能永远不返回；本版本没有弹窗看门狗/超时取消。批量会
  在该文件卡住。手动关闭对话框后可继续；如果无法恢复，停止工具、处理 CATIA/
  对话框后重跑。无人值守场景建议先试一个文件/小目录，再扩大；后续可加看门狗
  与会话恢复（只关单 OK 信息框，不回答 Yes/No/许可）。
- CATIA 打开 3DXML 可能出现导入向导/选项；出现对话框会阻塞。先用一个 3DXML
  测试。
- CATIA 许可、外部引用、装配实例/复杂性、显示密度会影响成功与图像；工具不
  修改正实体/参数，不生成 B-rep 测量/干涉/CAM 数据。
- `show_all` 只是可见性 best-effort；某些 CATIA 版本/对象可能不暴露
  `VisProperties`，此时会警告并使用原可见性。
- 截图分辨率受屏幕/窗口限制；全屏可能包含多屏/任务栏的具体行为因 CATIA 版本
  而异。不要期望 4K 输出除非窗口/屏幕是 4K。
- 3DXML 可能是二进制 UVR/CGR；CATIA 能导入就走 CATIA，Python 端不解析 3DXML。
  如果 CATIA 只导入部分几何，图像会反映 CATIA 的可见/导入结果。
- 输入文件只读/受权限保护时打开或捕获可能失败；工具会记录错误，不会删除/
  修改源文件（干净文档关闭不保存）。
- 本工具不处理 `.CATPart`/`.CATDrawing`/`.STEP`/`.IGES`；如需扩展，告诉我。

## 许可

MIT：见 [LICENSE](LICENSE)。代码中的 CATIA COM 调用面向用户已安装/授权的
CATIA V5；不包含、不分发任何用户 CAD 数据。构建脚本使用 PyInstaller/Inno Setup；
CI 只构建，不运行 CATIA，真实 COM 行为请在 Windows 实测。
