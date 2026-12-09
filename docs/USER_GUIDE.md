[中文](使用说明.md) | **English** · [← Back to README](README_EN.md)

# TopStar1 Studio

**TopStar1 Studio** converts official `TopStar1` packs and custom `Addsong` packs into `TopStar2` `Music` song folders, featuring a modern dual-theme desktop app and an HD Cover Studio workbench.

> Keep the entire tool directory together. Do not separate or rename `程序`, `脚本`, or `donor`.

---

## 1. Recommended Workflow: Double-Click `TopStar1 Studio.bat`

### First Launch & Silent Startup
- Double-click **`TopStar1 Studio.bat`**.
- On a fresh PC, the launcher automatically installs Python from `程序\` (preferring 3.15, falling back to 3.14), installs `pycryptodome` offline from `程序\`, and installs `pillow`, `numpy`, and `pywebview` if missing.
- Once dependencies are ready, subsequent launches start **TopStar1 Studio** silently via `pythonw.exe` with **no lingering `cmd.exe` console window**. Conversion logs are routed into the app's built-in **Show Detailed Log** drawer instead of `cmd.exe`.
- Powered by Windows **Edge WebView2**; use the top-right titlebar pills to hot-switch **`中文 / EN`** and **Light / Dark** themes anytime. Preferences and paths are saved in `脚本/ui_config.json`.

### Three Steps in the Main Window
1. **Select Directories**: Click **Browse...** to open the built-in zero-lag directory picker modal (with Quick Access, drives, editable path bar, clickable breadcrumbs, auto-detection badges for TopStar 1 / TopStar 2, and a **System Dialog...** fallback button) and choose your **TopStar 1 Dir** (`Pack` and `Addsong`) and **TopStar 2 Dir** (`Music`). Paths are remembered automatically.
2. **Sort, Filter & Select Songs**:
   - The list defaults to **Song ID ascending**; click any column header (`Song ID`, `Title`, `Artist`, `Source`, `Status`) to toggle ascending or descending order (persisted automatically).
   - All scanned songs start **unchecked** to avoid accidental overwrites.
   - Use the search box or quick-select pills (**Select Missing**, **Select Existing**, **Select All**, **Clear All**).
   - Double-click any song (including **unconverted** and existing TopStar 2 tracks) to open it directly in Cover Studio.
3. **Run Batch Actions**:
   - **`Convert to TopStar 2 Music`**: Converts checked songs straight into TopStar 2's `Music` folder (prompts before overwriting existing songs).
   - **`Rebuild Selected Covers`**: Re-renders and writes `preview_*.pak` covers for existing TopStar 2 songs without repacking charts or videos.
   - **`Export TopStar 1 Songs`**: Exports checked official `Pack` tracks into standalone TopStar 1 song folders with `info.csv` under `topstar1_songs\`.
   - **`Stop` (shown while running)**: Click the red **Stop** button at any time during a batch job to halt cleanly after the current song finishes—no partially written `.pak` files, and the song list automatically refreshes with completed tracks.
   - **HD Cover Options**:
     - **Fetch Online HD Covers (Official Artwork First)**: Automatically pulls official HD artwork from enabled sources.
     - **Auto 4x AI Upscale Fallback**: Upscales low-resolution eyecatches 4x when no online HD cover is found (built-in progressive 4x engine; automatically uses GPU `realesrgan-ncnn-vulkan.exe` if placed in `程序\` or on PATH).
     - **Sources (15/15)...**: Toggle individual platforms or apply presets (**Select All**, **Music Platforms Only**, **K-Pop Focus**, **C-Pop Focus**, **Clear All**).

---

## 2. HD Cover Studio (Darkroom Preview)

Click **`Cover Preview...`** in the main window (or drag a TopStar 2 `Music` / single song folder onto `TopStar1 Studio.bat`) to launch Cover Studio:

- **Navigation**: Cover Studio follows the exact active sort order from the main song list (unconverted tracks are tagged `(Unconverted)`). Use **Prev / Next**, the song dropdown, or **`PageUp / PageDown`** keys. Press **`Esc`** or click **Back to Library** to return.
- **WYSIWYG Adjustments**:
  - **Drag** directly on the darkroom stage to pan the image and **scroll** to zoom, or fine-tune with the three sliders (**double-click** any slider or readout pill to reset).
  - **Edge Blur Fill**: Softly fills exposed hexagon borders with a blurred ambient backdrop when zooming out to show all group members.
  - **2x Preview**: Renders directly from the 4x supersampled HD pipeline (`2160×464` settled output for razor-sharp HiDPI display). Toggle it off to inspect the exact 1:1 `540×116` in-game texture size.
- **Online HD Artwork & Local Images**:
  - **Fetch HD Art**: Searches all enabled platforms concurrently across 13 authoritative music platforms (Apple Music/iTunes, YouTube Music, Naver VIBE, Melon, Genie, QQ Music, NetEase Cloud Music, KuGou, KuWo, Deezer, Genius, YouTube Official MV, MusicBrainz) and 2 web image engines (Bing, 360), ranked strictly by relevance (Song/MV > Album > Artist/Other Albums > Web) with visual deduplication that automatically keeps the highest-resolution version of identical artwork.
  - **Next Art / All Results**: Cycle through unique covers or open the 4-column candidate gallery with instant per-platform filter tabs.
  - **Google / Baidu Images + Clipboard Paste**: Open a pre-filled browser search, right-click **Copy Image**, and press **`Ctrl+V`** (or click **Paste Image**) in Cover Studio.
  - **4x AI Upscale / Original Art / Local Image...**: Upscale the active artwork 4x, restore the original TopStar 1 eyecatch, or pick any local image via the native Windows file dialog.
- **Save to PAK / Save Cover Preset**:
  - For **existing TopStar 2** tracks: Click **`Save & Write to PAK`** to render a 4× supersampled (`2160×464 -> 540×116`) cover with TopStar 2's translucent glass panel and crisp neon typography, updating `preview_<song_id>.pak` and `<song_id>_cover.png`.
  - For **unconverted** tracks: The button switches to **`Save Cover Preset`**, persisting the rendered HD cover and framing parameters so they are automatically applied when you convert the song to TopStar 2.

---

## 3. Drag-and-Drop Shortcuts

You can also drag files or folders directly onto **`TopStar1 Studio.bat`** without opening the main window first:

1. **One-Step Convert**: Drop a `.pak`, `TopStar1\Addsong`, `TopStar1\Pack`, or extracted folder to extract (keeping `topstar1_extracted\`) and pack into `TopStar2_Music\`. Non-song archives (such as `Copyright.pak`) are unpacked only and skipped during packing.
2. **Direct to Cover Studio**: Drop a TopStar 2 `Music` folder or single song folder (containing `preview_*.pak`) to silently open Cover Studio directly.

---

## 4. Output Layout & Installing Into TopStar 2

When converting from the GUI, outputs are written directly into `<GameRoot>\TopStar2\Music\<song_id>\`. If using drag-and-drop, copy the generated `<song_id>` folders from `TopStar2_Music\` into `TopStar2\Music\`.

Each song folder contains four required files:

```text
<GameRoot>\TopStar2\Music\<song_id>\
  <song_id>.pak
  preview_<song_id>.pak
  <song_id>.avi
  preview_<song_id>.avi
```

Fully exit and restart TopStar 2 to load newly added songs and updated covers.

---

## 5. Troubleshooting

1. **Window does not open after double-clicking `TopStar1 Studio.bat`**: Check `脚本\last_error.log` for details. If a dependency was removed, the launcher resets its cache automatically—double-click `TopStar1 Studio.bat` once more to reinstall missing packages.
2. **`Python install failed`**: The Python installer window was closed early or is missing from `程序\`. Restore the complete folder and retry.
3. **`pip install failed`**: Internet access is required on first run for `pillow`, `numpy`, and `pywebview`. Connect to the internet and relaunch `TopStar1 Studio.bat`.
4. **`donor pak missing` or script not found**: Keep `donor`, `程序`, and `脚本` intact beside `TopStar1 Studio.bat`.
5. **Want detailed conversion logs**: Toggle **Show Detailed Log** in the bottom-right corner of the main window to expand the built-in log drawer (with Copy & Clear buttons)—no `cmd.exe` console needed.
6. **Want higher-res or alternate artwork**: Enable more platforms in **Sources**, or use **Google Images / Baidu Images** inside Cover Studio and paste any copied image with `Ctrl+V`.
