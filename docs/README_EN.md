[中文](README.md) | **English** · [User Guide](USER_GUIDE.md)

# TopStar1 Studio (`TopStar1-Studio`)

![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.14%20%2F%203.15-3776AB?style=flat-square)
![UI](https://img.shields.io/badge/UI-PyWebView%20(WebView2)-1E88E5?style=flat-square)
![Game](https://img.shields.io/badge/Game-TopStar1%20%E2%86%92%20TopStar2-9C27B0?style=flat-square)

**TopStar1 Studio** is a Windows desktop converter and HD cover workbench that unpacks official `TopStar1` packs (`Pack`) and custom songs (`Addsong`) into ready-to-play `TopStar2` `Music` song folders (`.pak` + `.avi`).

Double-click [`TopStar1 Studio.bat`](../TopStar1%20Studio.bat) to launch the desktop app silently via `pythonw.exe`, or drag archives / song folders onto the launcher for one-step conversion or direct Cover Studio editing.

## Documentation

| Guide | Audience | Overview |
| :--- | :--- | :--- |
| [README_EN.md](README_EN.md) (this file) | All Users | Project overview, key features, requirements, 3-step quick start, layout, and CLI |
| [USER_GUIDE.md](USER_GUIDE.md) | Desktop Users | First launch setup, full UI walkthrough, Cover Studio & presets, drag-and-drop, and troubleshooting |
| [中文文档](README.md) | 中文用户 | 中文项目首页与完整使用教程 |

---

## Key Features

- **Modern Silent Dual-Theme Desktop UI**: Powered by PyWebView (Edge WebView2) with no lingering `cmd.exe` console; instant live **`中文 / EN`** and **Light / Dark** switching with an in-app collapsible log drawer.
- **Zero-Lag Built-in Directory Picker**: In-app Style C folder picker modal (Quick Access, drives, breadcrumbs, live TopStar1/TopStar2 detection) that bypasses Windows 10 high-refresh / 1000Hz mouse Explorer dialog drag lag while keeping a `System Dialog...` fallback.
- **Custom Column Sorting & 1:1 Studio Sync**: Defaults to Song ID ascending, supports clicking any of the 5 columns to sort (persisted), and mirrors the exact active order into Cover Studio.
- **Unconverted Cover Preview & Presets**: Preview and fine-tune both unconverted TopStar 1 songs and existing TopStar 2 songs; unconverted presets are applied automatically during conversion.
- **15-Platform HD Artwork Search & 4× Supersampling**: Concurrently queries 13 music platforms + 2 web engines with visual deduplication, 4× AI upscaling, and `2160×464 → 540×116` translucent glass cover compositing.
- **Safe Batch Jobs & Live Cancel**: Batch convert, rebuild covers only, or export standalone TopStar 1 folders; click **Stop** anytime to halt cleanly after the active track completes.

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

1. Keep the entire `TopStar1 Studio` folder intact (`donor/`, `程序/`, `脚本/`) and double-click **`TopStar1 Studio.bat`**.
2. Select your **TopStar 1 Dir** and **TopStar 2 Dir**, check the songs you want, and click **`Convert to TopStar 2 Music`**.
3. Fully restart TopStar 2 to load the newly converted songs and covers.

> For detailed UI controls, Cover Studio darkroom & presets, drag-and-drop workflows, and troubleshooting, read **[USER_GUIDE.md](USER_GUIDE.md)**.

---

## Directory Layout

```text
TopStar1 Studio/
├─ TopStar1 Studio.bat               # Unified launcher: double-click for GUI; drop to convert or open Cover Studio
├─ .gitattributes                    # Enforces verbatim CRLF bytes for *.bat / *.cmd
├─ .gitignore                        # Ignores caches, extracted scratch folders, and local configs
├─ docs/                             # Bilingual documentation (zero .md files in repo root)
│  ├─ README.md                      # Chinese portal README
│  ├─ README_EN.md                   # English portal README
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
