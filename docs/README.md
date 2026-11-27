**中文** | [English](README_EN.md)

# TopStar1 Studio

**TopStar1 Studio** 用于将 `TopStar1` 的 `.pak` 歌曲包（含官方曲包 `Pack` 与自制曲 `Addsong`）转换为 `TopStar2` 可直接识别的 `Music` 歌曲包（`.pak` + `.avi`），并提供全屏高清封面微调与 15 平台联网高清封面搜索工作台。

## 核心入口

- **`TopStar1 Studio.bat`**
  - **直接双击**：通过 `pythonw.exe` 静默启动 **TopStar1 Studio** 现代桌面端（基于 PyWebView / Edge WebView2），**不保留 `cmd.exe` 黑窗口**，转换日志全部收纳在应用内可折叠日志抽屉中。
  - **拖放使用**：支持将 `.pak`、`Addsong`、`Pack` 或已解包目录拖到该脚本上一步转换；拖入 2代 `Music` 或单曲目录可直接静默打开封面微调工作台。

## 主要功能

- **现代双主题与中英文热切换**：支持暖调浅色（Warm Alabaster）/ 曜石深色（Obsidian Studio）主题与 `中文 / EN` 一键即时切换，偏好与目录自动保存到 `脚本/ui_config.json`。
- **智能目录识别与批量转换**：自动识别 1代 `Pack` / `Addsong` 与 2代 `Music`，支持搜索、快捷筛选、批量转换、仅重生成封面、导出 1代单曲，以及**任务中途一键停止**。
- **高清封面管线（4× 超采样 + 15 平台搜图）**：
  - 并发搜索 13 个权威音乐平台（Apple Music/iTunes、YouTube Music、Naver VIBE、Melon、Genie、QQ 音乐、网易云音乐、酷狗、酷我、Deezer、Genius、YouTube 官方 MV、MusicBrainz）与 2 个搜索引擎（必应、360），支持平台筛选开关、视觉去重与同图高分优先升级。
  - 内置全量候选图库（按平台即时筛选）、谷歌/百度图片浏览器快捷搜图 + `Ctrl+V` 剪贴板粘贴、4倍超清放大（内置 4× 超分，可选 GPU `realesrgan-ncnn-vulkan`）及 4× 超采样高清封面合成。
  - 暗房预览工作台支持左键拖拽、滚轮缩放、边缘模糊填充、2倍原生超清放大预览与一键写入 `preview_*.pak`。

详细操作步骤与常见问题见 [使用说明.md](使用说明.md)。
