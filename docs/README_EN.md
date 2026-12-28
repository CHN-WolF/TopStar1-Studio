[中文](README.md) | **English** · [User Guide](USER_GUIDE.md)

# TopStar1 Studio (`TopStar1-Studio`)

![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.14%20%2F%203.15-3776AB?style=flat-square)
![UI](https://img.shields.io/badge/UI-PyWebView%20(WebView2)-1E88E5?style=flat-square)
![Game](https://img.shields.io/badge/Game-TopStar1%20%E2%86%92%20TopStar2-9C27B0?style=flat-square)

A Windows desktop song converter and HD cover workbench that converts `TopStar1` official packs (`Pack`) and custom songs (`Addsong`) into ready-to-play `TopStar2` `Music` archives (`.pak` + `.avi`). Double-click <a href="../TopStar1%20Studio.bat"><code>TopStar1 Studio.bat</code></a> in the repository root to launch the UI silently, or drop song archives / libraries onto the launcher for one-step conversion or direct Cover Studio editing.

---

## Problems Solved

| Audience/Scenario | Common Pain Point | How This Tool Solves It |
| :--- | :--- | :--- |
| **Library Migration** | `TopStar1` official `Pack` and custom `Addsong` archives cannot be loaded directly by `TopStar2`, and manual repacking is slow and error-prone | **1-Click Batch Conversion**: Auto-detects `Pack` and `Addsong`, unpacks tracks, and packages ready-to-play `.pak` + `.avi` folders directly into `TopStar2\Music` |
| **Low-Res Covers** | Original TopStar 1 eyecatch art has low resolution and looks blurry or poorly cropped in TopStar 2's song list | **15-Platform HD Search + 4× Supersampling**: Queries 13 authoritative music platforms and 2 web image engines with visual deduplication, 4× upscaling, and `2160×464 → 540×116` translucent glass cover rendering |
| **Per-Song Cover Framing** | Previewing covers before conversion or adjusting group-shot framing usually requires slow repack-and-relaunch loops | **Live Cover Studio & Preset Persistence**: Pan, zoom, fill blurred edges, or paste clipboard art with live preview; unconverted songs save presets that apply automatically during batch conversion |
| **High-Refresh Windows 10** | Native Windows folder dialogs suffer from drag lag on high-refresh-rate displays with 1000Hz mice | **Zero-Lag Built-in Directory Picker**: Uses an in-app folder picker with Quick Access and live `TopStar1` / `TopStar2` detection badges while preserving a `System Dialog...` fallback |
| **Safe Large Batches** | Converting dozens of tracks risks accidental overwrites or corrupted `.pak` files if aborted mid-write | **Overwrite Guard & Clean Stop**: Starts unchecked with overwrite prompts; clicking **Stop** finishes writing the active track cleanly before halting and refreshing status |

---

## Key Features

### Song Conversion & Batch Jobs: TopStar 1 to TopStar 2
- **Official & Custom Song Support**: Scans both `TopStar1` official `Pack` archives and custom `Addsong` `.pak` files, converting checked items directly into `TopStar2\Music` with overwrite confirmation.
- **Cover-Only Rebuild & TopStar 1 Export**: Supports **Rebuild Selected Covers** (updates only `preview_*.pak` without repacking charts or videos) and **Export TopStar 1 Songs** (extracts official `Pack` tracks as standalone folders with `info.csv`).
- **Safe Batch Cancellation**: Click **Stop** at any point during a batch run to halt cleanly right after the current song finishes writing—never leaving half-written `.pak` archives.

### HD Cover Studio: 15-Platform Search, 4× Upscale & Presets
- **15-Platform Concurrent Search & Deduplication**: Searches 13 authoritative music platforms plus 2 web image engines concurrently, ranks by relevance, deduplicates visually to keep the highest resolution, and supports per-platform presets, candidate gallery filtering, and `Ctrl+V` clipboard pasting.
- **WYSIWYG Darkroom & 4× Supersampling**: Drag to pan, scroll to zoom, fine-tune sliders, toggle **Edge Blur Fill** and **2x Preview**, run 4× upscaling (built-in progressive 4× engine or GPU `realesrgan-ncnn-vulkan.exe` when detected), or drop local images directly onto the stage.
- **Unconverted Preview & Preset Persistence**: Works on both unconverted TopStar 1 tracks and existing TopStar 2 tracks; unconverted edits save as presets applied automatically during conversion, with navigation synced 1:1 to the main list sort order.

### Desktop UI & Shortcuts: Silent Launch, Custom Sorting & Drag-and-Drop
- **Silent Dual-Theme Desktop UI**: Powered by PyWebView (Edge WebView2) and launched via `pythonw.exe` with no lingering console window; routes output to a collapsible Activity Log drawer with live `中文 / EN` and Light/Dark theme persistence.
- **Zero-Lag Picker & 5-Column Sorting**: Built-in folder picker highlights `TopStar1` / `TopStar2` directories automatically (and accepts folders dropped directly onto the main window); defaults to Song ID ascending with persistent sorting across all 5 columns and quick-select pills.
- **Drag-and-Drop Workflows**: Drop a `.pak`, `Pack`, or `Addsong` folder onto the root launcher for one-step conversion, or drop `TopStar2\Music` (or a single song folder) to jump straight into Cover Studio.

---

## Requirements

| Component | Details |
| :--- | :--- |
| **OS** | Windows 10 / Windows 11 (64-bit, with built-in Edge WebView2 Runtime) |
| **Python** | Python 3.14 or 3.15 (auto-installed from `程序/` on first launch if missing) |
| **Python Packages** | `pycryptodome` (bundled offline `.whl`); `pillow`, `numpy`, `pywebview` (auto-installed online on first run) |
| **Optional GPU Upscale** | Place `realesrgan-ncnn-vulkan.exe` in `程序/` or on `PATH` (falls back to built-in 4× upscaler) |
| **Game Directories** | Local `TopStar1` (`Pack` / `Addsong`) and `TopStar2` (`Music`) directories |

---

## Quick Start

1. Keep the entire `TopStar1 Studio` folder intact (`donor/`, `程序/`, `脚本/`) and double-click <a href="../TopStar1%20Studio.bat"><code>TopStar1 Studio.bat</code></a> in the root directory.
2. Select your **TopStar 1 Dir** and **TopStar 2 Dir** (or drag folders onto the window), check the songs you want, and click **Convert to TopStar 2 Music**.
3. Fully exit and restart TopStar 2 to load the newly converted songs and HD covers.

> For detailed interface workflows, 15-platform Cover Studio framing & presets, drag-and-drop modes, and troubleshooting, see the **[User Guide](USER_GUIDE.md)**.

---

## Directory Layout

```text
TopStar1 Studio/
├─ TopStar1 Studio.bat               # Unified launcher: double-click for GUI; drop to convert or open Cover Studio
├─ .gitattributes                    # Enforces verbatim CRLF bytes for *.bat / *.cmd
├─ .gitignore                        # Ignores caches, extracted scratch folders, and local configs
├─ docs/                             # Bilingual documentation (zero .md files in repo root)
│  ├─ README.md                      # Chinese overview (auto-rendered on GitHub home)
│  ├─ README_EN.md                   # English README
│  ├─ 使用教程.md                     # Chinese User Guide & Troubleshooting
│  └─ USER_GUIDE.md                  # English User Guide & Troubleshooting
├─ donor/                            # TopStar2 donor templates (1234.pak / preview_1234.pak / cover_template.png)
├─ 程序/                              # Bundled Python installers, offline pycryptodome wheel, and lzma.exe
└─ 脚本/                              # Python backend, PyWebView Style C WebUI (webui/), and TS1/TS2 codecs
```

---

## CLI & Shortcut Usage

```bat
:: Launch the desktop GUI
TopStar1 Studio.bat

:: One-step convert a single Addsong archive or Pack folder
TopStar1 Studio.bat "F:\SteamLibrary\steamapps\common\TopStar1\Addsong\sample.pak"

:: Open Cover Studio directly on a TopStar 2 Music library
TopStar1 Studio.bat "F:\SteamLibrary\steamapps\common\TopStar2\Music"

:: List files inside a TopStar 1 archive without extracting
py -3 脚本\extract_topstar1_pak.py "F:\SteamLibrary\steamapps\common\TopStar1\Pack\Pattern.pak" --list
```
