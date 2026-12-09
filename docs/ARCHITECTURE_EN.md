[中文](ARCHITECTURE.md) | **English** · [← Back to README](README_EN.md)

# TopStar1 Studio — Architecture & Implementation

This document explains the internal architecture of **TopStar1 Studio** for developers and maintainers: launcher self-healing, TopStar 1 archive decryption, TopStar 2 donor repacking, the 4× supersampled HD cover engine, custom list sorting with unconverted cover presets, and the zero-lag in-app directory picker engineered for Windows 10 high-refresh / high-polling-rate setups.

---

## 1. High-Level Architecture

```mermaid
flowchart TD
    BAT["TopStar1 Studio.bat (Env Check / Offline Wheel / Silent pythonw)"] --> ENTRY["脚本/topstar_tool.py (Dual-Mode Dispatcher)"]

    ENTRY -->|"No Args (Double-Click)"| APPUI["脚本/app_ui.py (GUI Bootstrapper)"]
    ENTRY -->|"Drop TS1 pak or folder"| EXTRACT["脚本/extract_topstar1_pak.py + _reverse/lzo.py"]
    ENTRY -->|"Drop TS2 Music or song"| WEBUI["脚本/webui_app.py (PyWebView Desktop App)"]

    APPUI -->|"Primary (Edge WebView2)"| WEBUI
    APPUI -.->|"Fallback if pywebview missing"| TK["Tkinter Fallback UI (app_ui.py / cover_editor.py)"]

    WEBUI <-->|"JS-Python Bridge"| FRONT["脚本/webui/ (index.html / styles.css / app.js)"]
    FRONT -->|"Browse Dir (Zero-Lag Default)"| DIRPICK["In-App Style C Directory Picker (browse_directory / inspect_directory)"]
    DIRPICK -.->|"Optional Fallback: System Dialog..."| WINCOM["脚本/win_dialog.py (Isolated Win32 COM IFileOpenDialog)"]

    WEBUI -->|"Batch Convert / Export"| EXTRACT
    EXTRACT --> PACK["脚本/topstar1_to_topstar2.py"]
    PACK -->|"Load Templates"| DONOR["donor/ (1234.pak / preview_1234.pak / cover_template.png)"]
    PACK -->|"Repack TS2 AssetBundle"| CHART["脚本/chart_tool.py + unpack_pak.py + extract_bundle.py + 程序/lzma.exe"]

    WEBUI <-->|"Cover Studio / Search / Presets"| COVERHD["脚本/cover_hd.py (15 Sources / Dedup / 4x Upscale / studio_presets)"]
    COVERHD --> COMPOSITE["脚本/make_topstar2_cover.py (2160x464 4x Supersampled -> 540x116)"]
    PACK -->|"Auto-Apply Preset or Online HD Art"| COVERHD
    COMPOSITE -->|"Write preview_*.pak"| CHART
```

---

## 2. Startup & Self-Healing Dependency Flow

1. **`TopStar1 Studio.bat` (GBK + CRLF)**:
   - Detects Python (preferring `py -3` and checking standard install locations); if missing, silently runs `程序/python-3.15.2-amd64.exe` (falling back to `3.14.10`).
   - Tracks dependency readiness via `%LOCALAPPDATA%\TopStar1Studio\deps_ok.txt`:
     - When absent, installs `程序/pycryptodome-*.whl` offline and installs `pillow`, `numpy`, and `pywebview` if missing.
     - When present, skips `pip` checks and launches `pythonw.exe 脚本/topstar_tool.py` via `start ""` so no `cmd.exe` console remains open.
2. **Automatic Recovery (`脚本/topstar_tool.py`)**:
   - Catching `ImportError` during startup deletes `deps_ok.txt` and displays a native dialog instructing the user to double-click `TopStar1 Studio.bat` again to reinstall missing dependencies. Any unexpected exception is written to `脚本/last_error.log`.

---

## 3. Core Pipelines

### 3.1 TopStar 1 v2 `.pak` Extraction (`extract_topstar1_pak.py` + `_reverse/lzo.py`)
- **Header & Keystream**: Reads the 32-bit `seed` at offset `0x20` and generates float-bit keystream words via `cos` (odd seed) or `sin` (even seed) to subtract-decode the 52-byte header and payloads (vectorized automatically with `numpy` when installed).
- **Directory Table & Payloads**: Each entry is fixed at `0x98` bytes. Compressed blocks are decompressed via the pure-Python `_reverse/lzo.py` implementation, and text entries (`.txt`, `.ini`, `.crc`, `.csv`, `.xml`) are decoded through a 256-byte `XOR_TABLE`.
- **Metadata Decoding**: Decodes `info.csv` and official pack metadata across `UTF-16 → UTF-8-SIG → UTF-8 → MBCS/GBK → CP949 → GB18030` to preserve both Chinese and Korean titles/artists cleanly.

### 3.2 TopStar 1 → TopStar 2 Repacking (`topstar1_to_topstar2.py` + `chart_tool.py`)
- **Donor Template Injection**: Rather than synthesizing Unity 4.6 serialized binaries from scratch, the packer clones `donor/1234.pak` and `donor/preview_1234.pak`, unpacks them via `unpack_pak.py` (AES-256-ECB + 425-byte ZipCrypto) and `extract_bundle.py` (UnityWeb LZMA + Serialized Version 9), and injects the converted Song ID, title, artist, charts, full/preview audio, and cover texture.
- **Re-Encoding**: Rebuilds the UnityWeb bundle using `程序/lzma.exe`, wraps it in ZipCrypto ZIP + AES-256-ECB PKCS7 to emit `<SongId>.pak` and `preview_<SongId>.pak`, and copies/renames `<SongId>.avi` and `preview_<SongId>.avi`.
- **Unified Library Scan**: `scan_songs()` merges official `TopStar1\Pack` entries with custom `TopStar1\Addsong` packs (backed by `addsong_meta_cache.json`) and cross-checks `TopStar2\Music` to classify each track as `Missing` or `Exists in TS2`.

### 3.3 4× Supersampled Cover Engine & Preset Persistence (`make_topstar2_cover.py` + `cover_hd.py`)
- **4× Supersampled Rendering**:
  - Composes internally at `2160×464` (4× of the `540×116` target) before Lanczos downsampling.
  - Preserves TopStar 2's translucent dark glass panel (`RGBA [0, 0, 0, 191]`), metallic double-stroke frame, and symmetric right-hand hexagon portrait window (`y ∈ [10, 105]`, `x ∈ [329 + |y - 57.5|, 526 - |y - 57.5|]`), with optional ambient blurred edge fill and vivid magenta-glow neon typography.
- **15-Platform Concurrent Artwork Search & Visual Dedup**:
  - Queries 13 music platforms and 2 web image engines in parallel, ranking results strictly by tier (Song/MV > Album > Artist/Other Albums > Web) and deduplicating perceptually identical images while keeping the highest-resolution copy.
  - Falls back to 4× upscaling when artwork is low-resolution (automatically using `realesrgan-ncnn-vulkan.exe` if available, or the built-in progressive 4× upscaler).
- **Unconverted Cover Presets (`studio_presets`)**:
  - `cover_hd.py` persists rendered PNGs and transform settings (pan, zoom, edge blur, title/artist, artwork source) for unconverted tracks under `cover_hd_cache/studio_presets/`.
  - During batch conversion, `_launch_convert_thread()` checks `load_cover_preset()` and passes the saved `cover_png` directly into the converter so carefully tuned covers are applied automatically.

---

## 4. Desktop UI Architecture & Platform Guardrails

### 4.1 Custom Column Sorting & 1:1 Cover Studio Sync
- **Main Table Sorting**: `scan_songs()` returns tracks sorted by Song ID ascending by default. The frontend supports clicking all 5 columns (`sid`, `title`, `singer`, `source`, `status`) with natural locale-aware `Intl.Collator` sorting (empty cells always placed last) and persists `sort_key` / `sort_dir` in `脚本/ui_config.json`.
- **Workbench Order Alignment**: Opening Cover Studio passes the active sorted `ordered_sids` array into `studio_open()`, which orders all TopStar 1 tracks (both converted and unconverted) identically and appends TS2-only extras at the end so Prev/Next and dropdown navigation match the main list 1:1.

### 4.2 Windows 10 240Hz / 1000Hz Native Dialog Drag Lag Root Cause & Solution
- **Root Cause**: On Windows 10 22H2 paired with 240Hz monitors and 1000Hz polling-rate mice, Windows' native `IFileOpenDialog` (`explorerframe.dll`) exhibits OS-level window dragging lag even after marshaling onto the WinForms STA UI thread (`native.BeginInvoke`) or isolating it inside a separate pure Win32 COM process (`脚本/win_dialog.py`).
- **Architectural Fix**:
  - Primary folder selection uses a lightweight **Style C in-app directory picker modal** (`#modal-dirpicker`) rendered directly inside WebView2 with zero drag lag and ~2 ms directory listing (`browse_directory()`).
  - Quick Access resolves redirected Desktop/Downloads/Documents via `HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders` (`os.path.expandvars`), while `inspect_directory()` displays live `TopStar1` / `TopStar2` detection badges.
  - A **`System Dialog...`** fallback button remains available in the modal footer, cascading through isolated `win_dialog.py` (pure Win32 COM) and STA-marshaled `create_file_dialog`.

### 4.3 Edge-Case Guards
- **Cooperative Task Cancellation**: `_cancel_event` is checked between songs during batch convert, cover rebuild, and export jobs so active writes always finish cleanly with no corrupted `.pak` files.
- **Overwrite Confirmation**: Converting when any checked song already exists in TopStar 2 triggers an explicit overwrite confirmation modal.
- **Batch File Line-Ending Protection**: `.gitattributes` enforces `*.bat -text` and `*.cmd -text` so clones and GitHub ZIP downloads preserve exact GBK + CRLF bytes.

---

## 5. Source Module Index

| Module Path | Responsibility |
| :--- | :--- |
| [TopStar1 Studio.bat](../TopStar1%20Studio.bat) | Launcher, Python/dependency self-check, offline wheel install, and silent `pythonw.exe` startup |
| [脚本/topstar_tool.py](../脚本/topstar_tool.py) | Unified dispatcher (GUI on double-click; extract/pack or Cover Studio on drag-and-drop) |
| [脚本/app_ui.py](../脚本/app_ui.py) | GUI bootstrapper & config persistence (PyWebView primary, Tkinter fallback) |
| [脚本/webui_app.py](../脚本/webui_app.py) | PyWebView backend controller, `js_api`, in-app directory browsing, batch worker, and Cover Studio orchestration |
| [脚本/webui/index.html](../脚本/webui/index.html) | Main library view, Cover Studio darkroom, platform selector, in-app directory picker modal, and log drawer markup |
| [脚本/webui/styles.css](../脚本/webui/styles.css) | Style C Warm Alabaster / Obsidian Studio dual-theme stylesheet |
| [脚本/webui/app.js](../脚本/webui/app.js) | Frontend state, 5-column natural sorting, pan/zoom canvas interactions, in-app picker UI, and live i18n |
| [脚本/win_dialog.py](../脚本/win_dialog.py) | Isolated pure Win32 COM `IFileOpenDialog` fallback helper (PMv2 HiDPI aware) |
| [脚本/extract_topstar1_pak.py](../脚本/extract_topstar1_pak.py) | TopStar 1 v2 `.pak` decryption, table parsing, and extraction |
| [脚本/_reverse/lzo.py](../脚本/_reverse/lzo.py) | Pure-Python LZO block decompressor |
| [脚本/topstar1_to_topstar2.py](../脚本/topstar1_to_topstar2.py) | Core TopStar 1 → TopStar 2 Music repack pipeline |
| [脚本/make_topstar2_cover.py](../脚本/make_topstar2_cover.py) | 4× supersampled 540×116 translucent glass hexagon cover & neon text renderer |
| [脚本/cover_hd.py](../脚本/cover_hd.py) | 15-platform concurrent artwork search, relevance ranking, visual dedup, 4× upscaling, and cover presets |
| [脚本/cover_editor.py](../脚本/cover_editor.py) | Cover source locator and Tkinter fallback editor |
| [脚本/chart_tool.py](../脚本/chart_tool.py) | TopStar 2 `.pak` / AssetBundle low-level read-write engine |
| [脚本/unpack_pak.py](../脚本/unpack_pak.py) | TopStar 2 `.pak` AES-256-ECB + 425-byte ZipCrypto codec |
| [脚本/extract_bundle.py](../脚本/extract_bundle.py) | Unity 4.6 UnityWeb AssetBundle LZMA decompressor & serialized object parser |
| [脚本/i18n.py](../脚本/i18n.py) | Global bilingual Chinese/English translation dictionary |
