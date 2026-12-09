**中文** | [English](README_EN.md) · [使用教程](使用教程.md)

# TopStar1 Studio (`TopStar1-Studio`)

![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.14%20%2F%203.15-3776AB?style=flat-square)
![UI](https://img.shields.io/badge/UI-PyWebView%20(WebView2)-1E88E5?style=flat-square)
![Game](https://img.shields.io/badge/Game-TopStar1%20%E2%86%92%20TopStar2-9C27B0?style=flat-square)

**TopStar1 Studio** 是一套面向 Windows 平台的 `TopStar1 → TopStar2` 歌曲转换与高清封面工作台工具，可将 `TopStar1` 官方曲包（`Pack`）与自制曲包（`Addsong`）解包并打包为 `TopStar2` 可直接识别的 `Music` 歌曲包（`.pak` + `.avi`）。

双击根目录的 [`TopStar1 Studio.bat`](../TopStar1%20Studio.bat) 即可通过 `pythonw.exe` 静默启动桌面界面，也支持直接将曲包或目录拖放到 `.bat` 上一步转换或直达封面工作台。

## 文档导航

| 文档 | 面向读者 | 内容概要 |
| :--- | :--- | :--- |
| [README.md](README.md)（本文） | 所有用户 | 项目概览、核心特性、环境要求、3 步快速开始、目录结构与命令速查 |
| [使用教程.md](使用教程.md) | 桌面端用户 | 首次初始化、主界面控件、封面工作台与预设、拖放模式、放入游戏及全部排错 |
| [English Documentation](README_EN.md) | International Users | English portal README and complete User Guide |

---

## 核心特性

- **现代双主题静默桌面端**：基于 PyWebView（Edge WebView2）构建，无常驻 `cmd.exe` 黑窗口；支持 **`中文 / EN`** 与 **浅色 / 深色** 实时切换，日志统一收纳于应用内抽屉。
- **零延迟内置目录选择器**：应用内自绘 Style C 目录选择框（支持快速访问、磁盘列表、面包屑与游戏目录自动识别），彻底绕过 Windows 10 高刷高回报率鼠标下原生弹窗拖动卡顿，同时保留 `系统弹窗...` 回退入口。
- **自定义列排序与工作台 1:1 联动**：主列表默认按歌曲 ID 升序，支持 5 列任意切换排序并记忆；封面工作台自动同步当前排序顺序。
- **未转换曲目预览与预设持久化**：封面工作台同时覆盖 1代未转换与 2代已有曲目；未转换曲目可保存封面预设，批量转换时自动套用。
- **15 平台高清搜图 + 4× 超采样合成**：并发检索 13 个权威音乐平台与 2 个图库引擎，支持视觉去重、4× AI 超分与 `2160×464 → 540×116` 原生半透明玻璃质感封面渲染。
- **安全批处理与随时中止**：支持批量转换、仅重生成封面与导出 1代标准单曲；运行中可随时安全停止，当前曲目完整写盘后结束。

---

## 环境要求

| 组件 | 要求说明 |
| :--- | :--- |
| **操作系统** | Windows 10 / Windows 11（64 位，内置 Edge WebView2 运行时） |
| **Python** | Python 3.14 或 3.15（缺失时首次启动自动从 `程序/` 安装） |
| **Python 依赖** | `pycryptodome`（内置离线 `.whl`）；`pillow`、`numpy`、`pywebview`（首次运行联网自动补齐） |
| **可选 GPU 超分** | 将 `realesrgan-ncnn-vulkan.exe` 放入 `程序/` 或系统 `PATH` 自动启用（未放则用内置 4× 超分） |
| **游戏目录** | 本地 `TopStar1`（含 `Pack` / `Addsong`）与 `TopStar2`（含 `Music`）目录 |

---

## 快速开始

1. 保持整个 `TopStar1 Studio` 目录完整（勿拆分 `donor/`、`程序/`、`脚本/`），双击 **`TopStar1 Studio.bat`**。
2. 在界面顶部选择 **1代游戏目录** 与 **2代游戏目录**，勾选目标歌曲后点击 **`转换选中到 2代 Music`**。
3. 转换完成后完全重启 TopStar2 即可在游戏内看到新歌与封面。

> 详细的界面按钮说明、封面暗房微调与预设、拖放快捷模式及常见问题排查，请阅读 **[使用教程.md](使用教程.md)**。

---

## 目录结构

```text
TopStar1 Studio/
├─ TopStar1 Studio.bat               # 统一入口：双击静默启动 GUI；拖放可一步转换或直达封面工作台
├─ .gitattributes                    # 强制 *.bat / *.cmd 保持 CRLF 原始字节
├─ .gitignore                        # 忽略缓存、导出中间目录与本地配置
├─ docs/                             # 中英文双语文档（仓库根目录不放 .md）
│  ├─ README.md                      # 中文项目首页
│  ├─ README_EN.md                   # English README
│  ├─ 使用教程.md                     # 中文详细使用教程与排错
│  └─ USER_GUIDE.md                  # English User Guide & Troubleshooting
├─ donor/                            # TopStar2 封装母版资源（1234.pak / preview_1234.pak / cover_template.png）
├─ 程序/                              # 内置 Python 安装包、pycryptodome 离线轮子与 lzma.exe
└─ 脚本/                              # Python 后端、PyWebView Style C 前端（webui/）与 1代/2代编解码模块
```

---

## 命令行 / 快捷用法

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
