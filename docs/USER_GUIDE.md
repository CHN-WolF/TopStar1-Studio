[中文](使用教程.md) | **English** · [← Back to README](README_EN.md)

# TopStar1 Studio User Guide

This guide is written for **TopStar players and song-library curators**, covering first launch and silent startup, main-window batch workflows, the 15-platform HD Cover Studio, drag-and-drop shortcuts, installing converted tracks into TopStar 2, and troubleshooting.

> Keep the entire tool directory together. Do not separate or rename `donor`, `程序`, or `脚本`.

---

## 1. First Launch & Silent Startup

### 1. Automatic Bootstrap & Silent Launch
1. Double-click `TopStar1 Studio.bat` in the repository root.
2. On a fresh machine, the launcher automatically installs Python from `程序\` (preferring 3.15, falling back to 3.14), installs `pycryptodome` offline from `程序\` first, and installs `pillow`, `numpy`, and `pywebview` online if missing.
3. Once verified, it writes a dependency stamp to `%LOCALAPPDATA%\TopStar1Studio\deps_ok.txt`; subsequent launches start silently via `pythonw.exe` with **no lingering `cmd.exe` console**.
4. Detailed batch progress and messages appear in the collapsible **Log** (**Activity Log**) drawer at the bottom-right corner, with 1-click **Copy** and **Clear**.

### 2. Language, Theme & Config Persistence
- Use the top-right titlebar controls to switch **`中文 / EN`** and **Light / Dark** themes live.
- Language, theme, game directory paths, column sort preferences, HD cover toggles, and enabled search platforms persist automatically in `脚本\ui_config.json` (and sync paths/options to `脚本\tool_config.json` for CLI and drag-and-drop callers).

---

## 2. Main Window & Batch Workflows

### 1. Zero-Lag Built-in Directory Picker & Game Detection
- **Pain Point**: On Windows 10 systems with high-refresh-rate displays and high-polling-rate mice, native Windows folder dialogs suffer from noticeable window drag lag.
- **How It Works**: Clicking **Browse...** opens the built-in zero-lag directory picker featuring Quick Access, drives, an editable path bar, clickable breadcrumbs, and live `TopStar 1` / `TopStar 2` detection badges (you can also drop your game folders directly onto the main window to apply them automatically).
- **Fallback**: Click **System Dialog...** in the bottom-left corner of the picker modal whenever you prefer the native Windows folder dialog in an isolated process.
- Select your **TopStar 1 Dir** (`Pack` and `Addsong`) and **TopStar 2 Dir** (`Music`); both paths are remembered automatically.

### 2. Custom Column Sorting, Filtering & Selection
- **Custom Column Sorting**: Defaults to **Song ID ascending**. Click any column header (`Song ID`, `Title`, `Artist`, `Source`, `Status`) to toggle ascending or descending order (saved automatically).
- **Safe Selection & Quick Filters**: Scanned tracks start unchecked to prevent accidental overwrites. Filter in real time by ID / Title / Artist, or use quick-select pills (**Select Missing**, **Select Existing**, **Select All**, **Clear All**), `Shift+Click` range selection, and keyboard navigation (`Up` / `Down` / `Space` / `Enter`).
- **Quick Entry to Cover Studio**: Hover any row and click **Edit Cover**, or double-click any row (works for both **Unconverted** and **In TopStar 2** tracks) to open Cover Studio directly on that song.

### 3. Batch Actions, HD Cover Options & Safe Cancel
- **`Convert to TopStar 2 Music`**: Converts checked Official Pack or Addsong tracks directly into TopStar 2's `Music` folder (prompts before overwriting existing songs).
- **`Rebuild Selected Covers`**: Re-renders and writes `preview_*.pak` covers for existing TopStar 2 tracks without repacking charts or videos.
- **`Export TopStar 1 Songs`**: Exports checked Official Pack tracks into standalone TopStar 1 folders with `info.csv` under `topstar1_songs\`.
- **`Stop`**: Clicking the red Stop button mid-batch waits for the active song to finish writing cleanly before stopping the remaining queue and refreshing status—never corrupting a `.pak`.
- **HD Cover Options**:
  - **Online HD Covers**: Pulls official HD artwork from enabled sources automatically during conversion or cover rebuilds.
  - **4x Upscale**: Automatically upscales low-resolution eyecatches 4× when no online HD art is found (built-in progressive 4× engine; switches automatically to GPU `realesrgan-ncnn-vulkan.exe` when present in `程序\` or on `PATH`).
  - **Sources (15/15)**: Toggle individual sources or apply presets (**Select All**, **Music Platforms Only**, **K-Pop Focus**, **C-Pop Focus**, **Clear All**).

---

## 3. HD Cover Studio (Darkroom Preview)

Click **`Cover Preview...`** or double-click any track in the main list to open Cover Studio.

### 1. Synced Navigation & WYSIWYG Framing
- **Synced Ordering & Shortcuts**: Cover Studio mirrors the exact active sort order of the main list (unconverted tracks are tagged `(Unconverted)`). Navigate with **Prev / Next**, the song dropdown, or **`PageUp / PageDown`**; press **`Esc`** or click **Back to Library** to return (prompts if unsaved changes exist).
- **Interactive Framing**:
  - **Drag** on the preview stage to pan and **scroll** to zoom, or fine-tune using the **Offset X**, **Offset Y**, and **Zoom** sliders (**double-click** any slider or value pill to reset, or click **Reset Position / Zoom**).
  - **Edge Blur Fill**: Softly fills exposed hexagon borders with a blurred backdrop when zooming out to frame group portraits cleanly without harsh black bars.
  - **2x Preview**: Renders directly from the 4× supersampled HD pipeline for crisp HiDPI inspection; turn off to preview exact 1:1 `540×116` game texture dimensions.

### 2. 15-Platform HD Search, Candidate Gallery & Clipboard Paste
- **`Fetch HD Art`**: Concurrently queries **13 authoritative music platforms** (Apple Music/iTunes, YouTube Music, Naver VIBE, Melon, Genie, QQ Music, NetEase Cloud Music, KuGou Music, KuWo Music, Deezer, Genius, YouTube Official MV, MusicBrainz) plus **2 web image engines** (Bing Images, 360 Images), ranked by relevance (Single/MV > Album > Artist/Alt > Other Album > Web Search) with visual deduplication keeping the highest-resolution copy.
- **`Next Art` / `All Results`**: Step through candidates or open the multi-column candidate gallery (per-platform filter tabs, active badge, and original resolution overlays); click any thumbnail to apply immediately.
- **Browser Search + Clipboard Paste**: Click **Google Images** or **Baidu Images**, right-click **Copy Image** in your browser, and press **`Ctrl+V`** (or click **Paste Image (Ctrl+V)**) in Cover Studio.
- **Upscale, Restore & Local Art**: Click **`4x AI Upscale`**, **`Original Art`** (restores the original TopStar 1 eyecatch), or **`Local Image...`** (you can also drag PNG / JPG / BMP / WebP files directly onto the Cover Studio window).

### 3. 4× Supersampled Export & Unconverted Cover Presets
- **Existing TopStar 2 tracks**: Click **`Save & Write to PAK`** (`Ctrl+S`) to composite a 4× supersampled (`2160×464 → 540×116`) translucent glass cover using [cover_template.png](../donor/cover_template.png), writing `preview_<song_id>.pak` and exporting `<song_id>_cover.png`.
- **Unconverted tracks**: The button automatically becomes **`Save Cover Preset`** (`Ctrl+S`), saving your rendered HD artwork and framing into `cover_hd_cache\studio_presets\`; when you later run **Convert to TopStar 2 Music**, the saved preset is applied automatically.

---

## 4. Drag-and-Drop Mode

Drag files or folders directly onto `TopStar1 Studio.bat` without opening the main window first:

1. **One-Step Convert**: Drop a `.pak`, `TopStar1\Addsong`, `TopStar1\Pack`, or extracted folder to unpack (preserving intermediates in `topstar1_extracted\`) and pack output into `TopStar2_Music\`. Non-song archives (such as `Copyright.pak`) are unpacked only.
2. **Direct to Cover Studio**: Drop `TopStar2\Music` or a single TopStar 2 song folder (containing `preview_*.pak`) to launch Cover Studio silently via `pythonw.exe`.

---

## 5. Output Layout & Installing Into TopStar 2

Conversions started from the GUI write directly into `<GameRoot>\TopStar2\Music\<song_id>\`. For drag-and-drop outputs placed under `TopStar2_Music\`, copy the generated `<song_id>` folders into your game's `TopStar2\Music\` folder.

Keep all four files for each converted song:

```text
<GameRoot>\TopStar2\Music\<song_id>\
  <song_id>.pak
  preview_<song_id>.pak
  <song_id>.avi
  preview_<song_id>.avi
```

After copying or overwriting songs, **fully exit and restart TopStar 2** so the game loads the newly added tracks and HD covers.

---

## 6. FAQ & Troubleshooting

### 1. Window does not open after double-clicking `TopStar1 Studio.bat`?
- **Root Cause**: Typically caused by a manually removed dependency, a stale dependency stamp, or a startup exception.
- **Solution**: Inspect `脚本\last_error.log` for details. If a required package is missing, the launcher clears `%LOCALAPPDATA%\TopStar1Studio\deps_ok.txt` automatically—double-click `TopStar1 Studio.bat` once more to reinstall missing dependencies.

### 2. First launch reports `Python install failed` or `pip install failed`?
- **Root Cause**: `Python install failed` occurs if the installer window was closed early or the Python installer inside `程序\` is incomplete; `pip install failed` occurs because `pillow`, `numpy`, and `pywebview` require internet access on first run (only `pycryptodome` ships as an offline wheel).
- **Solution**: Keep the `程序\` folder intact, ensure an active internet connection on first run, and relaunch `TopStar1 Studio.bat`.

### 3. Errors reporting `donor pak missing` or `Pack script not found`?
- **Root Cause**: The `donor/`, `程序/`, or `脚本/` directories were moved, separated, or renamed relative to `TopStar1 Studio.bat`.
- **Solution**: Restore the original directory structure so `donor/`, `程序/`, and `脚本/` sit directly beside `TopStar1 Studio.bat`.

### 4. Need the native Windows folder dialog or bypassing dialog drag lag?
- **Root Cause**: On Windows 10 with high-refresh-rate displays and high-polling-rate mice, native Windows folder dialogs suffer from window drag lag, so this tool defaults to its zero-lag in-app directory picker.
- **Solution**: Use the built-in picker (or drop folders directly onto the main window) for smooth navigation, or click **System Dialog...** in the bottom-left corner of the picker modal to open the native Win32 dialog.

### 5. Few online cover results or want to use a specific image?
- **Root Cause**: Obscure releases, metadata spelling variations, or disabled search platforms can limit automatic online matches.
- **Solution**: Open **Sources** to enable more music platforms or web engines, or launch **Google Images / Baidu Images** inside Cover Studio, copy your chosen image, and press **`Ctrl+V`** (or drag any local image onto the stage).

### 6. Will clicking `Stop` mid-batch corrupt the active `.pak` file?
- **Root Cause & How It Works**: Batch execution checks the cancellation signal strictly between songs rather than terminating mid-write.
- **Outcome**: Clicking **Stop** allows the current song to finish writing completely before halting the remaining queue and refreshing the list, guaranteeing no corrupted `.pak` files are left behind.
