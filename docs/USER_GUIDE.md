[中文](使用教程.md) | **English** · [← Back to README](README_EN.md)

# TopStar1 Studio User Guide

> Keep the entire tool directory together. Do not separate or rename `donor`, `程序`, or `脚本`.

---

## 1. First Launch & Silent Startup

1. Double-click **`TopStar1 Studio.bat`**.
2. On a fresh PC, the launcher automatically installs Python from `程序\` (preferring 3.15, falling back to 3.14), installs `pycryptodome` offline from `程序\`, and installs `pillow`, `numpy`, and `pywebview` if missing.
3. Once ready, subsequent launches start silently via `pythonw.exe` with **no lingering `cmd.exe` console**. Click **Run Log** in the bottom-right corner whenever you want to inspect, copy, or clear detailed logs.
4. Use the top-right titlebar pills to hot-switch **`中文 / EN`** and **Light / Dark** themes anytime; preferences and paths are saved automatically to `脚本/ui_config.json`.

---

## 2. Main Window & Batch Workflows

### 1. Select Game Directories
- Click **Browse...** to open the built-in zero-lag directory picker (with Quick Access, drives, editable path bar, clickable breadcrumbs, and live `TopStar1` / `TopStar2` detection badges; click **System Dialog...** in the bottom-left corner if you ever prefer the native Windows dialog).
- Select your **TopStar 1 Dir** (`Pack` and `Addsong`) and **TopStar 2 Dir** (`Music`). Paths are remembered automatically.

### 2. Sort, Filter & Select Songs
- **Custom Column Sorting**: Defaults to **Song ID ascending**. Click any column header (`Song ID`, `Title`, `Artist`, `Source`, `Status`) to toggle ascending or descending order (persisted automatically).
- **Safe Selection Defaults**: Scanned tracks start unchecked. Filter in real time by ID / title / artist, or use quick-select pills (**Select Missing**, **Select Existing**, **Select All**, **Clear All**). Supports `Shift+Click` range selection and keyboard navigation (`Up` / `Down` / `Space` / `Enter`).
- **Quick Entry to Cover Studio**: Hover any row and click **Edit Cover**, or double-click any row (including **unconverted** and existing TopStar 2 songs) to open Cover Studio directly on that track.

### 3. Batch Actions & HD Cover Options
- **`Convert to TopStar 2 Music`**: Converts checked songs directly into TopStar 2's `Music` folder (prompts before overwriting existing songs).
- **`Rebuild Selected Covers`**: Re-renders and writes `preview_*.pak` covers for existing TopStar 2 songs without repacking charts or videos.
- **`Export TopStar 1 Songs`**: Exports checked official `Pack` tracks into standalone TopStar 1 folders with `info.csv` under `topstar1_songs\`.
- **`Stop` (shown while running)**: Halts cleanly after the active track finishes writing—never leaving half-written `.pak` files—and refreshes the song list automatically.
- **HD Cover Toggles**:
  - **Fetch Online HD Covers**: Automatically pulls official HD artwork from enabled sources.
  - **4x AI Upscale Fallback**: Upscales low-resolution eyecatches 4× when no online HD art is found (built-in progressive 4× engine; automatically uses GPU `realesrgan-ncnn-vulkan.exe` if present).
  - **Sources (15/15)**: Toggle individual sources or apply presets (**Select All**, **Music Platforms Only**, **K-Pop Focus**, **C-Pop Focus**, **Clear All**).

---

## 3. HD Cover Studio (Darkroom Preview)

Click **`Cover Preview...`** or double-click any track to launch Cover Studio:

- **Synced Navigation**: Cover Studio follows the exact active main-list sort order (unconverted tracks are tagged `(Unconverted)`). Use **Prev / Next**, the dropdown, or **`PageUp / PageDown`**; press **`Esc`** or click **Back to Library** to return.
- **WYSIWYG Adjustments**:
  - **Drag** on the darkroom stage to pan and **scroll** to zoom, or fine-tune with sliders (**double-click** any slider or readout pill to reset).
  - **Edge Blur Fill**: Softly fills exposed hexagon borders with a blurred backdrop when zooming out to frame group portraits without harsh black bars.
  - **2x Preview**: Renders directly from the 4× supersampled HD pipeline for razor-sharp HiDPI inspection; turn off to check the exact 1:1 `540×116` texture size.
- **Online HD Search, Candidate Gallery & Local Images**:
  - **Fetch HD Art**: Concurrently queries 13 music platforms (Apple Music/iTunes, YouTube Music, Naver VIBE, Melon, Genie, QQ Music, NetEase Cloud Music, KuGou, KuWo, Deezer, Genius, YouTube Official MV, MusicBrainz) plus 2 web engines (Bing, 360), ranked strictly by relevance (Song/MV > Album > Artist/Other Albums > Web) with visual deduplication keeping the highest-resolution copy.
  - **Next Art / All Results**: Cycle candidates or open the adaptive multi-column candidate gallery (per-platform filter tabs, active & resolution overlay badges); click any thumbnail to apply immediately.
  - **Browser Search + Clipboard Paste**: Open **Google Images** or **Baidu Images**, right-click **Copy Image**, and press **`Ctrl+V`** (or click **Paste Image**) in Cover Studio.
  - **4x AI Upscale / Original Art / Local Image...**: Upscale active artwork 4×, restore the original TopStar 1 eyecatch, or import any local image (drag-and-drop onto the window also works).
- **Save to PAK / Save Cover Preset**:
  - **Existing TopStar 2 tracks**: Click **`Save & Write to PAK`** to render a 4× supersampled (`2160×464 → 540×116`) translucent glass cover and write `preview_<song_id>.pak` + `<song_id>_cover.png`.
  - **Unconverted tracks**: The button switches to **`Save Cover Preset`**, persisting the rendered HD cover and framing so it is applied automatically when converting to TopStar 2.

---

## 4. Drag-and-Drop Mode

Drag files or folders directly onto **`TopStar1 Studio.bat`** without opening the main window first:

1. **One-Step Convert**: Drop a `.pak`, `TopStar1\Addsong`, `TopStar1\Pack`, or extracted folder to unpack (keeping `topstar1_extracted\`) and pack into `TopStar2_Music\`. Non-song packs (e.g., `Copyright.pak`) are unpacked only.
2. **Direct to Cover Studio**: Drop `TopStar2\Music` or a single TopStar 2 song folder (containing `preview_*.pak`) to launch Cover Studio silently.

---

## 5. Output Layout & Installing Into TopStar 2

GUI conversions write straight into `<GameRoot>\TopStar2\Music\<song_id>\`. For drag-and-drop outputs under `TopStar2_Music\`, copy the generated `<song_id>` folders into `TopStar2\Music\`.

Keep all four files per song:

```text
<GameRoot>\TopStar2\Music\<song_id>\
  <song_id>.pak
  preview_<song_id>.pak
  <song_id>.avi
  preview_<song_id>.avi
```

Fully exit and restart **TopStar 2** to load newly added songs and covers.

---

## 6. FAQ & Troubleshooting

1. **Window does not open after double-clicking `TopStar1 Studio.bat`**: Check `脚本\last_error.log`. If a package was removed, the launcher resets its dependency stamp automatically—double-click `TopStar1 Studio.bat` again to reinstall.
2. **`Python install failed`**: The installer window was closed early or is missing from `程序\`. Restore the complete folder and retry.
3. **`pip install failed`**: Internet access is needed on first run for `pillow`, `numpy`, and `pywebview`. Connect to the internet and relaunch `TopStar1 Studio.bat`.
4. **`donor pak missing` or script not found**: Keep `donor/`, `程序/`, and `脚本/` intact beside `TopStar1 Studio.bat`.
5. **Prefer the classic Windows folder dialog**: Click **`System Dialog...`** in the bottom-left corner of the built-in folder picker modal to invoke the isolated Win32 COM fallback dialog.
6. **Few online cover results or want a specific image**: Enable more platforms in **Sources**, or use **Google Images / Baidu Images** inside Cover Studio and paste any copied image via `Ctrl+V`.
