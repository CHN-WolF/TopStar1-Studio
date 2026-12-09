#!/usr/bin/env python3
"""PyWebView (Edge WebView2) desktop studio for TopStar1 -> TopStar2 conversion."""
from __future__ import annotations

import base64
import ctypes
from io import BytesIO
import json
import sys
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
TOOL_ROOT = SCRIPT_DIR.parent
WEBUI_DIR = SCRIPT_DIR / "webui"
UI_CONFIG_PATH = SCRIPT_DIR / "ui_config.json"
LEGACY_CONFIG_PATH = SCRIPT_DIR / "tool_config.json"
ADDSONG_CACHE_PATH = SCRIPT_DIR / "addsong_meta_cache.json"

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import chart_tool as ct  # noqa: E402
import cover_editor as ce  # noqa: E402
import cover_hd  # noqa: E402
import extract_topstar1_pak as ts1pak  # noqa: E402
from make_topstar2_cover import CoverComposer  # noqa: E402
import topstar1_to_topstar2 as ts2  # noqa: E402


# ---- High-DPI & Config Persistence -----------------------------------------

def _enable_windows_dpi_awareness() -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # Per-Monitor DPI Aware
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _apply_windows_dwm_style(window, dark: bool) -> None:
    """Apply subtle Windows 11 rounded corners and sync native surface color with Style C theme."""
    if sys.platform != "win32" or window is None:
        return
    native = getattr(window, "native", None)
    if native is None:
        return
    try:
        from ctypes import wintypes

        hwnd = int(native.Handle.ToInt64())
        dwm = ctypes.windll.dwmapi.DwmSetWindowAttribute
        dwm.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        # DWMWA_USE_IMMERSIVE_DARK_MODE (20) & DWMWA_WINDOW_CORNER_PREFERENCE (33 = DWMWCP_ROUND = 2)
        dark_val = ctypes.c_int(1 if dark else 0)
        round_val = ctypes.c_int(2)
        dwm(hwnd, 20, ctypes.byref(dark_val), 4)
        dwm(hwnd, 33, ctypes.byref(round_val), 4)
    except Exception:
        pass
    try:
        from System import Func, Object
        from System.Drawing import ColorTranslator

        bg_hex = "#0E0F11" if dark else "#F2F2EE"

        def _set_bg():
            native.BackColor = ColorTranslator.FromHtml(bg_hex)
            if hasattr(native, "browser") and getattr(native.browser, "webview", None) is not None:
                native.browser.webview.DefaultBackgroundColor = ColorTranslator.FromHtml(bg_hex)
            return None

        if getattr(native, "InvokeRequired", False):
            native.Invoke(Func[Object](_set_bg))
        else:
            _set_bg()
    except Exception:
        pass


def load_ui_config() -> dict:
    """Load ui_config.json, migrating legacy tool_config.json on first launch."""
    defaults = {
        "theme": "light",
        "lang": "zh",
        "t1_root": "",
        "t2_root": "",
        "use_online_hd": True,
        "use_upscale_4x": True,
        "enabled_platforms": list(cover_hd.ALL_PLATFORM_IDS),
    }
    merged = dict(defaults)
    for path in (LEGACY_CONFIG_PATH, UI_CONFIG_PATH):
        if path.is_file():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    merged.update(raw)
            except Exception:
                pass
    # Keep only valid platform IDs
    raw_plats = merged.get("enabled_platforms")
    if isinstance(raw_plats, list):
        valid = [str(p) for p in raw_plats if str(p) in cover_hd.PLATFORM_LABELS]
        merged["enabled_platforms"] = valid
    else:
        merged["enabled_platforms"] = list(cover_hd.ALL_PLATFORM_IDS)
    if merged.get("theme") not in ("light", "dark"):
        merged["theme"] = "light"
    if merged.get("lang") not in ("zh", "en"):
        merged["lang"] = "zh"
    return merged


def save_ui_config(patch: dict) -> dict:
    cfg = load_ui_config()
    cfg.update(patch)
    UI_CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    # Keep legacy tool_config.json paths synced for CLI/drag-and-drop callers
    if LEGACY_CONFIG_PATH.is_file() or any(k in patch for k in ("t1_root", "t2_root")):
        leg: dict = {}
        if LEGACY_CONFIG_PATH.is_file():
            try:
                leg = json.loads(LEGACY_CONFIG_PATH.read_text(encoding="utf-8"))
            except Exception:
                leg = {}
        for k in ("t1_root", "t2_root", "use_online_hd", "use_upscale_4x", "enabled_platforms"):
            if k in cfg:
                leg[k] = cfg[k]
        LEGACY_CONFIG_PATH.write_text(json.dumps(leg, ensure_ascii=False, indent=2), encoding="utf-8")
    return cfg


# ---- Directory Resolution & Song Scanning ----------------------------------

def resolve_t1_subdirs(t1_root: Path | None) -> tuple[Path | None, Path | None]:
    if t1_root is None or not t1_root.is_dir():
        return None, None
    t1_root = t1_root.resolve()
    pack_dir: Path | None = None
    addsong_dir: Path | None = None

    if ts2.is_official_pack_dir(t1_root):
        pack_dir = t1_root
    else:
        for name in ("Pack", "pack"):
            cand = t1_root / name
            if ts2.is_official_pack_dir(cand):
                pack_dir = cand
                break

    if not ts2.is_official_pack_dir(t1_root) and any(t1_root.glob("*.pak")):
        addsong_dir = t1_root
    else:
        for name in ("Addsong", "addsong"):
            cand = t1_root / name
            if cand.is_dir() and any(cand.glob("*.pak")):
                addsong_dir = cand
                break
    return pack_dir, addsong_dir


def resolve_t2_music_dir(t2_root: Path | None) -> Path | None:
    if t2_root is None or not t2_root.is_dir():
        return None
    t2_root = t2_root.resolve()
    if t2_root.name.lower() == "music":
        return t2_root
    for name in ("Music", "music"):
        cand = t2_root / name
        if cand.is_dir():
            return cand
    for child in t2_root.iterdir():
        if child.is_dir() and any(child.glob("preview_*.pak")):
            return t2_root
    return None


_ADDSONG_CACHE_VERSION = 1


def _load_addsong_meta_cache() -> dict:
    if not ADDSONG_CACHE_PATH.is_file():
        return {}
    try:
        data = json.loads(ADDSONG_CACHE_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("_v") == _ADDSONG_CACHE_VERSION:
            entries = data.get("entries")
            if isinstance(entries, dict):
                return entries
    except Exception:
        pass
    return {}


def _save_addsong_meta_cache(entries: dict) -> None:
    try:
        payload = {"_v": _ADDSONG_CACHE_VERSION, "entries": entries}
        ADDSONG_CACHE_PATH.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def _read_t2_preview_meta(t2_song_dir: Path | None) -> tuple[str, str]:
    if t2_song_dir is None or not t2_song_dir.is_dir():
        return "", ""
    try:
        previews = sorted(t2_song_dir.glob("preview_*.pak"))
        if not previews:
            return "", ""
        pb = ct.PackedBundle(previews[0])
        mono = pb.mono()
        if mono is None:
            return "", ""
        info = ct.parse_preview(mono["data"], pb.doc["big_id"])
        title = ts2._decode_text(info.get("song_name", b"")).strip() if info.get("song_name") else ""
        singer = ts2._decode_text(info.get("singer", b"")).strip() if info.get("singer") else ""
        return title, singer
    except Exception:
        return "", ""


def scan_songs(t1_root: Path | None, t2_music: Path | None) -> list[dict]:
    pack_dir, addsong_dir = resolve_t1_subdirs(t1_root)
    existing_dirs: dict[str, Path] = {}
    if t2_music is not None and t2_music.is_dir():
        for child in t2_music.iterdir():
            if child.is_dir() and any(child.glob("*.pak")):
                existing_dirs[child.name.lower()] = child

    rows: list[dict] = []
    if pack_dir is not None:
        try:
            for meta in ts2.read_discstock(pack_dir):
                sid = meta["id"]
                exists = sid.lower() in existing_dirs
                rows.append({
                    "key": f"pack:{sid.lower()}",
                    "sid": sid,
                    "title": meta["title"],
                    "singer": meta["singer"],
                    "source": "pack",
                    "kind": "pack",
                    "pack_dir": str(pack_dir),
                    "exists": exists,
                })
        except Exception:
            pass

    extracted_cache = TOOL_ROOT / "topstar1_extracted"
    if addsong_dir is not None:
        addsong_paks = [
            pak for pak in sorted(addsong_dir.glob("*.pak"), key=lambda p: p.name.lower())
            if pak.stem.lower() != "copyright"
        ]
        meta_cache = _load_addsong_meta_cache()
        cache_dirty = False
        cache_lock = threading.Lock()

        def _resolve_addsong_row(pak: Path) -> dict:
            nonlocal cache_dirty
            sid = ts2.sanitize_song_id(pak.stem)
            t2_dir = existing_dirs.get(sid.lower())
            exists = t2_dir is not None
            title = pak.stem
            singer = ""

            try:
                st = pak.stat()
                sig_mtime, sig_size = st.st_mtime_ns, st.st_size
            except OSError:
                sig_mtime, sig_size = 0, 0

            cache_key = str(pak.resolve()).lower()
            hit = meta_cache.get(cache_key)
            used_cache = False
            if (
                isinstance(hit, dict)
                and hit.get("mtime_ns") == sig_mtime
                and hit.get("size") == sig_size
                and (hit.get("singer") or not exists)
            ):
                title = hit.get("title") or title
                singer = hit.get("singer") or ""
                used_cache = True

            if not used_cache:
                # 1. Check already-extracted cache folder first (fastest when present)
                cached_dir = ts2.find_matching_song_dir(extracted_cache, pak.stem)
                if cached_dir is not None and ts2._has_info_csv(cached_dir):
                    try:
                        info = ts2.parse_info_csv_bytes(ts2._info_csv_path(cached_dir).read_bytes())
                        title = info.get("title") or title
                        singer = info.get("singer") or singer
                    except Exception:
                        pass

                # 2. Read info.csv / infor.csv directly in-memory from Addsong/*.pak (no disk extraction)
                if not singer:
                    pak_title, pak_singer = ts2.read_addsong_pak_meta(pak)
                    if pak_title:
                        title = pak_title
                    if pak_singer:
                        singer = pak_singer

                # 3. Final fallback: read singer/title from existing TopStar2 preview_<sid>.pak
                if not singer and t2_dir is not None:
                    t2_title, t2_singer = _read_t2_preview_meta(t2_dir)
                    if t2_title and title == pak.stem:
                        title = t2_title
                    if t2_singer:
                        singer = t2_singer

                if sig_mtime or sig_size:
                    with cache_lock:
                        meta_cache[cache_key] = {
                            "mtime_ns": sig_mtime,
                            "size": sig_size,
                            "title": title,
                            "singer": singer,
                        }
                        cache_dirty = True

            return {
                "key": f"add:{pak.name.lower()}",
                "sid": sid,
                "title": title,
                "singer": singer,
                "source": "addsong",
                "kind": "addsong",
                "pak_path": str(pak),
                "exists": exists,
            }

        if len(addsong_paks) > 1:
            from concurrent.futures import ThreadPoolExecutor

            with ThreadPoolExecutor(max_workers=min(8, len(addsong_paks))) as pool:
                addsong_rows = list(pool.map(_resolve_addsong_row, addsong_paks))
        else:
            addsong_rows = [_resolve_addsong_row(p) for p in addsong_paks]

        rows.extend(addsong_rows)
        if cache_dirty:
            _save_addsong_meta_cache(meta_cache)
    return rows


def _pil_to_b64(img, fmt: str = "PNG", quality: int = 86, compress_level: int = 1) -> str:
    buf = BytesIO()
    if fmt == "JPEG":
        img.convert("RGB").save(buf, format="JPEG", quality=quality, optimize=True)
        mime = "image/jpeg"
    else:
        img.save(buf, format="PNG", compress_level=compress_level)
        mime = "image/png"
    return f"data:{mime};base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _make_thumb_b64(path: Path, size: tuple[int, int] = (200, 150)) -> str:
    from PIL import Image, ImageOps

    with Image.open(path) as im:
        thumb = ImageOps.contain(im.convert("RGB"), size, Image.LANCZOS)
    return _pil_to_b64(thumb, fmt="JPEG", quality=82)


# ---- Silent Thread-Aware Stdout/Stderr Router (No cmd.exe Log Spam) --------

class _ThreadLogRouter:
    """Thread-aware stdout/stderr replacement for GUI mode.

    - Prevents any print() output from appearing in a Windows cmd.exe window.
    - Keeps sys.stdout / sys.stderr valid UTF-8 streams under pythonw.exe.
    - Routes lines printed on active batch worker threads straight to the GUI log drawer.
    """

    encoding = "utf-8"

    def __init__(self, default_level: str = "info"):
        self._default_level = default_level
        self._lock = threading.Lock()
        self._sinks: dict[int, object] = {}
        self._buffers: dict[int, str] = {}

    def register(self, tid: int, callback) -> None:
        with self._lock:
            self._sinks[tid] = callback
            self._buffers[tid] = ""

    def unregister(self, tid: int) -> None:
        with self._lock:
            rem = self._buffers.pop(tid, "").strip()
            cb = self._sinks.pop(tid, None)
        if rem and cb is not None:
            try:
                cb(rem, self._default_level)
            except Exception:
                pass

    def write(self, data: str) -> int:
        if not data:
            return 0
        text = str(data)
        tid = threading.get_ident()
        lines_to_emit: list[str] = []
        with self._lock:
            cb = self._sinks.get(tid)
            if cb is not None:
                buf = self._buffers.get(tid, "") + text.replace("\r\n", "\n").replace("\r", "\n")
                while "\n" in buf:
                    line, buf = buf.split("\n", 1)
                    s = line.strip()
                    if s:
                        lines_to_emit.append(s)
                self._buffers[tid] = buf
        if cb is not None:
            for line in lines_to_emit:
                try:
                    cb(line, self._default_level)
                except Exception:
                    pass
        return len(text)

    def flush(self) -> None:
        pass

    def isatty(self) -> bool:
        return False


_STDOUT_ROUTER = _ThreadLogRouter(default_level="info")
_STDERR_ROUTER = _ThreadLogRouter(default_level="err")


# ---- PyWebView JS API Bridge -----------------------------------------------

class TopStarStudioApi:
    """Exposed to HTML/JS via pywebview js_api."""

    def __init__(self, initial_studio_target: Path | None = None):
        self._window = None
        self._maximized = False
        self._cfg = load_ui_config()
        self._songs_by_key: dict[str, dict] = {}
        self._worker_lock = threading.Lock()
        self._worker_busy = False
        self._cancel_event = threading.Event()
        self._initial_studio_target = initial_studio_target

        # Cover Studio state
        self._studio_lock = threading.Lock()
        self._studio_open = False
        self._composer: CoverComposer | None = None
        self._studio_songs: list[dict] = []
        self._studio_index = 0
        self._studio_pack_dir: Path | None = None
        self._studio_add_dir: Path | None = None
        self._studio_discstock: dict[str, dict] = {}
        self._studio_eyecatch: Path | None = None
        self._studio_local_eye: Path | None = None
        self._studio_fallback_img = None
        self._studio_candidates: list[dict] = []
        self._studio_cand_idx = -1
        self._studio_gen = 0

    def attach_window(self, window) -> None:
        self._window = window

    def _emit(self, event: str, payload: dict) -> None:
        win = self._window
        if win is None:
            return
        try:
            js = f"window.__onPyEvent && window.__onPyEvent({json.dumps(event)}, {json.dumps(payload, ensure_ascii=False)})"
            win.evaluate_js(js)
        except Exception:
            pass

    # ---- Frameless Window Controls ----

    def win_minimize(self) -> dict:
        if self._window is not None:
            self._window.minimize()
        return {"ok": True}

    def win_toggle_maximize(self) -> dict:
        win = self._window
        if win is None:
            return {"maximized": False}
        native = getattr(win, "native", None)
        if self._maximized:
            win.restore()
            self._maximized = False
        else:
            # Keep frameless maximized window above Windows taskbar on single & multi-monitor setups
            if native is not None:
                try:
                    import System.Windows.Forms as WinForms
                    from System import Func, Object
                    from System.Drawing import Rectangle

                    def _set_bounds():
                        scr = WinForms.Screen.FromHandle(native.Handle)
                        wa = scr.WorkingArea
                        bd = scr.Bounds
                        native.MaximizedBounds = Rectangle(
                            wa.X - bd.X, wa.Y - bd.Y, wa.Width, wa.Height
                        )
                        return None

                    if getattr(native, "InvokeRequired", False):
                        native.Invoke(Func[Object](_set_bounds))
                    else:
                        _set_bounds()
                except Exception:
                    pass
            win.maximize()
            self._maximized = True
        return {"maximized": self._maximized}

    def win_close(self) -> dict:
        self._cancel_event.set()
        if self._window is not None:
            self._window.destroy()
        return {"ok": True}

    def get_window_rect(self) -> dict:
        win = self._window
        if win is None:
            return {"x": 0, "y": 0, "width": 1120, "height": 780, "maximized": False}
        return {
            "x": int(win.x),
            "y": int(win.y),
            "width": int(win.width),
            "height": int(win.height),
            "maximized": self._maximized,
        }

    def set_window_rect(self, x: int, y: int, width: int, height: int) -> None:
        win = self._window
        if win is None or self._maximized:
            return
        min_w, min_h = 940, 660
        width = max(min_w, int(width))
        height = max(min_h, int(height))
        x = int(x)
        y = int(y)
        native = getattr(win, "native", None)
        if sys.platform == "win32" and native is not None:
            try:
                scale = float(getattr(native, "_scale", 1.0))
                hwnd = int(native.Handle.ToInt64())
                SWP_NOZORDER = 0x0004
                SWP_NOACTIVATE = 0x0010
                ctypes.windll.user32.SetWindowPos(
                    hwnd,
                    None,
                    int(round(x * scale)),
                    int(round(y * scale)),
                    int(round(width * scale)),
                    int(round(height * scale)),
                    SWP_NOZORDER | SWP_NOACTIVATE,
                )
                return
            except Exception:
                pass
        win.move(x, y)
        win.resize(width, height)

    # ---- Config & Directory Operations ----

    def get_initial_state(self) -> dict:
        self._cfg = load_ui_config()
        scan = self._build_scan_payload()
        platforms = [
            {
                "id": pid,
                "label": lbl,
                "label_zh": lbl,
                "label_en": cover_hd.PLATFORM_LABELS_EN.get(pid, lbl),
                "category": cat,
                "category_key": cover_hd.PLATFORM_CATEGORY_KEYS.get(pid, "music"),
            }
            for pid, lbl, cat in cover_hd.PLATFORMS
        ]
        return {
            "config": self._cfg,
            "platforms": platforms,
            "upscale_engine": cover_hd.upscale_engine_name("zh"),
            "upscale_engine_zh": cover_hd.upscale_engine_name("zh"),
            "upscale_engine_en": cover_hd.upscale_engine_name("en"),
            "busy": self._worker_busy,
            "maximized": self._maximized,
            "scan": scan,
            "auto_open_studio": str(self._initial_studio_target) if self._initial_studio_target else None,
        }

    def save_prefs(self, patch: dict) -> dict:
        allowed = {"theme", "lang", "use_online_hd", "use_upscale_4x", "enabled_platforms"}
        clean = {k: v for k, v in (patch or {}).items() if k in allowed}
        self._cfg = save_ui_config(clean)
        if "theme" in clean:
            _apply_windows_dwm_style(self._window, dark=(self._cfg.get("theme") == "dark"))
        return {"ok": True, "config": self._cfg}

    def _build_scan_payload(self) -> dict:
        t1_str = self._cfg.get("t1_root", "")
        t2_str = self._cfg.get("t2_root", "")
        t1 = Path(t1_str) if t1_str else None
        t2 = Path(t2_str) if t2_str else None
        pack_dir, add_dir = resolve_t1_subdirs(t1)
        t2_music = resolve_t2_music_dir(t2)

        rows = scan_songs(t1, t2_music)
        self._songs_by_key = {r["key"]: r for r in rows}

        missing_cnt = sum(1 for r in rows if not r["exists"])
        exist_cnt = sum(1 for r in rows if r["exists"])
        return {
            "t1_root": t1_str,
            "t2_root": t2_str,
            "pack_name": pack_dir.name if pack_dir else "",
            "addsong_name": add_dir.name if add_dir else "",
            "t2_music": str(t2_music) if t2_music else "",
            "songs": [
                {
                    "key": r["key"],
                    "sid": r["sid"],
                    "title": r["title"],
                    "singer": r["singer"],
                    "source": r["source"],
                    "kind": r["kind"],
                    "exists": r["exists"],
                }
                for r in rows
            ],
            "total": len(rows),
            "missing": missing_cnt,
            "existing": exist_cnt,
        }

    def refresh_songs(self) -> dict:
        return self._build_scan_payload()

    def pick_directory(self, which: str) -> dict:
        import webview

        if self._window is None:
            return {"cancelled": True}
        dlg_folder = getattr(getattr(webview, "FileDialog", None), "FOLDER", getattr(webview, "FOLDER_DIALOG", 20))
        cur = self._cfg.get("t1_root" if which == "t1" else "t2_root", "")
        init_dir = cur if (cur and Path(cur).is_dir()) else str(TOOL_ROOT.parent)
        chosen = self._window.create_file_dialog(dlg_folder, directory=init_dir)
        if not chosen:
            return {"cancelled": True}
        path = str(Path(chosen[0]).resolve())
        key = "t1_root" if which == "t1" else "t2_root"
        self._cfg = save_ui_config({key: path})
        return {"cancelled": False, "path": path, "scan": self._build_scan_payload()}

    def set_studio_active(self, active: bool) -> dict:
        self._studio_open = bool(active)
        return {"ok": True, "active": self._studio_open}

    def _on_dom_drop(self, event: dict) -> None:
        """Bound to window.dom.document.events.drop; handles folder & cover drops via pywebviewFullPath."""
        self._emit("drop_end", {})
        if not isinstance(event, dict):
            return
        dt = event.get("dataTransfer") or {}
        files = dt.get("files") or []
        paths = [
            f["pywebviewFullPath"]
            for f in files
            if isinstance(f, dict) and f.get("pywebviewFullPath")
        ]
        if not paths:
            return

        if self._studio_open:
            img_exts = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
            for raw in paths:
                p = Path(raw).resolve()
                if p.is_file() and p.suffix.lower() in img_exts:
                    self._emit("drop_studio_image", {"path": str(p)})
                    return
            self._emit("drop_result", {"ok": False, "code": "drop_need_image"})
            return

        if self._worker_busy:
            self._emit("drop_result", {"ok": False, "code": "busy"})
            return

        patch: dict[str, str] = {}
        for raw in paths:
            p = Path(raw).resolve()
            cand_dir = p if p.is_dir() else p.parent
            if not cand_dir.is_dir():
                continue
            pack_dir, add_dir = resolve_t1_subdirs(cand_dir)
            is_t1 = bool(pack_dir or add_dir)
            is_t2 = resolve_t2_music_dir(cand_dir) is not None
            if is_t1 and not is_t2:
                patch["t1_root"] = str(cand_dir)
            elif is_t2 and not is_t1:
                patch["t2_root"] = str(cand_dir)
            elif is_t1 and is_t2:
                lower = cand_dir.name.lower()
                if lower == "music":
                    patch["t2_root"] = str(cand_dir)
                elif lower in ("pack", "addsong"):
                    patch["t1_root"] = str(cand_dir)
                else:
                    patch["t1_root"] = str(cand_dir)
                    patch["t2_root"] = str(cand_dir)

        if patch:
            self._cfg = save_ui_config(patch)
            self._emit("drop_dirs_applied", {
                "updated": sorted(patch.keys()),
                "scan": self._build_scan_payload(),
            })
        else:
            self._emit("drop_result", {"ok": False, "code": "drop_unrecognized_dir"})

    # ---- Batch Background Workers ----

    def _begin_worker(self) -> bool:
        with self._worker_lock:
            if self._worker_busy:
                return False
            self._worker_busy = True
            self._cancel_event.clear()
        self._emit("task_busy", {"busy": True})
        return True

    def _end_worker(self) -> None:
        with self._worker_lock:
            self._worker_busy = False
        self._emit("task_busy", {"busy": False})

    def cancel_task(self) -> dict:
        with self._worker_lock:
            if not self._worker_busy:
                return {"ok": False}
            already = self._cancel_event.is_set()
            self._cancel_event.set()
        if not already:
            self._emit("task_log", {"level": "info", "text": "[提示] 正在中止任务，等待当前歌曲处理完毕后停止..."})
        return {"ok": True}

    def _attach_worker_log_sink(self) -> int:
        tid = threading.get_ident()

        def _sink(line: str, default_level: str) -> None:
            # Skip repetitive cache-hit [skip] lines so the GUI log drawer stays clean
            if line.startswith("[skip] "):
                return
            lvl = default_level
            if line.startswith("[ok]"):
                lvl = "ok"
            elif line.startswith("[fail]") or line.startswith("[err]"):
                lvl = "err"
            self._emit("task_log", {"level": lvl, "text": line})

        _STDOUT_ROUTER.register(tid, _sink)
        _STDERR_ROUTER.register(tid, _sink)
        return tid

    def _detach_worker_log_sink(self, tid: int) -> None:
        _STDOUT_ROUTER.unregister(tid)
        _STDERR_ROUTER.unregister(tid)

    def start_convert(self, keys: list[str]) -> dict:
        t2_music = resolve_t2_music_dir(Path(self._cfg["t2_root"]) if self._cfg.get("t2_root") else None)
        if t2_music is None:
            return {"ok": False, "code": "no_t2_dir"}
        picked = [self._songs_by_key[k] for k in (keys or []) if k in self._songs_by_key]
        if not picked:
            return {"ok": False, "code": "no_selection"}
        if not self._begin_worker():
            return {"ok": False, "code": "busy"}
        self._launch_convert_thread(picked, t2_music, export_only=False)
        return {"ok": True}

    def start_export(self, keys: list[str]) -> dict:
        picked = [
            self._songs_by_key[k] for k in (keys or [])
            if k in self._songs_by_key and self._songs_by_key[k]["kind"] == "pack"
        ]
        if not picked:
            return {"ok": False, "code": "no_pack_selection"}
        if not self._begin_worker():
            return {"ok": False, "code": "busy"}
        out_root = TOOL_ROOT / "topstar1_songs"
        self._launch_convert_thread(picked, out_root, export_only=True)
        return {"ok": True}

    def _launch_convert_thread(self, songs: list[dict], out_root: Path, export_only: bool) -> None:
        t1_root = Path(self._cfg["t1_root"]) if self._cfg.get("t1_root") else None
        pack_dir, _ = resolve_t1_subdirs(t1_root)
        extracted_cache = TOOL_ROOT / "topstar1_extracted"
        use_online_hd = bool(self._cfg.get("use_online_hd", True))
        use_upscale_4x = bool(self._cfg.get("use_upscale_4x", True))
        enabled_plats = set(self._cfg.get("enabled_platforms") or cover_hd.ALL_PLATFORM_IDS)

        def worker():
            tid = self._attach_worker_log_sink()
            failed: list[str] = []
            cancelled = False
            completed = 0
            total = len(songs)
            try:
                donor = ts2.resolve_donor(ts2.DEFAULT_DONOR)
                template = ts2.resolve_template(ts2.DEFAULT_TEMPLATE, donor)
                catalog_by_id = {}
                if pack_dir is not None:
                    catalog_by_id = {row["id"].lower(): row for row in ts2.read_discstock(pack_dir)}

                for idx, item in enumerate(songs, 1):
                    if self._cancel_event.is_set():
                        cancelled = True
                        break
                    sid = item["sid"]
                    self._emit("task_progress", {
                        "mode": "export" if export_only else "convert",
                        "idx": idx,
                        "total": total,
                        "sid": sid,
                        "percent": round((idx - 1) * 100.0 / total, 1),
                    })
                    try:
                        if item["kind"] == "pack":
                            meta = catalog_by_id[sid.lower()]
                            assets = ts2.assemble_official_song(Path(item["pack_dir"]), meta)
                            if self._cancel_event.is_set():
                                cancelled = True
                                break
                            if not export_only:
                                hd_eye, src_lbl = cover_hd.resolve_hd_cover(
                                    sid,
                                    meta["title"],
                                    meta["singer"],
                                    assets.get("eyecatch"),
                                    use_online=use_online_hd,
                                    upscale_fallback=use_upscale_4x,
                                    enabled_platforms=enabled_plats,
                                )
                                if hd_eye is not None:
                                    assets["eyecatch"] = hd_eye
                                    self._emit("task_log", {"level": "info", "text": f"[底图] {sid} -> {src_lbl}"})
                            if self._cancel_event.is_set():
                                cancelled = True
                                break
                            ts2._run_official_job(assets, out_root, donor, template, export_only=export_only)
                        else:
                            pak_path = Path(item["pak_path"])
                            self._emit("task_log", {"level": "info", "text": f"解包 {pak_path.name} -> {extracted_cache}"})
                            ts1pak.extract_archive(pak_path, extracted_cache, list_only=False)
                            if self._cancel_event.is_set():
                                cancelled = True
                                break
                            song_dir = ts2.find_matching_song_dir(extracted_cache, pak_path.stem)
                            if song_dir is None or not ts2._has_info_csv(song_dir):
                                song_dir = extracted_cache / pak_path.stem
                            hd_eye = None
                            if ts2._has_info_csv(song_dir):
                                info = ts2._read_info_csv(song_dir)
                                local_eye = ts2.find_addsong_eyecatch(song_dir, info)
                                hd_eye, src_lbl = cover_hd.resolve_hd_cover(
                                    sid,
                                    info.get("title") or sid,
                                    info.get("singer") or "",
                                    local_eye,
                                    use_online=use_online_hd,
                                    upscale_fallback=use_upscale_4x,
                                    enabled_platforms=enabled_plats,
                                )
                                self._emit("task_log", {"level": "info", "text": f"[底图] {sid} -> {src_lbl}"})
                            if self._cancel_event.is_set():
                                cancelled = True
                                break
                            ts2.convert_song(song_dir, out_root, donor, template, eyecatch_override=hd_eye)
                        completed += 1
                        self._emit("task_log", {"level": "ok", "text": f"[完成] {sid}"})
                    except Exception as exc:
                        failed.append(sid)
                        self._emit("task_log", {"level": "err", "text": f"[失败] {sid}: {exc}"})
                    self._emit("task_progress", {
                        "mode": "export" if export_only else "convert",
                        "idx": idx,
                        "total": total,
                        "sid": sid,
                        "percent": round(idx * 100.0 / total, 1),
                    })
                if cancelled:
                    self._emit("task_log", {"level": "info", "text": f"[已中止] 任务已停止（已完成 {completed}/{total} 首）"})
            except Exception as exc:
                failed.append(str(exc))
                self._emit("task_log", {"level": "err", "text": f"[严重错误] {exc}"})
            finally:
                self._detach_worker_log_sink(tid)
                scan = self._build_scan_payload()
                self._end_worker()
                self._emit("task_done", {
                    "mode": "export" if export_only else "convert",
                    "out_root": str(out_root),
                    "failed": failed,
                    "cancelled": cancelled,
                    "completed": completed,
                    "total": total,
                    "scan": scan,
                })

        threading.Thread(target=worker, daemon=True).start()

    def start_rebuild_covers(self, keys: list[str]) -> dict:
        t2_music = resolve_t2_music_dir(Path(self._cfg["t2_root"]) if self._cfg.get("t2_root") else None)
        if t2_music is None:
            return {"ok": False, "code": "no_t2_dir"}
        picked = [
            self._songs_by_key[k] for k in (keys or [])
            if k in self._songs_by_key and self._songs_by_key[k]["exists"]
        ]
        if not picked:
            return {"ok": False, "code": "no_existing_selection"}
        if not self._begin_worker():
            return {"ok": False, "code": "busy"}

        t1_root = Path(self._cfg["t1_root"]) if self._cfg.get("t1_root") else None
        pack_dir, _ = resolve_t1_subdirs(t1_root)
        extracted_cache = TOOL_ROOT / "topstar1_extracted"
        use_online_hd = bool(self._cfg.get("use_online_hd", True))
        use_upscale_4x = bool(self._cfg.get("use_upscale_4x", True))
        enabled_plats = set(self._cfg.get("enabled_platforms") or cover_hd.ALL_PLATFORM_IDS)

        def worker():
            tid = self._attach_worker_log_sink()
            failed: list[str] = []
            cancelled = False
            completed = 0
            total = len(picked)
            try:
                donor = ts2.resolve_donor(ts2.DEFAULT_DONOR)
                template = ts2.resolve_template(ts2.DEFAULT_TEMPLATE, donor)
                composer = CoverComposer(template)

                catalog_by_id = {}
                eye_pak = None
                pack_cache = None
                if pack_dir is not None:
                    catalog_by_id = {row["id"].lower(): row for row in ts2.read_discstock(pack_dir)}
                    cand_eye = pack_dir / "Eyecatch.pak"
                    if cand_eye.is_file():
                        eye_pak = cand_eye
                        pack_cache = ts2._cache_root(pack_dir)

                for idx, item in enumerate(picked, 1):
                    if self._cancel_event.is_set():
                        cancelled = True
                        break
                    sid = item["sid"]
                    self._emit("task_progress", {
                        "mode": "cover",
                        "idx": idx,
                        "total": total,
                        "sid": sid,
                        "percent": round((idx - 1) * 100.0 / total, 1),
                    })
                    try:
                        t2_dir = ts2._find_case_insensitive_dir(t2_music, sid)
                        if t2_dir is None:
                            raise FileNotFoundError(f"2代 Music 中未找到目录 {sid}")
                        main_pak = ts2._find_case_insensitive_file(t2_dir, f"{sid}.pak")
                        if main_pak is None:
                            raise FileNotFoundError(f"缺少 {sid}.pak")

                        title = item["title"] or sid
                        singer = item["singer"] or ""
                        eye_path: Path | None = None

                        if item["kind"] == "pack":
                            meta = catalog_by_id.get(sid.lower())
                            if meta:
                                title, singer = meta["title"], meta["singer"]
                            if eye_pak is not None and pack_cache is not None:
                                names = ts2._find_eyecatch_names(eye_pak, sid)
                                if names:
                                    got = ts1pak.extract_files(eye_pak, names, pack_cache)
                                    if got:
                                        eye_path = next(iter(got.values()))
                        else:
                            pak_path = Path(item["pak_path"])
                            song_dir = ts2.find_matching_song_dir(extracted_cache, pak_path.stem)
                            info = None
                            if song_dir is not None and ts2._has_info_csv(song_dir):
                                info = ts2._read_info_csv(song_dir)
                                eye_path = ts2.find_addsong_eyecatch(song_dir, info)
                            if song_dir is None or info is None or eye_path is None:
                                wanted = ts1pak.find_entry_names(
                                    pak_path,
                                    lambda n: n.lower().endswith(
                                        (".png", ".jpg", ".jpeg", ".bmp", ".webp", "info.csv", "infor.csv")
                                    ),
                                )
                                written = ts1pak.extract_files(pak_path, wanted, extracted_cache) if wanted else {}
                                for wpath in written.values():
                                    if ts2._is_info_name(wpath.name):
                                        song_dir = wpath.parent
                                        break
                                if song_dir is None:
                                    song_dir = ts2.find_matching_song_dir(extracted_cache, pak_path.stem)
                                if song_dir is not None and ts2._has_info_csv(song_dir):
                                    info = ts2._read_info_csv(song_dir)
                                    eye_path = ts2.find_addsong_eyecatch(song_dir, info)
                                elif song_dir is not None:
                                    eye_path = ts2.find_addsong_eyecatch(song_dir, None)
                            if info is not None:
                                title = info.get("title") or title
                                singer = info.get("singer") or singer

                        if self._cancel_event.is_set():
                            cancelled = True
                            break

                        hd_path, src_label = cover_hd.resolve_hd_cover(
                            sid,
                            title,
                            singer,
                            eye_path,
                            use_online=use_online_hd,
                            upscale_fallback=use_upscale_4x,
                            enabled_platforms=enabled_plats,
                        )
                        if self._cancel_event.is_set():
                            cancelled = True
                            break
                        if hd_path is None or not hd_path.is_file():
                            raise FileNotFoundError("未找到原封面底图 (eyecatch)")

                        composer.set_text(title, singer)
                        composer.set_eyecatch(hd_path)
                        png = composer.render_png(
                            0.0, 0.0, composer.recommended_zoom, fast=False, ambient_fill=True
                        )
                        song = ct.Song(main_pak)
                        song.replace_cover(png)
                        song.save_pair(main_pak, as_pak=True)
                        try:
                            (t2_dir / f"{main_pak.stem}_cover.png").write_bytes(png)
                        except OSError:
                            pass
                        completed += 1
                        self._emit("task_log", {"level": "ok", "text": f"[封面已更新] {sid} ({src_label})"})
                    except Exception as exc:
                        failed.append(sid)
                        self._emit("task_log", {"level": "err", "text": f"[失败] {sid}: {exc}"})
                    self._emit("task_progress", {
                        "mode": "cover",
                        "idx": idx,
                        "total": total,
                        "sid": sid,
                        "percent": round(idx * 100.0 / total, 1),
                    })
                if cancelled:
                    self._emit("task_log", {"level": "info", "text": f"[已中止] 封面重生成已停止（已完成 {completed}/{total} 首）"})
            except Exception as exc:
                failed.append(str(exc))
                self._emit("task_log", {"level": "err", "text": f"[严重错误] {exc}"})
            finally:
                self._detach_worker_log_sink(tid)
                scan = self._build_scan_payload()
                self._end_worker()
                self._emit("task_done", {
                    "mode": "cover",
                    "out_root": str(t2_music),
                    "failed": failed,
                    "cancelled": cancelled,
                    "completed": completed,
                    "total": total,
                    "scan": scan,
                })

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True}

    # ---- Immersive Cover Studio APIs ----

    def _ensure_composer(self) -> CoverComposer:
        if self._composer is None:
            template = ts2.resolve_template(ts2.DEFAULT_TEMPLATE, ts2.DEFAULT_DONOR)
            self._composer = CoverComposer(template)
        return self._composer

    def studio_open(
        self,
        initial_sid: str | None = None,
        custom_target: str | None = None,
        ambient_fill: bool = True,
        scale_factor: int = 2,
    ) -> dict:
        import webview

        target: Path | None = None
        if custom_target:
            cand = Path(custom_target)
            if cand.is_dir():
                target = cand
        if target is None:
            t2_str = self._cfg.get("t2_root", "")
            target = resolve_t2_music_dir(Path(t2_str) if t2_str else None)
        if target is None or not target.is_dir():
            if self._window is not None:
                dlg_folder = getattr(getattr(webview, "FileDialog", None), "FOLDER", getattr(webview, "FOLDER_DIALOG", 20))
                chosen = self._window.create_file_dialog(dlg_folder, directory=str(TOOL_ROOT.parent))
                if chosen:
                    target = Path(chosen[0]).resolve()
            if target is None or not target.is_dir():
                return {"ok": False, "code": "no_t2_dir"}

        t1_root = Path(self._cfg["t1_root"]) if self._cfg.get("t1_root") else None
        pack_dir, add_dir = resolve_t1_subdirs(t1_root)
        pack_dir = pack_dir or ts2.resolve_pack_dir(target)

        songs, start_idx = ce._collect_t2_songs(target, initial_sid=initial_sid)
        if not songs:
            return {"ok": False, "code": "no_t2_songs", "path": str(target)}

        discstock: dict[str, dict] = {}
        if pack_dir and ts2.is_official_pack_dir(pack_dir):
            try:
                discstock = {r["id"].lower(): r for r in ts2.read_discstock(pack_dir)}
            except Exception:
                pass

        with self._studio_lock:
            self._ensure_composer()
            self._studio_open = True
            self._studio_songs = songs
            self._studio_pack_dir = pack_dir
            self._studio_add_dir = add_dir
            self._studio_discstock = discstock

        song_state = self.studio_load_song(
            start_idx, ambient_fill=bool(ambient_fill), scale_factor=int(scale_factor)
        )
        return {
            "ok": True,
            "songs": [{"sid": s["sid"]} for s in songs],
            "state": song_state,
        }

    def studio_load_song(self, index: int, ambient_fill: bool = True, scale_factor: int = 2) -> dict:
        from PIL import Image

        with self._studio_lock:
            if not self._studio_songs:
                return {"ok": False}
            idx = int(index) % len(self._studio_songs)
            self._studio_index = idx
            self._studio_gen += 1
            self._studio_candidates = []
            self._studio_cand_idx = -1
            info = self._studio_songs[idx]

            title, singer, local_eye = ce._find_song_source(
                info, [], self._studio_pack_dir, self._studio_discstock, addsong_dir=self._studio_add_dir
            )
            self._studio_local_eye = local_eye
            self._studio_fallback_img = None

            composer = self._ensure_composer()
            composer.set_text(title, singer)

            cached_hd = cover_hd.cached_online_cover_path(info["sid"])
            if cached_hd is not None:
                hd_path, meta = cached_hd
                self._studio_eyecatch = hd_path
                composer.set_eyecatch(hd_path)
                rec_zoom = round(composer.recommended_zoom, 2)
                src = meta.get("source", "在线高清")
                src_en = "Online HD" if src == "在线高清" else cover_hd.localize_platform_source(meta.get("platform", ""), src, "en")
                sz = meta.get("size", "")
                t_lbl = meta.get("tier_label", "")
                t_lbl_en = cover_hd.localize_tier_label(t_lbl, "en")
                tag = f"[{t_lbl}] " if t_lbl else ""
                tag_en = f"[{t_lbl_en}] " if t_lbl_en else ""
                status_zh = f"{info['sid']}: 已加载高清封面 ({tag}{src} {sz})".strip()
                status_en = f"{info['sid']}: Loaded HD cover ({tag_en}{src_en} {sz})".strip()
                src_kind = "hd"
            elif local_eye is not None and local_eye.is_file():
                self._studio_eyecatch = local_eye
                composer.set_eyecatch(local_eye)
                rec_zoom = round(composer.recommended_zoom, 2)
                status_zh = f"{info['sid']}: 已加载 1代原底图 ({local_eye.name})"
                status_en = f"{info['sid']}: Loaded original eyecatch ({local_eye.name})"
                src_kind = "local"
            else:
                self._studio_eyecatch = None
                composer.set_eyecatch(None)
                rec_zoom = 1.0
                song = ct.Song(info["main_pak"])
                self._studio_fallback_img = Image.open(BytesIO(song.export_cover_png())).convert("RGBA")
                status_zh = f"{info['sid']}: 未找到原底图，当前显示 pak 封面"
                status_en = f"{info['sid']}: Original eyecatch missing; showing current PAK cover"
                src_kind = "fallback"

            preview_b64 = self._render_current_b64(0.0, 0.0, rec_zoom, bool(ambient_fill), int(scale_factor), fast=False)
            return {
                "ok": True,
                "index": idx,
                "total": len(self._studio_songs),
                "sid": info["sid"],
                "title": title,
                "singer": singer,
                "offset_x": 0.0,
                "offset_y": 0.0,
                "zoom": rec_zoom,
                "recommended_zoom": rec_zoom,
                "has_eyecatch": self._studio_eyecatch is not None,
                "has_local": local_eye is not None and local_eye.is_file(),
                "source_kind": src_kind,
                "status_zh": status_zh,
                "status_en": status_en,
                "preview": preview_b64,
                "candidates_count": 0,
                "candidate_index": -1,
            }

    def _render_current_b64(
        self,
        ox: float,
        oy: float,
        zoom: float,
        ambient_fill: bool,
        scale_factor: int,
        fast: bool,
    ) -> str:
        from PIL import Image

        composer = self._ensure_composer()
        factor = 2 if int(scale_factor) >= 2 else 1
        # In 2x preview mode, serve crisp 4x (2160x464) when settled so 125%-200% Windows HiDPI
        # displays never soften the preview, and 2x (1080x232) during fast drag for 6ms smoothness.
        out_scale = 1 if factor == 1 else (2 if fast else 4)
        if self._studio_eyecatch is not None and self._studio_eyecatch.is_file():
            img = composer.render_preview_image(
                scale_factor=factor,
                offset_x=float(ox),
                offset_y=float(oy),
                zoom=float(zoom),
                fast=bool(fast),
                ambient_fill=bool(ambient_fill),
                output_scale=out_scale,
            )
            return _pil_to_b64(img, fmt="PNG", compress_level=1)
        if self._studio_fallback_img is not None:
            fb = (
                self._studio_fallback_img
                if factor == 1
                else self._studio_fallback_img.resize((540 * factor, 116 * factor), Image.LANCZOS)
            )
            return _pil_to_b64(fb, fmt="PNG", compress_level=1)
        return ""

    def studio_render(
        self,
        title: str,
        singer: str,
        ox: float,
        oy: float,
        zoom: float,
        ambient_fill: bool,
        scale_factor: int,
        fast: bool,
        seq: int = 0,
    ) -> dict:
        with self._studio_lock:
            composer = self._ensure_composer()
            composer.set_text(title or "", singer or "")
            preview = self._render_current_b64(ox, oy, zoom, ambient_fill, scale_factor, fast=fast)
            return {"ok": True, "seq": seq, "preview": preview}

    def studio_search_online(
        self,
        title: str,
        singer: str,
        ambient_fill: bool = True,
        scale_factor: int = 2,
    ) -> dict:
        with self._studio_lock:
            if not self._studio_songs:
                return {"ok": False, "code": "no_song"}
            info = self._studio_songs[self._studio_index]
            sid = info["sid"]
            gen = self._studio_gen

        active = cover_hd.load_enabled_platforms()
        if not active:
            return {"ok": False, "code": "no_platforms"}

        q_title = (title or "").strip() or sid
        q_singer = (singer or "").strip()
        use_ambient = bool(ambient_fill)
        use_scale = int(scale_factor)

        def worker():
            items = cover_hd.fetch_unique_online_covers(
                sid,
                q_title,
                q_singer,
                max_unique=None,
                min_dim=450,
                include_web=bool(active & cover_hd.WEB_PLATFORM_IDS),
                enabled_platforms=active,
            )

            # Build compact gallery thumbnails in parallel for instant 0ms gallery opening
            def _thumb(it):
                try:
                    return _make_thumb_b64(it["_path"], (210, 156))
                except Exception:
                    return ""

            from concurrent.futures import ThreadPoolExecutor

            with ThreadPoolExecutor(max_workers=8) as pool:
                thumbs = list(pool.map(_thumb, items))

            meta_list = []
            for idx_i, (it, th) in enumerate(zip(items, thumbs)):
                w, h = it["_size"]
                pid = it.get("platform", "")
                t_lbl = it.get("tier_label", "")
                meta_list.append({
                    "index": idx_i,
                    "platform": pid,
                    "source": it["source"],
                    "source_en": cover_hd.localize_platform_source(pid, it["source"], "en"),
                    "tier_label": t_lbl,
                    "tier_label_en": cover_hd.localize_tier_label(t_lbl, "en"),
                    "track": it["track"],
                    "artist": it["artist"],
                    "album": it["album"] or it["track"],
                    "size": f"{w}×{h}",
                    "thumb": th,
                })

            with self._studio_lock:
                if gen != self._studio_gen:
                    return
                self._studio_candidates = items
                if not items:
                    self._studio_cand_idx = -1
                    self._emit("studio_search_done", {
                        "gen": gen,
                        "sid": sid,
                        "found": 0,
                        "candidates": [],
                    })
                    return

                self._studio_cand_idx = 0
                first = items[0]
                img_path = first["_path"]
                w, h = first["_size"]
                t_lbl = first.get("tier_label", "")
                t_lbl_en = cover_hd.localize_tier_label(t_lbl, "en")
                src_en = cover_hd.localize_platform_source(first.get("platform", ""), first["source"], "en")
                cover_hd.save_online_cover_choice(sid, img_path, {
                    "platform": first.get("platform", ""),
                    "source": first["source"],
                    "tier_label": t_lbl,
                    "track": first["track"],
                    "artist": first["artist"],
                    "album": first["album"],
                    "url": first["url"],
                    "size": f"{w}x{h}",
                })
                composer = self._ensure_composer()
                composer.set_text(q_title, q_singer)
                self._studio_eyecatch = img_path
                self._studio_fallback_img = None
                composer.set_eyecatch(img_path)
                rec_zoom = round(composer.recommended_zoom, 2)
                preview = self._render_current_b64(0.0, 0.0, rec_zoom, use_ambient, use_scale, fast=False)
                tag = f"[{t_lbl}] " if t_lbl else ""
                tag_en = f"[{t_lbl_en}] " if t_lbl_en else ""
                self._emit("studio_search_done", {
                    "gen": gen,
                    "sid": sid,
                    "found": len(items),
                    "candidate_index": 0,
                    "candidates": meta_list,
                    "zoom": rec_zoom,
                    "recommended_zoom": rec_zoom,
                    "preview": preview,
                    "status_zh": f"{sid}: 找到 {len(items)} 张不同高清图 | {tag}{first['source']} {w}×{h} ({first['album'] or first['track']})",
                    "status_en": f"{sid}: Found {len(items)} unique HD covers | {tag_en}{src_en} {w}×{h} ({first['album'] or first['track']})",
                })

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "platform_count": len(active)}

    def studio_select_candidate(
        self,
        idx: int,
        title: str,
        singer: str,
        ambient_fill: bool,
        scale_factor: int,
    ) -> dict:
        with self._studio_lock:
            if not self._studio_candidates:
                return {"ok": False}
            n = len(self._studio_candidates)
            pick = int(idx) % n
            self._studio_cand_idx = pick
            item = self._studio_candidates[pick]
            info = self._studio_songs[self._studio_index]
            sid = info["sid"]
            img_path = item["_path"]
            w, h = item["_size"]
            t_lbl = item.get("tier_label", "")
            t_lbl_en = cover_hd.localize_tier_label(t_lbl, "en")
            src_en = cover_hd.localize_platform_source(item.get("platform", ""), item["source"], "en")
            cover_hd.save_online_cover_choice(sid, img_path, {
                "platform": item.get("platform", ""),
                "source": item["source"],
                "tier_label": t_lbl,
                "track": item["track"],
                "artist": item["artist"],
                "album": item["album"],
                "url": item["url"],
                "size": f"{w}x{h}",
            })
            composer = self._ensure_composer()
            composer.set_text(title or "", singer or "")
            self._studio_eyecatch = img_path
            self._studio_fallback_img = None
            composer.set_eyecatch(img_path)
            rec_zoom = round(composer.recommended_zoom, 2)
            preview = self._render_current_b64(0.0, 0.0, rec_zoom, ambient_fill, scale_factor, fast=False)
            tag = f"[{t_lbl}] " if t_lbl else ""
            tag_en = f"[{t_lbl_en}] " if t_lbl_en else ""
            return {
                "ok": True,
                "candidate_index": pick,
                "total": n,
                "zoom": rec_zoom,
                "recommended_zoom": rec_zoom,
                "preview": preview,
                "status_zh": f"{sid}: 第 {pick + 1}/{n} 张 | {tag}{item['source']} {w}×{h} ({item['album'] or item['track']})",
                "status_en": f"{sid}: #{pick + 1}/{n} | {tag_en}{src_en} {w}×{h} ({item['album'] or item['track']})",
            }

    def studio_upscale_4x(self, title: str, singer: str, ambient_fill: bool, scale_factor: int) -> dict:
        with self._studio_lock:
            src = self._studio_eyecatch or self._studio_local_eye
            if src is None or not src.is_file():
                return {"ok": False, "code": "no_image"}
            sid = self._studio_songs[self._studio_index]["sid"]
            gen = self._studio_gen

        def worker():
            from PIL import Image

            try:
                up_path, engine = cover_hd.upscale_4x_file(src)
                with Image.open(up_path) as im:
                    w, h = im.size
            except Exception as exc:
                self._emit("studio_upscale_done", {"gen": gen, "ok": False, "error": str(exc)})
                return

            with self._studio_lock:
                if gen != self._studio_gen:
                    return
                composer = self._ensure_composer()
                composer.set_text(title or "", singer or "")
                self._studio_eyecatch = up_path
                self._studio_fallback_img = None
                composer.set_eyecatch(up_path)
                rec_zoom = round(composer.recommended_zoom, 2)
                preview = self._render_current_b64(0.0, 0.0, rec_zoom, ambient_fill, scale_factor, fast=False)
                self._emit("studio_upscale_done", {
                    "gen": gen,
                    "ok": True,
                    "zoom": rec_zoom,
                    "recommended_zoom": rec_zoom,
                    "preview": preview,
                    "status_zh": f"{sid}: 已完成 {engine} ({w}×{h})",
                    "status_en": f"{sid}: 4x upscale completed ({w}×{h})",
                })

        threading.Thread(target=worker, daemon=True).start()
        return {
            "ok": True,
            "engine": cover_hd.upscale_engine_name("zh"),
            "engine_zh": cover_hd.upscale_engine_name("zh"),
            "engine_en": cover_hd.upscale_engine_name("en"),
        }

    def studio_restore_local(self, title: str, singer: str, ambient_fill: bool, scale_factor: int) -> dict:
        with self._studio_lock:
            if self._studio_local_eye is None or not self._studio_local_eye.is_file():
                return {"ok": False, "code": "no_local"}
            sid = self._studio_songs[self._studio_index]["sid"]
            composer = self._ensure_composer()
            composer.set_text(title or "", singer or "")
            self._studio_eyecatch = self._studio_local_eye
            self._studio_fallback_img = None
            composer.set_eyecatch(self._studio_local_eye)
            rec_zoom = round(composer.recommended_zoom, 2)
            preview = self._render_current_b64(0.0, 0.0, rec_zoom, ambient_fill, scale_factor, fast=False)
            return {
                "ok": True,
                "zoom": rec_zoom,
                "recommended_zoom": rec_zoom,
                "preview": preview,
                "status_zh": f"{sid}: 已恢复 1代原底图 ({self._studio_local_eye.name})",
                "status_en": f"{sid}: Restored original eyecatch ({self._studio_local_eye.name})",
            }

    def studio_apply_local_image(
        self,
        image_path: str,
        title: str,
        singer: str,
        ambient_fill: bool,
        scale_factor: int,
    ) -> dict:
        path = Path(image_path).resolve()
        if not path.is_file():
            return {"ok": False, "code": "not_found"}

        with self._studio_lock:
            if not self._studio_songs:
                return {"ok": False, "code": "no_song"}
            sid = self._studio_songs[self._studio_index]["sid"]
            composer = self._ensure_composer()
            composer.set_text(title or "", singer or "")
            self._studio_eyecatch = path
            self._studio_fallback_img = None
            composer.set_eyecatch(path)
            rec_zoom = round(composer.recommended_zoom, 2)
            preview = self._render_current_b64(0.0, 0.0, rec_zoom, ambient_fill, scale_factor, fast=False)
            return {
                "cancelled": False,
                "ok": True,
                "zoom": rec_zoom,
                "recommended_zoom": rec_zoom,
                "preview": preview,
                "status_zh": f"{sid}: 已加载本地底图 ({path.name})",
                "status_en": f"{sid}: Loaded local image ({path.name})",
            }

    def studio_pick_local_image(self, title: str, singer: str, ambient_fill: bool, scale_factor: int) -> dict:
        import webview

        if self._window is None:
            return {"cancelled": True}
        dlg_open = getattr(getattr(webview, "FileDialog", None), "OPEN", getattr(webview, "OPEN_DIALOG", 10))
        chosen = self._window.create_file_dialog(
            dlg_open,
            allow_multiple=False,
            file_types=("Image Files (*.png;*.jpg;*.jpeg;*.bmp;*.webp)", "All files (*.*)"),
        )
        if not chosen:
            return {"cancelled": True}
        path = Path(chosen[0]).resolve()
        if not path.is_file():
            return {"cancelled": True}
        return self.studio_apply_local_image(str(path), title, singer, ambient_fill, scale_factor)

    def studio_open_web_search(self, engine: str, title: str, singer: str) -> dict:
        with self._studio_lock:
            sid = self._studio_songs[self._studio_index]["sid"] if self._studio_songs else ""
        t = (title or "").strip() or sid
        s = (singer or "").strip()
        _, want_titles, want_singers = cover_hd._build_query_plan(t, s)
        q_t = want_titles[0] if want_titles else t
        q_s = want_singers[0] if want_singers else s
        if engine == "google":
            kw = f"{q_t} {q_s} album cover".strip()
            url = "https://www.google.com/search?" + urllib.parse.urlencode({"q": kw, "udm": "2"})
        else:
            kw = f"{t} {q_s} 专辑封面".strip()
            url = "https://image.baidu.com/search/index?" + urllib.parse.urlencode({"tn": "baiduimage", "word": kw})
        webbrowser.open(url)
        return {"ok": True, "engine": engine}

    def studio_paste_clipboard(self, title: str, singer: str, ambient_fill: bool, scale_factor: int) -> dict:
        from PIL import Image, ImageGrab

        try:
            clip = ImageGrab.grabclipboard()
        except Exception as exc:
            return {"ok": False, "code": "error", "error": str(exc)}

        img = None
        if isinstance(clip, Image.Image):
            img = clip.convert("RGB")
        elif isinstance(clip, list):
            for entry in clip:
                p = Path(entry)
                if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".bmp", ".webp"):
                    with Image.open(p) as loaded:
                        img = loaded.convert("RGB")
                    break
        if img is None:
            return {"ok": False, "code": "empty"}

        with self._studio_lock:
            sid = self._studio_songs[self._studio_index]["sid"]
            paste_dir = cover_hd.HD_CACHE_DIR / "pasted"
            paste_dir.mkdir(parents=True, exist_ok=True)
            out_path = paste_dir / f"{sid}_{int(time.time())}.png"
            img.save(out_path, format="PNG")
            w, h = img.size
            cover_hd.save_online_cover_choice(sid, out_path, {
                "platform": "clipboard",
                "source": "剪贴板粘贴",
                "tier_label": "手动选图",
                "track": (title or "").strip() or sid,
                "artist": (singer or "").strip(),
                "album": "手动粘贴",
                "url": "",
                "size": f"{w}x{h}",
            })
            composer = self._ensure_composer()
            composer.set_text(title or "", singer or "")
            self._studio_eyecatch = out_path
            self._studio_fallback_img = None
            composer.set_eyecatch(out_path)
            rec_zoom = round(composer.recommended_zoom, 2)
            preview = self._render_current_b64(0.0, 0.0, rec_zoom, ambient_fill, scale_factor, fast=False)
            return {
                "ok": True,
                "zoom": rec_zoom,
                "recommended_zoom": rec_zoom,
                "preview": preview,
                "status_zh": f"{sid}: 已从剪贴板粘贴高清图 ({w}×{h})",
                "status_en": f"{sid}: Pasted image from clipboard ({w}×{h})",
            }

    def studio_save_pak(
        self,
        title: str,
        singer: str,
        ox: float,
        oy: float,
        zoom: float,
        ambient_fill: bool,
    ) -> dict:
        with self._studio_lock:
            if not self._studio_songs:
                return {"ok": False, "error": "No song loaded"}
            info = self._studio_songs[self._studio_index]
            try:
                composer = self._ensure_composer()
                if self._studio_eyecatch is not None and self._studio_eyecatch.is_file():
                    composer.set_text(title or "", singer or "")
                    png = composer.render_png(
                        offset_x=float(ox),
                        offset_y=float(oy),
                        zoom=float(zoom),
                        fast=False,
                        ambient_fill=bool(ambient_fill),
                    )
                elif self._studio_fallback_img is not None:
                    buf = BytesIO()
                    self._studio_fallback_img.save(buf, format="PNG")
                    png = buf.getvalue()
                else:
                    return {"ok": False, "error": "No cover image"}

                song = ct.Song(info["main_pak"])
                song.replace_cover(png)
                song.save_pair(info["main_pak"], as_pak=True)
                cover_out = info["dir"] / f"{info['main_pak'].stem}_cover.png"
                try:
                    cover_out.write_bytes(png)
                except OSError:
                    pass
                return {
                    "ok": True,
                    "status_zh": f"已保存：{info['preview_pak'].name} 与 {cover_out.name}",
                    "status_en": f"Saved: {info['preview_pak'].name} & {cover_out.name}",
                }
            except Exception as exc:
                return {"ok": False, "error": str(exc)}


def launch_app(initial_studio_target: Path | None = None) -> None:
    import webview

    _enable_windows_dpi_awareness()
    index_html = WEBUI_DIR / "index.html"
    if not index_html.is_file():
        raise FileNotFoundError(f"WebUI entry not found: {index_html}")

    api = TopStarStudioApi(initial_studio_target=initial_studio_target)
    cfg = load_ui_config()
    bg_hex = "#0E0F11" if cfg.get("theme") == "dark" else "#F2F2EE"

    win = webview.create_window(
        title="TopStar1 Studio",
        url=index_html.as_uri(),
        js_api=api,
        width=1120,
        height=780,
        min_size=(940, 660),
        resizable=True,
        frameless=True,
        easy_drag=False,
        shadow=True,
        background_color=bg_hex,
        text_select=False,
    )
    api.attach_window(win)

    def _on_shown():
        _apply_windows_dwm_style(win, dark=(api._cfg.get("theme") == "dark"))

    def _on_maximized():
        api._maximized = True
        api._emit("window_state", {"maximized": True})

    def _on_restored():
        api._maximized = False
        api._emit("window_state", {"maximized": False})

    win.events.shown += _on_shown
    win.events.maximized += _on_maximized
    win.events.restored += _on_restored

    def _on_loaded(window):
        try:
            from webview.dom import DOMEventHandler
            window.dom.document.events.drop += DOMEventHandler(api._on_dom_drop, prevent_default=True)
        except Exception:
            pass

    old_stdout, old_stderr = sys.stdout, sys.stderr
    sys.stdout = _STDOUT_ROUTER
    sys.stderr = _STDERR_ROUTER
    try:
        gui_backend = "edgechromium" if sys.platform == "win32" else None
        webview.start(_on_loaded, win, gui=gui_backend, debug=False)
    finally:
        api._cancel_event.set()
        sys.stdout = old_stdout
        sys.stderr = old_stderr


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    launch_app(initial_studio_target=target)
