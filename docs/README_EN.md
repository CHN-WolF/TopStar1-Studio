[中文](README.md) | **English**

# TopStar1 Studio

**TopStar1 Studio** converts `TopStar1` song `.pak` archives (both official `Pack` libraries and custom `Addsong` packs) into `TopStar2` `Music` song packs (`.pak` + `.avi`), complete with an immersive HD Cover Studio and 15-source online HD artwork search.

## Launcher

- **`TopStar1 Studio.bat`**
  - **Double-click**: Silently launches **TopStar1 Studio** (PyWebView / Edge WebView2 desktop app) via `pythonw.exe` with **no lingering `cmd.exe` console window**; all conversion logs stay inside the app's collapsible log drawer.
  - **Drag & Drop**: Drop `.pak` files, `Addsong`, `Pack`, or extracted folders for one-step conversion; drop a TopStar2 `Music` or single song folder to jump straight into Cover Studio.

## Key Features

- **Dual Theme & Instant Bilingual UI**: Hot-switch between Warm Alabaster (Light) and Obsidian Studio (Dark) themes as well as `中文 / EN` with zero restart; preferences and directories persist in `脚本/ui_config.json`.
- **Smart Scanning & Cancellable Batch Jobs**: Auto-detects `Pack`, `Addsong`, and `Music`, with search, quick-select pills, batch conversion, cover-only rebuilds, TopStar1 exports, and a **Stop** button to safely abort running jobs mid-batch.
- **HD Cover Pipeline (4x Supersampling + 15 Online Sources)**:
  - Concurrent search across 13 authoritative music platforms (Apple Music/iTunes, YouTube Music, Naver VIBE, Melon, Genie, QQ Music, NetEase Cloud Music, KuGou, KuWo, Deezer, Genius, YouTube Official MV, MusicBrainz) plus 2 image search engines (Bing, 360), with platform toggles, visual deduplication, and automatic highest-resolution upgrade.
  - Full candidate gallery with per-platform filter tabs, browser shortcuts for Google/Baidu Images with `Ctrl+V` clipboard paste, 4x AI upscaling (built-in 4x engine or optional GPU `realesrgan-ncnn-vulkan`), and 4x supersampled cover composition.
  - Darkroom Cover Studio with drag-to-pan, wheel zoom, ambient edge blur fill, crisp HiDPI 2x preview, and one-click `preview_*.pak` writing.

See [USER_GUIDE.md](USER_GUIDE.md) for the complete walkthrough and troubleshooting.
