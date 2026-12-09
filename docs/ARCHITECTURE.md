**中文** | [English](ARCHITECTURE_EN.md) · [← 返回首页 README](README.md)

# TopStar1 Studio 技术架构与实现说明

本文面向开发者与维护者，梳理 **TopStar1 Studio** 的启动链路、1代曲包解包算法、2代曲包母版重组管线、4× 超采样高清封面引擎、自定义列排序与未转换封面预设机制，以及专为 Windows 10 高刷/高回报率环境设计的零延迟应用内目录选择器。

---

## 1. 系统整体架构

```mermaid
flowchart TD
    BAT["TopStar1 Studio.bat (环境自检 / 离线轮子 / pythonw 静默启动)"] --> ENTRY["脚本/topstar_tool.py (双模式调度入口)"]

    ENTRY -->|"无参数 (双击)"| APPUI["脚本/app_ui.py (GUI 引导层)"]
    ENTRY -->|"拖放 1代 pak/目录"| EXTRACT["脚本/extract_topstar1_pak.py + _reverse/lzo.py"]
    ENTRY -->|"拖放 2代 Music/单曲"| WEBUI["脚本/webui_app.py (PyWebView 桌面端)"]

    APPUI -->|"优先 (Edge WebView2)"| WEBUI
    APPUI -.->|"缺少 pywebview 时回退"| TK["Tkinter 回退界面 (app_ui.py / cover_editor.py)"]

    WEBUI <-->|"JS-Python Bridge"| FRONT["脚本/webui/ (index.html / styles.css / app.js)"]
    FRONT -->|"选择目录 (默认无延迟)"| DIRPICK["应用内 Style C 目录选择弹窗 (browse_directory / inspect_directory)"]
    DIRPICK -.->|"可选回退: 系统弹窗..."| WINCOM["脚本/win_dialog.py (独立进程 Win32 COM IFileOpenDialog)"]

    WEBUI -->|"批量转换 / 导出"| EXTRACT
    EXTRACT --> PACK["脚本/topstar1_to_topstar2.py"]
    PACK -->|"读取母版"| DONOR["donor/ (1234.pak / preview_1234.pak / cover_template.png)"]
    PACK -->|"封装 2代 AssetBundle"| CHART["脚本/chart_tool.py + unpack_pak.py + extract_bundle.py + 程序/lzma.exe"]

    WEBUI <-->|"封面微调 / 搜图 / 预设"| COVERHD["脚本/cover_hd.py (15 平台搜图 / 去重 / 4x 超分 / studio_presets)"]
    COVERHD --> COMPOSITE["脚本/make_topstar2_cover.py (2160x464 4x 超采样合成 540x116)"]
    PACK -->|"自动套用封面预设或联网拉图"| COVERHD
    COMPOSITE -->|"写入 preview_*.pak"| CHART
```

---

## 2. 启动与依赖自愈链路

1. **`TopStar1 Studio.bat`（GBK + CRLF）**：
   - 检查本机 Python（优先 `py -3`，并探测常见安装路径）；未安装时自动静默调用 `程序/python-3.15.2-amd64.exe`（或 `3.14.10`）。
   - 使用 `%LOCALAPPDATA%\TopStar1Studio\deps_ok.txt` 记录依赖就绪标记：
     - 首次或标记失效时，离线安装 `程序/pycryptodome-*.whl`，再检查并联网安装 `pillow`、`numpy`、`pywebview`。
     - 标记有效时直接跳过 `pip` 检查，双击场景通过 `start "" pythonw.exe 脚本/topstar_tool.py` 静默启动，不残留 `cmd.exe` 黑窗口。
2. **依赖异常自愈（`脚本/topstar_tool.py`）**：
   - 启动阶段捕获 `ImportError` 时会自动删除 `deps_ok.txt` 并弹出原生提示框，下次双击 `.bat` 自动触发补装；其他未捕获异常写入 `脚本/last_error.log`。

---

## 3. 核心业务管线

### 3.1 TopStar1 v2 `.pak` 解包引擎（`extract_topstar1_pak.py` + `_reverse/lzo.py`）
- **文件头与密钥流**：读取偏移 `0x20` 处的 `seed`，按奇偶分别基于 `cos` / `sin` 生成浮点比特位密钥流，对文件头 52 字节及数据段执行 32 位减法逆变换（检测到 `numpy` 时自动切换向量化实现，显著提速）。
- **目录项解析与解密**：每个目录项固定 `0x98` 字节，解出相对路径、压缩标记、原始长度与偏移量；压缩条目交由纯 Python `_reverse/lzo.py` 执行 LZO 解压，`.txt/.ini/.crc/.csv/.xml` 文本条目额外应用 256 字节 `XOR_TABLE` 还原。
- **元数据多编码兼容**：按 `UTF-16 → UTF-8-SIG → UTF-8 → MBCS/GBK → CP949 → GB18030` 顺序解码 `info.csv` 及官方脚本元数据，兼容中韩双语歌名与歌手字段。

### 3.2 TopStar1 → TopStar2 封装管线（`topstar1_to_topstar2.py` + `chart_tool.py`）
- **母版注入机制**：不从零构造 Unity 4.6 序列化结构，而是加载 `donor/1234.pak` 与 `donor/preview_1234.pak` 模板，通过 `unpack_pak.py`（AES-256-ECB + 425 字节固定密钥 ZipCrypto）与 `extract_bundle.py`（UnityWeb LZMA 解压 + Serialized Version 9 解析）替换曲目 ID、歌名、歌手、难度谱面、正式/预览音频与封面贴图。
- **重打包压缩**：修改后的 AssetBundle 调用 `程序/lzma.exe` 重新压缩为 UnityWeb 流，再封装为标准 ZipCrypto ZIP 并执行 AES-256-ECB PKCS7 加密输出 `<SongId>.pak` 与 `preview_<SongId>.pak`，同步复制/重命名 `<SongId>.avi` 与 `preview_<SongId>.avi`。
- **双源扫描合并**：主界面 `scan_songs()` 同时扫描 `TopStar1\Pack`（官方曲包）与 `TopStar1\Addsong`（自制曲包，含本地元数据缓存 `addsong_meta_cache.json`），并与 `TopStar2\Music` 比对标注 `未转换` / `2代已存在`。

### 3.3 4× 超采样高清封面引擎与预设持久化（`make_topstar2_cover.py` + `cover_hd.py`）
- **4× 超采样合成管线**：
  - 内部在 `2160×464`（目标 `540×116` 的 4 倍）画布上绘制，最后用 Lanczos 下采样输出。
  - 精确还原 TopStar2 原生半透明暗色玻璃底板（`RGBA [0, 0, 0, 191]`）、金属双线外框与右侧对称六边形人像视口（`y ∈ [10, 105]`，`x ∈ [329 + |y - 57.5|, 526 - |y - 57.5|]`），支持边缘模糊填充（缩小底图展示多人团体时无黑边）与洋红霓虹描边文字。
- **15 平台并发搜图与视觉去重**：
  - 并发请求 13 个权威音乐平台与 2 个搜索引擎，按「单曲/MV > 所属专辑 > 歌手其他专辑 > 网页搜图」分层排序；计算缩略图感知指纹进行视觉去重，相同画面自动保留分辨率最高的版本。
  - 无高清图且原底图分辨率偏低时支持 4× 超清兜底（优先检测 `realesrgan-ncnn-vulkan.exe`，否则使用内置渐进 4× 超分）。
- **未转换曲目封面预设（`studio_presets`）**：
  - `cover_hd.py` 将未转换曲目的已合成封面 PNG 及构图参数（缩放、偏移、边缘模糊、歌名/歌手、来源标签）持久化到 `cover_hd_cache/studio_presets/`。
  - 当用户在封面工作台为未转换曲目点击「保存封面预设」后，后续在主界面执行转换时，`_launch_convert_thread()` 会通过 `load_cover_preset()` 自动检测预设并将 `cover_png` 直接传入转换管线，跳过重复搜图与重排构图。

---

## 4. 桌面端架构与关键平台防呆

### 4.1 列表自定义排序与封面工作台 1:1 联动
- **主列表排序**：后端 `scan_songs()` 默认按歌曲 ID 升序返回；前端支持点击 5 列（`sid` / `title` / `singer` / `source` / `status`）表头切换升序/降序，使用 `Intl.Collator(..., { numeric: true, sensitivity: 'base' })` 执行自然排序，且空值始终沉底。排序状态持久化到 `脚本/ui_config.json`（`sort_key`、`sort_dir`）。
- **工作台顺序同步**：点击「封面微调预览...」或双击曲目行时，前端将当前已排序的 `ordered_sids` 传给后端 `studio_open()`；后端严格按该顺序组织 1代曲目（含未转换项），并将仅存在于 2代曲库的额外歌曲追加至末尾，保证暗房工作台的上一首/下一首、下拉列表与主列表顺序完全一致。

### 4.2 Windows 10 240Hz/1000Hz 原生弹窗拖窗卡顿根因与架构解法
- **现象与排查结论**：在 Windows 10 22H2 + 240Hz 高刷新率显示器 + 1000Hz 高回报率鼠标环境下，系统原生 `IFileOpenDialog`（`explorerframe.dll`）即便从 PyWebView 的 Python MTA 线程切回 WinForms STA UI 线程（`native.BeginInvoke`），甚至隔离到独立纯 Win32 COM 进程（`脚本/win_dialog.py`）中执行，拖动弹窗仍会出现明显的系统级滞后卡顿。
- **最终解法**：
  - 主路径改为与主窗口统一的 **应用内 Style C 目录选择弹窗**（`#modal-dirpicker`），直接由 WebView2 渲染并与主窗体共享合成管线，拖动、滚动与目录浏览毫秒级响应（`browse_directory()` 仅 ~2 ms）。
  - 快速访问通过读取注册表 `HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders` 并展开环境变量，正确支持用户重定向后的桌面/下载/文档目录；实时检测并高亮 `TopStar1`（含 `Pack`/`Addsong`）与 `TopStar2`（含 `Music`）目录徽标。
  - 在弹窗左下角保留 **`系统弹窗...`** 回退按钮，依次尝试独立进程 `win_dialog.py`（纯 Win32 COM）和 WinForms STA `BeginInvoke` 调度后的 `create_file_dialog`。

### 4.3 其他关键边界保护
- **任务协作式安全中止**：`webui_app.py` 维护 `_cancel_event`，批量转换/重生成封面/导出循环每完成一首检查一次取消标志，确保不会在 `.pak` 写盘中途强杀导致曲包损坏。
- **批量覆盖二次确认**：勾选列表中包含「2代已存在」曲目时，转换前弹出覆盖确认框，防止误覆盖已精修的曲包。
- **Windows `.bat` 换行与编码保护**：`.gitattributes` 显式配置 `*.bat -text` 与 `*.cmd -text`，确保 Git 仓库与 GitHub Download ZIP 均原样输出 GBK + CRLF 字节。

---

## 5. 源码模块索引

| 模块路径 | 职责说明 |
| :--- | :--- |
| [TopStar1 Studio.bat](../TopStar1%20Studio.bat) | 启动引导、Python/依赖自检、离线安装与静默拉起 `pythonw.exe` |
| [脚本/topstar_tool.py](../脚本/topstar_tool.py) | 统一调度入口（无参数进 GUI，拖放按目录类型路由解包转换或封面工作台） |
| [脚本/app_ui.py](../脚本/app_ui.py) | GUI 引导器与配置读写，优先启动 WebUI，无 `pywebview` 时回退 Tkinter |
| [脚本/webui_app.py](../脚本/webui_app.py) | PyWebView 后端控制器、全量 `js_api`、内置目录浏览 API、任务线程与封面工作台调度 |
| [脚本/webui/index.html](../脚本/webui/index.html) | 主界面、暗房封面工作台、平台筛选、内置目录选择弹窗与日志抽屉 DOM 结构 |
| [脚本/webui/styles.css](../脚本/webui/styles.css) | Style C 暖调浅色 / 曜石深色双主题视觉系统与交互动画 |
| [脚本/webui/app.js](../脚本/webui/app.js) | 前端状态管理、5 列自定义自然排序、拖拽缩放交互、内置目录选择器与实时双语渲染 |
| [脚本/win_dialog.py](../脚本/win_dialog.py) | 独立进程纯 Win32 COM `IFileOpenDialog` 回退弹窗（支持 PMv2 HiDPI） |
| [脚本/extract_topstar1_pak.py](../脚本/extract_topstar1_pak.py) | TopStar1 v2 曲包解密、目录表解析与解包提取 |
| [脚本/_reverse/lzo.py](../脚本/_reverse/lzo.py) | 纯 Python LZO 数据块解压实现 |
| [脚本/topstar1_to_topstar2.py](../脚本/topstar1_to_topstar2.py) | 1代曲目元数据/谱面/视频重组为 2代 `Music` 曲包核心管线 |
| [脚本/make_topstar2_cover.py](../脚本/make_topstar2_cover.py) | 4× 超采样 540×116 玻璃质感六边形封面与霓虹字体渲染引擎 |
| [脚本/cover_hd.py](../脚本/cover_hd.py) | 15 平台并发搜图、相关度分级、视觉去重、4× 超分与未转换封面预设缓存 |
| [脚本/cover_editor.py](../脚本/cover_editor.py) | 封面源图定位逻辑与独立 Tkinter 封面微调回退界面 |
| [脚本/chart_tool.py](../脚本/chart_tool.py) | TopStar2 `.pak` / AssetBundle 底层读写与贴图/谱面替换工具 |
| [脚本/unpack_pak.py](../脚本/unpack_pak.py) | TopStar2 `.pak` AES-256-ECB + 425 字节密钥 ZipCrypto 编解码 |
| [脚本/extract_bundle.py](../脚本/extract_bundle.py) | Unity 4.6 UnityWeb AssetBundle LZMA 解压与序列化对象解析 |
| [脚本/i18n.py](../脚本/i18n.py) | 全局中英文双语翻译词典 |
