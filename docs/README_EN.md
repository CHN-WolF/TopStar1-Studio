[中文](README.md) | **English** · [User Guide](USER_GUIDE.md) · [Architecture & Implementation](ARCHITECTURE_EN.md)

# TopStar1 Studio (`TopStar1-Studio`)

![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.14%20%2F%203.15-3776AB?style=flat-square)
![UI](https://img.shields.io/badge/UI-PyWebView%20(WebView2)-1E88E5?style=flat-square)
![Game](https://img.shields.io/badge/Game-TopStar1%20%E2%86%92%20TopStar2-9C27B0?style=flat-square)

**TopStar1 Studio** is a Windows desktop converter and HD cover workbench that extracts official `TopStar1` packs (`Pack`) and custom songs (`Addsong`) and builds ready-to-play `TopStar2` `Music` song folders (`.pak` + `.avi`).

Double-click [`TopStar1 Studio.bat`](../TopStar1%20Studio.bat) to launch the desktop UI **silently** via `pythonw.exe` (no lingering `cmd.exe` console), or drag `.pak` files / song folders directly onto the `.bat` launcher for one-step conversion or direct Cover Studio editing.

## Documentation

| Guide | Audience | Overview |
| :--- | :--- | :--- |
| [README_EN.md](README_EN.md) (this file) | All Users | Project overview, key features, directory layout, requirements, and quick start |
| [USER_GUIDE.md](USER_GUIDE.md) | Desktop Users | Step-by-step UI guide, custom column sorting, unconverted cover presets, darkroom studio, and troubleshooting |
| [Architecture & Implementation](ARCHITECTURE_EN.md) | Developers / Maintainers | System architecture diagram, TS1 unpack & TS2 repack pipelines, 4× cover engine, zero-lag picker, and source index |
| [中文文档](README.md) | 中文用户 | 完整中文项目首页、使用说明与技术架构文档 |

---

## Key Features

- **Silent Launch & Modern Dual-Theme UI**: Built on PyWebView (Edge WebView2) and launched silently via `pythonw.exe` once dependencies are ready; supports instant live **`中文 / EN`** switching and **Light (Warm Alabaster) / Dark (Obsidian Studio)** themes, with logs consolidated into an in-app collapsible log drawer.
- **Built-in Zero-Lag Directory Picker (Win10 240Hz / 1000Hz Safe)**: Clicking **Browse...** opens a native-feeling Style C in-app directory picker modal (Quick Access, drive list, editable path bar, clickable breadcrumbs, and live TopStar1/TopStar2 folder badges), bypassing OS-level `explorerframe.dll` drag lag on Windows 10 22H2 high-refresh / 1000Hz mouse setups while retaining a **System Dialog...** fallback button.
- **Custom Column Sorting & 1:1 Cover Studio Sync**: The song table defaults to **Song ID ascending** and supports clicking any column header (`Song ID`, `Title`, `Artist`, `Source`, `Status`) to toggle ascending/descending order (persisted in `ui_config.json`). Opening Cover Studio inherits the exact active main-list order for Prev/Next and dropdown navigation.
- **Unconverted Cover Preview & Preset Persistence**: Cover Studio includes both unconverted TopStar 1 tracks and existing TopStar 2 tracks. Adjusting or replacing artwork for an unconverted song saves a **Cover Preset**, which is automatically applied when the song is converted to TopStar 2.
- **15-Platform HD Artwork Search & 4× Supersampling**: Concurrently queries 13 authoritative music platforms plus 2 web image engines with source presets, visual deduplication, highest-resolution selection, browser search + `Ctrl+V` clipboard paste, optional 4× upscaling, and `2160×464 → 540×116` 4× supersampled glass-panel cover rendering.
- **Batch Workflows & Safe Cancellation**: Supports batch conversion to TopStar 2 `Music`, cover-only rebuilds, and exporting official tracks as standalone TopStar 1 folders. Clicking **Stop** during a batch job halts cleanly after the active song completes without corrupting any `.pak`.

---

## Directory Layout

```text
TopStar1 Studio/
├─ TopStar1 Studio.bat               # Unified launcher: double-click for GUI; drop for one-step convert or Cover Studio
├─ .gitattributes                    # Enforces verbatim CRLF bytes for *.bat / *.cmd in Git
├─ .gitignore                        # Ignores caches, extracted scratch dirs, and local configs
├─ docs/                             # Bilingual documentation portal (zero .md files in repo root)
│  ├─ README.md                      # Chinese portal README
│  ├─ README_EN.md                   # English portal README
│  ├─ 使用说明.md                     # Chinese User Guide
│  ├─ USER_GUIDE.md                  # English User Guide
│  ├─ ARCHITECTURE.md                # Chinese Architecture & Implementation
│  └─ ARCHITECTURE_EN.md             # English Architecture & Implementation
├─ donor/                            # TopStar2 donor packaging templates (keep intact)
│  ├─ 1234.pak                       # Donor TopStar2 main song pack
│  ├─ preview_1234.pak               # Donor TopStar2 preview pack
│  └─ cover_template.png             # Original 540×116 frame reference template
├─ 程序/                              # Offline installers, wheel packages, and helper binaries
│  ├─ python-3.15.2-amd64.exe        # Bundled Python 3.15 installer (preferred)
│  ├─ python-3.14.10-amd64.exe       # Bundled Python 3.14 installer (fallback)
│  ├─ pycryptodome-*.whl             # Offline AES/ZipCrypto wheel package
│  └─ lzma.exe                       # UnityWeb AssetBundle LZMA compressor
└─ 脚本/                              # Python backend and WebUI frontend sources
   ├─ topstar_tool.py                # Unified entry dispatcher (GUI vs drag-and-drop)
   ├─ app_ui.py                      # GUI bootstrapper (PyWebView primary, Tkinter fallback)
   ├─ webui_app.py                   # PyWebView desktop controller, JS-Python bridge, sorting & in-app dir picker
   ├─ webui/                         # Style C frontend assets (index.html / styles.css / app.js)
   ├─ win_dialog.py                  # Isolated pure Win32 COM native dialog fallback helper
   ├─ extract_topstar1_pak.py        # TopStar1 v2 .pak decryptor & extractor
   ├─ _reverse/lzo.py                # LZO block decompressor for TopStar1 archives
   ├─ topstar1_to_topstar2.py        # TopStar1 metadata/charts/AV → TopStar2 Music packer
   ├─ chart_tool.py                  # TopStar2 .pak / AssetBundle read-write engine
   ├─ unpack_pak.py                  # TopStar2 .pak AES-256-ECB + ZipCrypto codec
   ├─ extract_bundle.py              # Unity 4.6 UnityWeb AssetBundle parser
   ├─ make_topstar2_cover.py         # 4× supersampled 540×116 neon cover compositor
   ├─ cover_hd.py                    # 15-platform concurrent artwork search, dedup, 4× upscale & presets
   ├─ cover_editor.py                # Cover Studio helpers & Tkinter fallback editor
   └─ i18n.py                        # Bilingual Chinese/English string catalog
```

---

## Requirements

| Component | Details |
| :--- | :--- |
| **OS** | Windows 10 / Windows 11 (64-bit, with built-in Microsoft Edge WebView2 Runtime) |
| **Python** | Python 3.14 or 3.15 (auto-installed from `程序/` on first launch if missing) |
| **Python Packages** | `pycryptodome` (bundled offline `.whl`); `pillow`, `numpy`, `pywebview` (auto-installed online on first run) |
| **Optional GPU Upscale** | Place `realesrgan-ncnn-vulkan.exe` in `程序/` or on `PATH` for GPU 4× upscaling (falls back to built-in 4× engine) |
| **Game Directories** | Local `TopStar1` (`Pack` / `Addsong`) and `TopStar2` (`Music`) directories |

---

## Quick Start

### 1. Desktop GUI (Recommended)
1. Keep the entire `TopStar1 Studio` folder intact (`donor/`, `程序/`, `脚本/`) and double-click **`TopStar1 Studio.bat`**.
2. On first launch, Python and required packages are installed automatically; subsequent launches open the desktop app silently.
3. Click **Browse...** to select your **TopStar 1 Dir** and **TopStar 2 Dir** (paths are persisted automatically).
4. Filter or sort songs by clicking any column header (defaults to Song ID ascending), check the tracks you want, and click **`Convert to TopStar 2 Music`**.
5. Double-click any track (including unconverted ones) or click **`Cover Preview...`** to fine-tune artwork. Unconverted tracks save a **Cover Preset** that is applied automatically upon conversion; existing TopStar 2 tracks write straight to `preview_<song_id>.pak`.

### 2. Drag-and-Drop Shortcuts
- **One-Step Convert**: Drag a `.pak`, `TopStar1\Addsong`, `TopStar1\Pack`, or extracted folder onto `TopStar1 Studio.bat` to unpack and generate `TopStar2_Music\` beside it.
- **Direct to Cover Studio**: Drag a `TopStar2\Music` folder or single TopStar 2 song folder (containing `preview_*.pak`) onto `TopStar1 Studio.bat` to open Cover Studio silently.

---

## Tips & FAQ

- **Keep folders intact**: Never separate `donor/`, `程序/`, or `脚本/` from `TopStar1 Studio.bat`, or packing will fail with `donor pak missing`.
- **New songs or covers not visible in-game**: Verify `<song_id>.pak`, `preview_<song_id>.pak`, `<song_id>.avi`, and `preview_<song_id>.avi` are inside `TopStar2\Music\<song_id>\`, then **fully exit and restart TopStar 2**.
- **Viewing detailed conversion logs**: Toggle **Run Log** in the bottom-right corner of the main window to open the built-in log drawer (with Copy and Clear actions).
- **Window does not appear on double-click**: Inspect `脚本\last_error.log`. If a package was removed, the launcher resets its dependency stamp automatically—double-click `TopStar1 Studio.bat` again to reinstall.
- **Need the classic Windows folder dialog**: Click **`System Dialog...`** in the bottom-left corner of the built-in folder picker modal to invoke the isolated Win32 COM fallback dialog.

See [USER_GUIDE.md](USER_GUIDE.md) for full instructions.

---

## CLI & Shortcut Usage

You can also invoke the launcher or lower-level tools directly from Command Prompt:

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
