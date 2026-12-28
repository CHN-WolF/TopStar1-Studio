**中文** | [English](README_EN.md) · [使用教程](使用教程.md)

# TopStar1 Studio (`TopStar1-Studio`)

![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.14%20%2F%203.15-3776AB?style=flat-square)
![UI](https://img.shields.io/badge/UI-PyWebView%20(WebView2)-1E88E5?style=flat-square)
![Game](https://img.shields.io/badge/Game-TopStar1%20%E2%86%92%20TopStar2-9C27B0?style=flat-square)

面向 **Windows 平台 TopStar 玩家与曲库整理者** 的 `TopStar1 → TopStar2` 歌曲批量转换与高清封面工作台桌面工具。双击根目录的 <a href="../TopStar1%20Studio.bat"><code>TopStar1 Studio.bat</code></a> 即可无黑框静默启动图形界面，也支持将 1代曲包或 2代曲库直接拖放到启动脚本上一步转换或直达封面工作台。

---

## 解决什么痛点

| 角色/场景 | 常见痛点 | 本工具如何解决 |
| :--- | :--- | :--- |
| **1代曲库迁移** | `TopStar1` 的官方 `Pack` 与自制 `Addsong` 曲包格式无法直接被 `TopStar2` 识别，手动解包再重封装极其耗时 | **一键批量转换**：自动识别 `Pack` 与 `Addsong`，批量解包并封装为 `TopStar2\Music` 可直接运行的 `.pak` + `.avi` 标准曲目 |
| **低清封面模糊** | 1代原版底图分辨率偏低，直接套用进 2代歌单显得模糊或裁切比例不佳 | **15 平台高清搜图 + 4× 超采样合成**：并发检索 13 个权威音乐平台与 2 个图库引擎，自动视觉去重并结合 4× 超分与 `2160×464 → 540×116` 原生半透明玻璃封面渲染 |
| **封面逐首精修** | 转换前无法提前预览封面效果，换图、平移、缩放与多人团体构图反复重打包效率低 | **实时封面工作台与预设持久化**：支持拖拽构图、滚轮缩放、边缘模糊填充与剪贴板粘贴；未转换曲目可先保存封面预设，转换时自动套用 |
| **Windows 10 高刷用户** | 在高刷新率显示器与高回报率鼠标环境下，系统原生目录选择框存在明显拖动卡顿 | **零延迟内置目录选择器**：应用内自绘目录选择框（支持快速访问与自动高亮 `TopStar1` / `TopStar2` 目录），同时保留 `系统弹窗...` 回退入口 |
| **大批量任务防错** | 批量转换几十上百首歌时容易误覆盖或中途需要中断，强行关窗口可能写出损坏的 `.pak` | **覆盖确认 + 安全中止**：默认全不勾选、覆盖前二次确认；运行中点击 `停止任务` 会待当前曲目完整写盘后安全结束并刷新列表 |

---

## 核心功能

### 曲目转换与批处理：1代官方/自制包一键转 2代
- **官方与自制全覆盖**：自动扫描 `TopStar1` 的官方 `Pack` 与自制 `Addsong`，支持一键批量转换写入 2代 `Music` 目录（覆盖已有曲目前先确认）。
- **按需重做封面与 1代单曲导出**：支持 **「仅重生成选中歌曲封面」**（只更新 `preview_*.pak` 封面，不重打包谱面与视频），也支持将官方 `Pack` 曲目导出为带 `info.csv` 的标准 1代单曲目录。
- **安全批处理与随时中止**：任务运行期间可随时点击 **「停止任务」**，待当前曲目完整写盘后干净终止剩余队列，避免产生半成品或损坏曲包。

### 高清封面工作台：15 平台搜图、4× 超分与未转换预设
- **15 平台并发检索与视觉去重**：并发查询 13 个权威音乐平台与 2 个图片搜索引擎，按相关度分级并视觉去重保留最高分辨率版本，支持平台自定义勾选、快捷预设、候选图库筛选与浏览器复制后 `Ctrl+V` 直接粘贴。
- **所见即所得构图与 4× 超采样渲染**：支持左键拖拽、滚轮缩放、滑块精调、`边缘模糊填充`、`2倍放大预览`、内置 4× 超分（检测 `realesrgan-ncnn-vulkan.exe` 时自动切换 GPU 超分）及本地图片拖放替换。
- **未转换预览与预设持久化**：同时覆盖 1代未转换与 2代已存在曲目；未转换曲目保存为封面预设，在批量转换到 2代时自动套用，且工作台与主列表当前列排序 1:1 同步。

### 桌面交互与快捷入口：静默运行、自定义排序与拖放模式
- **静默双主题桌面端**：基于 PyWebView（Edge WebView2）并通过 `pythonw.exe` 无黑框启动，运行日志收纳于可折叠抽屉，支持 `中文 / EN` 与浅色/深色主题实时切换并自动记忆配置。
- **零延迟选择器与 5 列自定义排序**：内置快速目录选择器自动识别 `TopStar1` / `TopStar2` 目录（也支持将游戏目录直接拖入主窗口）；主列表默认按歌曲 ID 升序，支持 5 列任意切换排序与快捷筛选勾选。
- **拖放快捷入口**：无需打开主界面，直接将 `.pak`、`Pack`、`Addsong` 拖放到启动脚本即可一步转换，拖入 `TopStar2\Music` 或单曲目录则直接进入封面工作台。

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

1. 保持整个 `TopStar1 Studio` 目录完整（勿拆分 `donor/`、`程序/`、`脚本/`），双击根目录的 <a href="../TopStar1%20Studio.bat"><code>TopStar1 Studio.bat</code></a>。
2. 在界面顶部选择 **1代游戏目录** 与 **2代游戏目录**（或直接将目录拖入窗口），勾选目标歌曲后点击 **「转换选中到 2代 Music」**。
3. 转换完成后完全退出并重启 TopStar2，即可在游戏内看到新歌与高清封面。

> 详细的界面按钮与快捷键、15 平台封面工作台微调与预设、拖放快捷模式及故障排查，请查看 **[使用教程](使用教程.md)**。

---

## 目录结构

```text
TopStar1 Studio/
├─ TopStar1 Studio.bat               # 统一入口：双击静默启动 GUI；拖放可一步转换或直达封面工作台
├─ .gitattributes                    # 强制 *.bat / *.cmd 保持 CRLF 原始字节
├─ .gitignore                        # 忽略缓存、导出中间目录与本地配置
├─ docs/                             # 中英文双语文档（仓库根目录不放 .md）
│  ├─ README.md                      # 中文项目首页（GitHub 仓库主页自动渲染）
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
