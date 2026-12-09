**中文** | [English](README_EN.md) · [使用说明](使用说明.md) · [技术架构与实现说明](ARCHITECTURE.md)

# TopStar1 Studio (`TopStar1-Studio`)

![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.14%20%2F%203.15-3776AB?style=flat-square)
![UI](https://img.shields.io/badge/UI-PyWebView%20(WebView2)-1E88E5?style=flat-square)
![Game](https://img.shields.io/badge/Game-TopStar1%20%E2%86%92%20TopStar2-9C27B0?style=flat-square)

**TopStar1 Studio** 是一套面向 Windows 平台的 `TopStar1 → TopStar2` 歌曲转换与高清封面工作台工具，可将 `TopStar1` 官方曲包（`Pack`）与自制曲包（`Addsong`）无损解包并打包为 `TopStar2` 可直接加载的 `Music` 歌曲包（`.pak` + `.avi`）。

双击根目录的 [`TopStar1 Studio.bat`](../TopStar1%20Studio.bat) 即可通过 `pythonw.exe` **静默启动**桌面图形界面（无常驻 `cmd.exe` 黑窗口），也支持将 `.pak` 或歌曲目录直接拖放到 `.bat` 上一步转换或直达封面微调工作台。

## 文档导航

| 文档 | 面向读者 | 内容概要 |
| :--- | :--- | :--- |
| [README.md](README.md)（本文） | 所有用户 | 项目总览、核心特性、目录结构、环境要求与快速上手 |
| [使用说明.md](使用说明.md) | 桌面端用户 | 主界面分步操作、自定义列排序、未转换曲目封面预设、暗房微调与排错 |
| [技术架构与实现说明](ARCHITECTURE.md) | 开发者 / 维护者 | 整体架构图、1代解包与2代封装管线、4× 超采样封面引擎、无延迟内置选择器与源码索引 |
| [English Documentation](README_EN.md) | International Users | Complete English portal, user guide, and architecture reference |

---

## 核心特性

- **静默启动与现代双主题桌面端**：基于 PyWebView（Edge WebView2）构建，依赖就绪后由 `pythonw.exe` 无黑窗启动；顶栏支持 **`中文 / EN`** 实时切换与 **暖调浅色 / 曜石深色** 双主题切换，日志统一收纳至应用内可折叠终端抽屉。
- **内置零延迟目录选择器（专为 Win10 240Hz/1000Hz 优化）**：点击「选择目录...」默认弹出与主界面同风格的应用内目录选择框（支持快速访问、磁盘驱动器、可编辑路径栏、面包屑导航及自动识别 1代/2代游戏目录），彻底绕过 Windows 10 高刷高回报率环境下原生资源管理器弹窗拖动卡顿的问题，同时保留「系统弹窗...」回退入口。
- **自定义列排序与封面工作台 1:1 联动**：歌曲列表默认按 **歌曲 ID 升序**排列，支持点击 `歌曲 ID / 歌名 / 歌手 / 来源 / 状态` 任意列头切换升序/降序并持久化记忆；进入封面微调工作台后，切歌顺序与下拉列表自动与主列表当前顺序完全一致。
- **支持未转换曲目预览与封面预设持久化**：封面微调工作台同时纳入 1代未转换曲目与 2代已有曲目；对未转换曲目调整好封面构图或换图后可点击 **「保存封面预设」**，后续批量转换到 2代时会自动套用已保存的高清封面预设。
- **15 平台高清封面检索 + 4× 超采样合成**：并发检索 13 个权威音乐平台与 2 个搜索引擎，支持平台筛选预设、视觉去重、同图高分优先、浏览器搜图 + `Ctrl+V` 剪贴板粘贴与 4× AI 超清放大，最终以 `2160×464 → 540×116` 4× 超采样输出原生半透明玻璃质感封面。
- **全流程批处理与安全中止**：支持批量转换到 2代 `Music`、仅重生成选中封面、导出为 1代标准单曲；任务运行中可随时点击 **「停止任务」**，等待当前曲目完整写盘后安全结束，绝不产生半截损坏 `.pak`。

---

## 目录结构

```text
TopStar1 Studio/
├─ TopStar1 Studio.bat               # 统一入口：双击静默启动 GUI；拖放可一步转换或直达封面工作台
├─ .gitattributes                    # 强制 *.bat / *.cmd 保持 CRLF 原始字节，避免 Git 换行破坏
├─ .gitignore                        # 忽略缓存、导出中间目录与本地配置
├─ docs/                             # 中英文双语文档门户（仓库根目录不放 .md）
│  ├─ README.md                      # 中文项目首页（GitHub 默认展示）
│  ├─ README_EN.md                   # English README
│  ├─ 使用说明.md                     # 中文详细使用指南
│  ├─ USER_GUIDE.md                  # English User Guide
│  ├─ ARCHITECTURE.md                # 中文技术架构与实现说明
│  └─ ARCHITECTURE_EN.md             # English Architecture & Implementation
├─ donor/                            # TopStar2 封装母版资源（请勿删除或拆分）
│  ├─ 1234.pak                       # 2代主曲包母版
│  ├─ preview_1234.pak               # 2代预览包母版
│  └─ cover_template.png             # 540×116 原始封面边框模板
├─ 程序/                              # 离线运行环境与辅助二进制
│  ├─ python-3.15.2-amd64.exe        # 内置 Python 3.15 安装包（优先）
│  ├─ python-3.14.10-amd64.exe       # 内置 Python 3.14 安装包（备用）
│  ├─ pycryptodome-*.whl             # 离线 AES/ZipCrypto 加密依赖轮子
│  └─ lzma.exe                       # UnityWeb AssetBundle LZMA 压缩工具
└─ 脚本/                              # Python 后端与 WebUI 前端源码
   ├─ topstar_tool.py                # 统一调度入口（双击进 GUI / 拖放进解包或封面工作台）
   ├─ app_ui.py                      # GUI 启动桥接（优先 PyWebView，缺失时回退 Tkinter）
   ├─ webui_app.py                   # PyWebView 桌面端主控、JS-Python API、排序与内置目录选择器
   ├─ webui/                         # Style C 前端界面（index.html / styles.css / app.js）
   ├─ win_dialog.py                  # 独立进程纯 Win32 COM 原生系统弹窗回退助手
   ├─ extract_topstar1_pak.py        # TopStar1 v2 .pak 解密与解包器
   ├─ _reverse/lzo.py                # 1代曲包 LZO 块解压实现
   ├─ topstar1_to_topstar2.py        # 1代曲目元数据/谱面/音视频打包为 2代 Music 曲包
   ├─ chart_tool.py                  # TopStar2 曲包/AssetBundle 读写引擎
   ├─ unpack_pak.py                  # TopStar2 .pak AES-256-ECB + ZipCrypto 加解密
   ├─ extract_bundle.py              # Unity 4.6 UnityWeb AssetBundle 解析器
   ├─ make_topstar2_cover.py         # 4× 超采样 540×116 霓虹封面合成管线
   ├─ cover_hd.py                    # 15 平台并发搜图、视觉去重、4× 超分与封面预设缓存
   ├─ cover_editor.py                # 封面工作台辅助逻辑与 Tkinter 回退编辑器
   └─ i18n.py                        # 桌面端与 CLI 中英文双语词典
```

---

## 环境要求

| 组件 | 要求说明 |
| :--- | :--- |
| **操作系统** | Windows 10 / Windows 11（64 位，内置 Microsoft Edge WebView2 运行时） |
| **Python** | Python 3.14 或 3.15（首次运行若缺失，由 `TopStar1 Studio.bat` 自动从 `程序/` 安装） |
| **Python 依赖** | `pycryptodome`（内置离线 `.whl`）；`pillow`、`numpy`、`pywebview`（首次运行联网自动补齐） |
| **可选加速** | 如需 GPU 4× 超分，可将 `realesrgan-ncnn-vulkan.exe` 放入 `程序/` 或系统 `PATH`（未放时使用内置 4× 超分） |
| **游戏目录** | 本地 `TopStar1`（含 `Pack` / `Addsong`）与 `TopStar2`（含 `Music`）目录 |

---

## 快速开始

### 1. 桌面图形界面（推荐）
1. 保持整个 `TopStar1 Studio` 文件夹完整（勿拆分 `donor/`、`程序/`、`脚本/`），双击 **`TopStar1 Studio.bat`**。
2. 首次启动会自动检查并补齐 Python 与依赖；之后每次启动都会静默打开桌面界面。
3. 点击顶部的「选择目录...」分别指定 **1代游戏目录** 与 **2代游戏目录**（路径自动记忆）。
4. 在歌曲列表中搜索、点击列头自定义排序（默认按歌曲 ID 升序）并勾选目标曲目，点击 **`转换选中到 2代 Music`** 即可直接输出到 2代曲库。
5. 需要微调封面时，双击任意歌曲（含未转换曲目）或点击 **`封面微调预览...`** 进入暗房工作台；未转换曲目保存为预设后会在转换时自动生效，已转换曲目直接写入 `preview_<歌曲ID>.pak`。

### 2. 拖放快捷转换 / 直达封面工作台
- **一步转换**：将单个 `.pak`、`TopStar1\Addsong`、`TopStar1\Pack` 或已解包目录拖放到 `TopStar1 Studio.bat` 上，自动解包并在同级生成 `TopStar2_Music\`。
- **直达封面工作台**：将 `TopStar2\Music` 或单个 2代歌曲目录（含 `preview_*.pak`）拖放到 `TopStar1 Studio.bat` 上，直接静默进入封面微调工作台。

---

## 使用提示与常见问题

- **完整目录不可拆分**：请始终保留 `donor/`、`程序/`、`脚本/` 与 `TopStar1 Studio.bat` 在同一目录，否则会提示 `donor pak missing` 或找不到脚本。
- **转换后进游戏看不到新歌或新封面**：请确认 `<歌曲ID>.pak`、`preview_<歌曲ID>.pak`、`<歌曲ID>.avi`、`preview_<歌曲ID>.avi` 均位于 `TopStar2\Music\<歌曲ID>\`，并**完全退出重启 TopStar2**。
- **想查看详细转换日志**：点击主界面右下角 **「运行日志」** 即可展开内置可折叠终端抽屉（支持一键复制和清空），无需打开 `cmd.exe`。
- **双击没有弹出窗口**：查看 `脚本\last_error.log`；若是依赖被误删，工具会自动重置缓存标记，再次双击 `TopStar1 Studio.bat` 即可自动重新安装。
- **想要切换原生 Windows 目录弹窗**：在内置目录选择框左下角点击 **`系统弹窗...`** 即可按需唤起独立进程的原生 Win32 目录选择框。

更多详细操作见 [使用说明.md](使用说明.md)。

---

## 命令行 / 快捷用法

在仓库根目录或任意终端中也可以直接调用统一入口脚本或底层解包/打包脚本：

```bat
:: 启动桌面图形界面
TopStar1 Studio.bat

:: 一步转换单个 Addsong 曲包或整个 Pack 目录
TopStar1 Studio.bat "F:\SteamLibrary\steamapps\common\TopStar1\Addsong\sample.pak"

:: 直达指定 2代曲库的封面微调工作台
TopStar1 Studio.bat "F:\SteamLibrary\steamapps\common\TopStar2\Music"

:: 仅列出 1代 .pak 内部文件清单（不解包）
py -3 脚本\extract_topstar1_pak.py "F:\SteamLibrary\steamapps\common\TopStar1\Pack\Pattern.pak" --list
```
