#!/usr/bin/env python3
"""Interactive TopStar2 HD cover position/zoom preview, online HD fetcher & pak updater."""
from __future__ import annotations

from io import BytesIO
import sys
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

SCRIPT_DIR = Path(__file__).resolve().parent
TOOL_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import chart_tool as ct  # noqa: E402
import cover_hd  # noqa: E402
from make_topstar2_cover import CoverComposer  # noqa: E402
import topstar1_to_topstar2 as ts2  # noqa: E402


def _collect_t2_songs(target: Path, initial_sid: str | None = None) -> tuple[list[dict], int]:
    """Collect TopStar2 song folders (with <sid>.pak and preview_<sid>.pak).

    If `target` is a single song folder whose parent holds sibling TopStar2 songs,
    loads the full sibling list so Prev/Next switches across all songs while starting
    on `target`.
    """
    target = target.resolve()
    search_root = target
    want_sid = initial_sid

    if target.is_dir() and any(target.glob("preview_*.pak")):
        # Single song folder passed directly: promote to parent Music folder if siblings exist
        if want_sid is None:
            want_sid = target.name
        parent = target.parent
        if parent.is_dir():
            sibling_count = sum(
                1 for c in parent.iterdir()
                if c.is_dir() and any(c.glob("preview_*.pak"))
            )
            if sibling_count > 1:
                search_root = parent

    candidates: list[Path] = []
    if search_root.is_dir():
        if any(search_root.glob("preview_*.pak")):
            candidates.append(search_root)
        else:
            for child in sorted(search_root.iterdir(), key=lambda p: p.name.lower()):
                if child.is_dir() and any(child.glob("preview_*.pak")):
                    candidates.append(child)

    songs: list[dict] = []
    for d in candidates:
        previews = sorted(d.glob("preview_*.pak"))
        if not previews:
            continue
        prev = previews[0]
        sid = prev.stem[len("preview_"):]
        main_pak = d / f"{sid}.pak"
        if not main_pak.is_file():
            paks = [p for p in sorted(d.glob("*.pak")) if not p.name.lower().startswith("preview_")]
            if not paks:
                continue
            main_pak = paks[0]
        songs.append({
            "sid": sid,
            "dir": d,
            "main_pak": main_pak,
            "preview_pak": prev,
        })

    start_idx = 0
    if want_sid and songs:
        want_low = want_sid.lower()
        for idx, s in enumerate(songs):
            if s["sid"].lower() == want_low or s["dir"].name.lower() == want_low:
                start_idx = idx
                break
    return songs, start_idx


def _find_song_source(
    song_info: dict,
    extra_roots: list[Path],
    pack_dir: Path | None,
    discstock_cache: dict[str, dict] | None = None,
    addsong_dir: Path | None = None,
) -> tuple[str, str, Path | None]:
    """Find (title, singer, local_eyecatch_path) from nearby extracted/song/Pack/Addsong dirs."""
    sid = song_info["sid"]
    title = sid
    singer = ""
    eye: Path | None = None

    search_roots = list(extra_roots) + [TOOL_ROOT]
    song_dir_hint = song_info.get("dir")
    if song_dir_hint is not None:
        search_roots.extend([song_dir_hint.parent.parent, song_dir_hint.parent])
    for root in search_roots:
        if not root or not root.is_dir():
            continue
        for sub_name in ("topstar1_songs", "topstar1_extracted", "."):
            base = root if sub_name == "." else root / sub_name
            if not base.is_dir():
                continue
            # 1. Standard Addsong/exported folder (supports space <-> underscore matching)
            cand = ts2.find_matching_song_dir(base, sid)
            if cand and ts2._has_info_csv(cand):
                info = None
                try:
                    info = ts2._read_info_csv(cand)
                    title = info.get("title") or title
                    singer = info.get("singer") or singer
                except Exception:
                    pass
                eye = ts2.find_addsong_eyecatch(cand, info)
                if eye is not None:
                    return title, singer, eye
            # 2. Extracted official dir
            if ts2.is_extracted_official_dir(base):
                if discstock_cache and sid.lower() in discstock_cache:
                    row = discstock_cache[sid.lower()]
                    title = row["title"] or title
                    singer = row["singer"] or singer
                else:
                    try:
                        for row in ts2.read_discstock(pack_dir, base):
                            if row["id"].lower() == sid.lower():
                                title = row["title"] or title
                                singer = row["singer"] or singer
                                break
                    except Exception:
                        pass
                eye = ts2._find_extracted_eyecatch(base, sid)
                if eye is not None:
                    return title, singer, eye

    # 3. Fallback to Addsong/*.pak (fast partial extract of info.csv + images)
    if addsong_dir is None and pack_dir is not None:
        for cand_name in ("Addsong", "addsong"):
            cand_dir = pack_dir.parent / cand_name
            if cand_dir.is_dir():
                addsong_dir = cand_dir
                break
    if addsong_dir is not None and addsong_dir.is_dir():
        try:
            sid_low = sid.lower()
            matched_pak: Path | None = None
            for pak in addsong_dir.glob("*.pak"):
                if pak.stem.lower() == "copyright":
                    continue
                if ts2.sanitize_song_id(pak.stem).lower() == sid_low:
                    matched_pak = pak
                    break
            if matched_pak is not None:
                cache = TOOL_ROOT / "topstar1_extracted"
                wanted = ts2.ts1pak.find_entry_names(
                    matched_pak,
                    lambda n: n.lower().endswith(
                        (".png", ".jpg", ".jpeg", ".bmp", ".webp", "info.csv", "infor.csv")
                    ),
                )
                written = ts2.ts1pak.extract_files(matched_pak, wanted, cache) if wanted else {}
                song_dir = None
                for wpath in written.values():
                    if ts2._is_info_name(wpath.name):
                        song_dir = wpath.parent
                        break
                if song_dir is None:
                    song_dir = ts2.find_matching_song_dir(cache, matched_pak.stem)
                if song_dir is not None:
                    info = ts2._read_info_csv(song_dir) if ts2._has_info_csv(song_dir) else None
                    if info:
                        title = info.get("title") or title
                        singer = info.get("singer") or singer
                    eye = ts2.find_addsong_eyecatch(song_dir, info)
                    if eye is not None:
                        return title, singer, eye
        except Exception:
            pass

    # 4. Fallback to official Pack
    if pack_dir is not None and ts2.is_official_pack_dir(pack_dir):
        try:
            row = discstock_cache.get(sid.lower()) if discstock_cache else None
            if row is None:
                for r in ts2.read_discstock(pack_dir):
                    if r["id"].lower() == sid.lower():
                        row = r
                        break
            if row is not None:
                title = row["title"] or title
                singer = row["singer"] or singer
                eye_pak = pack_dir / "Eyecatch.pak"
                if eye_pak.is_file():
                    names = ts2._find_eyecatch_names(eye_pak, sid)
                    if names:
                        cache = ts2._cache_root(pack_dir)
                        got = ts2.ts1pak.extract_files(eye_pak, names, cache)
                        if got:
                            eye = next(iter(got.values()))
        except Exception:
            pass
    return title, singer, eye


def open_platform_filter_dialog(parent: tk.Misc, on_saved=None) -> None:
    """Modal dialog to toggle which music platforms and search engines are enabled."""
    current = cover_hd.load_enabled_platforms()

    win = tk.Toplevel(parent)
    win.title("搜索平台筛选设置")
    win.resizable(False, False)
    win.transient(parent)
    win.grab_set()

    pad = {"padx": 12, "pady": 6}

    # Quick preset buttons
    presets = ttk.Frame(win)
    presets.pack(fill="x", **pad)
    ttk.Label(presets, text="快捷预设:").pack(side="left", padx=(0, 6))

    vars_map: dict[str, tk.BooleanVar] = {
        pid: tk.BooleanVar(value=(pid in current))
        for pid, _, _ in cover_hd.PLATFORMS
    }
    count_var = tk.StringVar()

    def _update_count():
        cnt = sum(1 for v in vars_map.values() if v.get())
        count_var.set(f"已启用 {cnt} / {len(vars_map)}")

    def _apply_preset(target_ids: set[str]):
        for pid, var in vars_map.items():
            var.set(pid in target_ids)
        _update_count()

    kr_preset = {"itunes", "ytmusic", "vibe", "melon", "genie", "youtube", "deezer", "qq", "netease"}
    cn_preset = {"itunes", "ytmusic", "qq", "netease", "kugou", "kuwo", "bing", "so360"}

    ttk.Button(presets, text="全选", command=lambda: _apply_preset(set(cover_hd.ALL_PLATFORM_IDS))).pack(side="left", padx=2)
    ttk.Button(presets, text="仅权威音乐平台", command=lambda: _apply_preset(set(cover_hd.MUSIC_PLATFORM_IDS))).pack(side="left", padx=2)
    ttk.Button(presets, text="韩语推荐", command=lambda: _apply_preset(kr_preset)).pack(side="left", padx=2)
    ttk.Button(presets, text="华语推荐", command=lambda: _apply_preset(cn_preset)).pack(side="left", padx=2)
    ttk.Button(presets, text="全不选", command=lambda: _apply_preset(set())).pack(side="left", padx=2)

    # Grouped checkboxes
    for cat_name in ("权威音乐平台", "搜索引擎"):
        grp = ttk.LabelFrame(win, text=cat_name)
        grp.pack(fill="x", **pad)
        items = [(pid, lbl) for pid, lbl, cat in cover_hd.PLATFORMS if cat == cat_name]
        for idx, (pid, lbl) in enumerate(items):
            r, c = divmod(idx, 3)
            cb = ttk.Checkbutton(grp, text=lbl, variable=vars_map[pid], command=_update_count)
            cb.grid(row=r, column=c, sticky="w", padx=10, pady=4)
            grp.columnconfigure(c, weight=1)

    _update_count()

    footer = ttk.Frame(win)
    footer.pack(fill="x", padx=12, pady=(4, 10))
    ttk.Label(footer, textvariable=count_var, foreground="#555").pack(side="left")

    def _save():
        chosen = {pid for pid, var in vars_map.items() if var.get()}
        if not chosen:
            messagebox.showwarning("提示", "请至少勾选 1 个搜索平台。", parent=win)
            return
        cover_hd.save_enabled_platforms(chosen)
        win.destroy()
        if on_saved is not None:
            on_saved(chosen)

    ttk.Button(footer, text="确定保存", command=_save).pack(side="right", padx=(6, 0))
    ttk.Button(footer, text="取消", command=win.destroy).pack(side="right")


class CoverEditorApp:
    def __init__(
        self,
        root: tk.Tk | tk.Toplevel,
        target: Path,
        pack_dir: Path | None = None,
        addsong_dir: Path | None = None,
        initial_sid: str | None = None,
    ):
        self.root = root
        self.root.title("TopStar1 Studio")
        self.root.resizable(False, False)

        self.template = ts2.resolve_template(ts2.DEFAULT_TEMPLATE, ts2.DEFAULT_DONOR)
        self.composer = CoverComposer(self.template)
        self.pack_dir = pack_dir or ts2.resolve_pack_dir(target)
        self.addsong_dir = addsong_dir
        self.discstock_cache: dict[str, dict] = {}
        if self.pack_dir and ts2.is_official_pack_dir(self.pack_dir):
            try:
                self.discstock_cache = {r["id"].lower(): r for r in ts2.read_discstock(self.pack_dir)}
            except Exception:
                pass

        self.songs, start_idx = _collect_t2_songs(target, initial_sid=initial_sid)
        if not self.songs:
            raise FileNotFoundError(f"未找到 2 代歌曲目录（需包含 preview_*.pak）: {target}")

        self.index = start_idx
        self.eyecatch_path: Path | None = None
        self.local_eyecatch_path: Path | None = None
        self.fallback_pil_img = None
        self.current_png: bytes | None = None
        self.preview_photo = None
        self.canvas_img_id: int | None = None
        self.drag_start: tuple[int, int, float, float] | None = None
        self._render_after_id: str | None = None
        self._text_after_id: str | None = None
        self._suppress_scale_cb = False
        self._load_gen = 0

        # Online candidate cycling state for current song (deduplicated visually)
        self._online_candidates: list[dict] = []
        self._online_cand_idx = -1
        self._current_visual_sig = None

        self.zoom_view = tk.IntVar(value=2)
        self.ambient_fill = tk.BooleanVar(value=True)
        self.offset_x = tk.DoubleVar(value=0.0)
        self.offset_y = tk.DoubleVar(value=0.0)
        self.scale_val = tk.DoubleVar(value=1.0)
        self.title_var = tk.StringVar(value="")
        self.singer_var = tk.StringVar(value="")
        self.counter_var = tk.StringVar(value="")
        self.status_var = tk.StringVar(value="")

        self._build_ui()
        self._load_song(self.index)

    def _build_ui(self):
        pad = {"padx": 10, "pady": 6}
        top = ttk.Frame(self.root)
        top.pack(fill="x", **pad)

        ttk.Button(top, text="◀ 上一首", command=lambda: self._step(-1)).pack(side="left")
        self.song_combo = ttk.Combobox(
            top,
            state="readonly",
            width=34,
            values=[f"{s['sid']}" for s in self.songs],
        )
        self.song_combo.pack(side="left", padx=8)
        self.song_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_song(self.song_combo.current()))
        ttk.Button(top, text="下一首 ▶", command=lambda: self._step(1)).pack(side="left")
        ttk.Label(top, textvariable=self.counter_var, foreground="#555").pack(side="left", padx=(8, 0))

        ttk.Checkbutton(
            top, text="2倍放大预览", variable=self.zoom_view, onvalue=2, offvalue=1,
            command=lambda: self._render_preview(fast=False),
        ).pack(side="right")
        ttk.Checkbutton(
            top, text="边缘模糊填充", variable=self.ambient_fill,
            command=lambda: self._render_preview(fast=False),
        ).pack(side="right", padx=(0, 12))

        self.canvas = tk.Canvas(
            self.root, width=1080, height=232, bg="#2b2b2b",
            highlightthickness=1, highlightbackground="#555",
        )
        self.canvas.pack(padx=10, pady=4)
        self.canvas_img_id = self.canvas.create_image(0, 0, anchor="nw")
        self.canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self.canvas.bind("<B1-Motion>", self._on_drag_move)
        self.canvas.bind("<ButtonRelease-1>", self._on_drag_end)
        self.canvas.bind("<MouseWheel>", self._on_wheel)

        # PageUp / PageDown shortcuts to switch songs quickly; Ctrl+V pastes clipboard image
        self.root.bind("<Prior>", lambda _e: self._step(-1))
        self.root.bind("<Next>", lambda _e: self._step(1))
        self.root.bind("<Control-v>", self._on_ctrl_v)

        hint = ttk.Label(
            self.root,
            text="提示：左键拖拽底图位置，滚轮缩放（PageUp/PageDown 切歌）；也可点「谷歌/百度搜图」复制图片后按 Ctrl+V 直接粘贴。",
        )
        hint.pack(anchor="w", padx=12)

        txt_frame = ttk.Frame(self.root)
        txt_frame.pack(fill="x", **pad)
        ttk.Label(txt_frame, text="歌名:").pack(side="left")
        e1 = ttk.Entry(txt_frame, textvariable=self.title_var, width=22)
        e1.pack(side="left", padx=(4, 10))
        e1.bind("<KeyRelease>", self._on_text_change)

        ttk.Label(txt_frame, text="歌手:").pack(side="left")
        e2 = ttk.Entry(txt_frame, textvariable=self.singer_var, width=18)
        e2.pack(side="left", padx=(4, 10))
        e2.bind("<KeyRelease>", self._on_text_change)

        self.btn_pick = ttk.Button(txt_frame, text="本地选图...", command=self._pick_image)
        self.btn_pick.pack(side="right", padx=(4, 0))
        self.btn_restore = ttk.Button(txt_frame, text="恢复原底图", command=self._restore_local)
        self.btn_restore.pack(side="right", padx=(4, 0))
        self.btn_upscale = ttk.Button(txt_frame, text="4倍超清放大", command=self._upscale_current)
        self.btn_upscale.pack(side="right", padx=(4, 0))
        self.btn_gallery = ttk.Button(txt_frame, text="全部候选", command=self._open_gallery, state="disabled")
        self.btn_gallery.pack(side="right", padx=(4, 0))
        self.btn_next_hd = ttk.Button(txt_frame, text="换一张", command=self._next_online_cover, state="disabled")
        self.btn_next_hd.pack(side="right", padx=(4, 0))
        self.btn_platforms = ttk.Button(txt_frame, text="", command=self._open_platform_filter)
        self.btn_platforms.pack(side="right", padx=(4, 0))
        self.btn_fetch_hd = ttk.Button(txt_frame, text="搜高清封面", command=self._fetch_online_cover)
        self.btn_fetch_hd.pack(side="right", padx=(4, 0))
        self._refresh_platform_btn()

        # Browser quick-search row for Google/Baidu Images (CAPTCHA-protected sites) + Ctrl+V paste
        web_row = ttk.Frame(self.root)
        web_row.pack(fill="x", padx=10, pady=(0, 4))
        ttk.Label(web_row, text="浏览器外链搜图（防验证码拦截，复制图片后一键粘贴）:", foreground="#555").pack(side="left")
        ttk.Button(web_row, text="谷歌图片搜索", command=lambda: self._open_web_search("google")).pack(side="left", padx=(8, 4))
        ttk.Button(web_row, text="百度图片搜索", command=lambda: self._open_web_search("baidu")).pack(side="left", padx=4)
        ttk.Button(web_row, text="粘贴剪贴板图片 (Ctrl+V)", command=self._paste_clipboard_image).pack(side="left", padx=(8, 0))

        sliders = ttk.Frame(self.root)
        sliders.pack(fill="x", **pad)

        for row_idx, (label, var, frm, to, res) in enumerate((
            ("左右偏移 (X):", self.offset_x, -260, 260, 1),
            ("上下偏移 (Y):", self.offset_y, -180, 180, 1),
            ("图片缩放:", self.scale_val, 0.25, 4.0, 0.02),
        )):
            ttk.Label(sliders, text=label, width=13).grid(row=row_idx, column=0, sticky="w")
            sc = tk.Scale(
                sliders, variable=var, from_=frm, to=to, resolution=res,
                orient="horizontal", length=880, command=self._on_slider_move,
            )
            sc.grid(row=row_idx, column=1, sticky="ew", padx=6)

        btns = ttk.Frame(self.root)
        btns.pack(fill="x", padx=10, pady=(4, 10))
        ttk.Button(btns, text="重置位置/缩放", command=self._reset_pos).pack(side="left")
        ttk.Button(btns, text="保存并写入 pak", command=self._save_pak).pack(side="right")
        ttk.Label(btns, textvariable=self.status_var).pack(side="right", padx=12)

    def _step(self, delta: int):
        if len(self.songs) <= 1:
            return
        new_idx = (self.index + delta) % len(self.songs)
        self._load_song(new_idx)

    def _set_vars(self, ox: float, oy: float, sc: float):
        self._suppress_scale_cb = True
        try:
            self.offset_x.set(ox)
            self.offset_y.set(oy)
            self.scale_val.set(sc)
        finally:
            self._suppress_scale_cb = False

    def _refresh_platform_btn(self, enabled: set[str] | None = None):
        active = cover_hd.load_enabled_platforms() if enabled is None else enabled
        total = len(cover_hd.ALL_PLATFORM_IDS)
        self.btn_platforms.configure(text=f"平台 ({len(active)}/{total})")

    def _open_platform_filter(self):
        open_platform_filter_dialog(self.root, on_saved=self._refresh_platform_btn)

    def _set_hd_buttons_state(self, busy: bool):
        st = "disabled" if busy else "normal"
        self.btn_fetch_hd.configure(state=st)
        self.btn_platforms.configure(state=st)
        self.btn_upscale.configure(state=st)
        self.btn_restore.configure(state=st)
        if busy or len(self._online_candidates) <= 1:
            self.btn_next_hd.configure(state="disabled")
        else:
            self.btn_next_hd.configure(state="normal")
        if busy or not self._online_candidates:
            self.btn_gallery.configure(state="disabled")
        else:
            self.btn_gallery.configure(state="normal")

    def _apply_eyecatch(self, path: Path, status_text: str):
        self.eyecatch_path = path
        self.fallback_pil_img = None
        try:
            self._current_visual_sig = cover_hd.image_visual_signature(path)
        except Exception:
            self._current_visual_sig = None
        self.composer.set_eyecatch(path)
        rec_zoom = round(self.composer.recommended_zoom, 2)
        self._set_vars(0.0, 0.0, rec_zoom)
        self.status_var.set(status_text)
        self._render_preview(fast=False)

    def _load_song(self, idx: int):
        from PIL import Image

        self._load_gen += 1
        self.index = idx
        self.song_combo.current(idx)
        self.counter_var.set(f"{idx + 1} / {len(self.songs)}")
        self._online_candidates = []
        self._online_cand_idx = -1
        self.btn_next_hd.configure(text="换一张", state="disabled")
        self.btn_gallery.configure(text="全部候选", state="disabled")

        info = self.songs[idx]
        title, singer, local_eye = _find_song_source(
            info, [], self.pack_dir, self.discstock_cache, addsong_dir=self.addsong_dir
        )
        self.title_var.set(title)
        self.singer_var.set(singer)
        self.local_eyecatch_path = local_eye
        self.fallback_pil_img = None
        self.composer.set_text(title, singer)

        # Prefer already-cached online HD cover if user previously fetched one
        cached_hd = cover_hd.cached_online_cover_path(info["sid"])
        if cached_hd is not None:
            hd_path, meta = cached_hd
            src = meta.get("source", "在线高清")
            sz = meta.get("size", "")
            self._apply_eyecatch(hd_path, f"{info['sid']}: 已加载高清封面 ({src} {sz})".strip())
            return

        if local_eye is not None and local_eye.is_file():
            self._apply_eyecatch(local_eye, f"{info['sid']}: 已加载原底图 {local_eye.name}")
        else:
            self.eyecatch_path = None
            self.composer.set_eyecatch(None)
            self._set_vars(0.0, 0.0, 1.0)
            song = ct.Song(info["main_pak"])
            self.fallback_pil_img = Image.open(BytesIO(song.export_cover_png())).convert("RGBA")
            self.status_var.set(f"{info['sid']}: 未找到原底图，显示当前 pak 封面（可点击“搜高清封面”或“本地选图”）")
            self._render_preview(fast=False)

    def _fetch_online_cover(self):
        info = self.songs[self.index]
        sid = info["sid"]
        title = self.title_var.get().strip() or sid
        singer = self.singer_var.get().strip()
        gen = self._load_gen
        active = cover_hd.load_enabled_platforms()
        if not active:
            messagebox.showwarning("未选择平台", "请先点击“平台”勾选至少 1 个搜索平台。")
            return
        self._refresh_platform_btn(active)

        self._set_hd_buttons_state(True)
        self.status_var.set(f"正在 {len(active)} 个已选平台搜索: {title} - {singer} ...")

        def worker():
            unique_items = cover_hd.fetch_unique_online_covers(
                sid,
                title,
                singer,
                max_unique=None,
                min_dim=450,
                include_web=bool(active & cover_hd.WEB_PLATFORM_IDS),
                enabled_platforms=active,
            )

            def finish():
                if gen != self._load_gen:
                    return
                self._online_candidates = unique_items
                self._set_hd_buttons_state(False)
                if not unique_items:
                    self._online_cand_idx = -1
                    self.btn_next_hd.configure(text="换一张", state="disabled")
                    self.btn_gallery.configure(text="全部候选", state="disabled")
                    self.status_var.set(f"{sid}: 在所选平台未搜到匹配的高清封面，可调整平台筛选或点击“4倍超清放大”")
                    return

                self._select_candidate(0)

            self.root.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    def _select_candidate(self, idx: int):
        if not self._online_candidates or idx < 0 or idx >= len(self._online_candidates):
            return
        info = self.songs[self.index]
        sid = info["sid"]
        total = len(self._online_candidates)
        self._online_cand_idx = idx
        item = self._online_candidates[idx]
        img_path: Path = item["_path"]
        w, h = item["_size"]
        t_lbl = item.get("tier_label", "")
        meta = {
            "platform": item.get("platform", ""),
            "source": item["source"],
            "tier_label": t_lbl,
            "track": item["track"],
            "artist": item["artist"],
            "album": item["album"],
            "url": item["url"],
            "size": f"{w}x{h}",
        }
        cover_hd.save_online_cover_choice(sid, img_path, meta)
        if total > 1:
            self.btn_next_hd.configure(text=f"换一张 ({idx + 1}/{total})", state="normal")
        else:
            self.btn_next_hd.configure(text="仅1张", state="disabled")
        self.btn_gallery.configure(text=f"全部候选 ({total})", state="normal")
        tag = f"[{t_lbl}] " if t_lbl else ""
        self._apply_eyecatch(
            img_path,
            f"{sid}: 第 {idx + 1}/{total} 张 | {tag}{item['source']} {w}x{h} ({item['album'] or item['track']} - {item['artist']})",
        )

    def _next_online_cover(self):
        if len(self._online_candidates) <= 1:
            return
        next_idx = (self._online_cand_idx + 1) % len(self._online_candidates)
        self._select_candidate(next_idx)

    def _open_gallery(self):
        """Show ALL deduplicated online cover candidates with instant platform filter tabs."""
        from PIL import Image, ImageOps, ImageTk

        if not self._online_candidates:
            return
        items = list(self._online_candidates)
        sid = self.songs[self.index]["sid"]

        win = tk.Toplevel(self.root)
        win.title(f"全部候选高清封面 — {sid}（共 {len(items)} 张，点击任意图片应用）")
        win.geometry("860x640")
        win.minsize(680, 480)

        # Platform filter bar at top of gallery
        filter_bar = ttk.Frame(win)
        filter_bar.pack(fill="x", padx=8, pady=(6, 4))
        ttk.Label(filter_bar, text="按平台筛选:").pack(side="left", padx=(0, 6))

        counts_by_pid: dict[str, int] = {}
        for it in items:
            pid = it.get("platform") or "other"
            counts_by_pid[pid] = counts_by_pid.get(pid, 0) + 1

        filter_options: list[tuple[str, str]] = [("all", f"全部 ({len(items)})")]
        for pid, lbl, _cat in cover_hd.PLATFORMS:
            if pid in counts_by_pid:
                short_lbl = lbl.split(" (")[0].replace("Apple Music / ", "")
                filter_options.append((pid, f"{short_lbl} ({counts_by_pid[pid]})"))

        filter_var = tk.StringVar(value="all")
        tab_wrap = ttk.Frame(filter_bar)
        tab_wrap.pack(side="left", fill="x", expand=True)

        outer = ttk.Frame(win)
        outer.pack(fill="both", expand=True)
        canvas = tk.Canvas(outer, bg="#1f1f1f", highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg="#1f1f1f")
        inner_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=vsb.set)
        canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        def _on_cfg(_e):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _on_canvas_cfg(e):
            canvas.itemconfig(inner_id, width=e.width)

        inner.bind("<Configure>", _on_cfg)
        canvas.bind("<Configure>", _on_canvas_cfg)

        def _on_wheel(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

        win.bind("<MouseWheel>", _on_wheel)

        # Pre-render thumbnails once so switching platform filter is instant
        thumb_sz = (182, 136)
        photos_by_idx: dict[int, object] = {}
        win._thumb_photos = []
        for i, item in enumerate(items):
            try:
                with Image.open(item["_path"]) as im:
                    thumb = ImageOps.contain(im.convert("RGB"), thumb_sz, Image.LANCZOS)
                photo = ImageTk.PhotoImage(thumb, master=win)
                photos_by_idx[i] = photo
                win._thumb_photos.append(photo)
            except Exception:
                photos_by_idx[i] = None

        def _pick(choice_idx: int):
            self._select_candidate(choice_idx)
            win.destroy()

        def _render_grid():
            for child in inner.winfo_children():
                child.destroy()
            want_pid = filter_var.get()
            filtered = [
                (i, it) for i, it in enumerate(items)
                if want_pid == "all" or (it.get("platform") or "other") == want_pid
            ]
            cols = 4
            for pos, (orig_i, item) in enumerate(filtered):
                r, c = divmod(pos, cols)
                is_cur = (orig_i == self._online_cand_idx)
                card = tk.Frame(
                    inner,
                    bg="#2d3b4e" if is_cur else "#2b2b2b",
                    highlightthickness=2 if is_cur else 1,
                    highlightbackground="#d86bff" if is_cur else "#444",
                    padx=5,
                    pady=5,
                )
                card.grid(row=r, column=c, padx=6, pady=6, sticky="nsew")
                inner.columnconfigure(c, weight=1)

                w, h = item["_size"]
                t_lbl = item.get("tier_label", "")
                caption = f"#{orig_i + 1} [{t_lbl}] {item['source']}\n{w}x{h} | {(item['album'] or item['track'])[:18]}"

                photo = photos_by_idx.get(orig_i)
                if photo is not None:
                    lbl_img = tk.Label(card, image=photo, bg=card["bg"], cursor="hand2")
                    lbl_img.pack()
                    lbl_img.bind("<Button-1>", lambda _e, idx=orig_i: _pick(idx))

                lbl_txt = tk.Label(
                    card,
                    text=caption,
                    fg="#f0f0f0",
                    bg=card["bg"],
                    font=("Microsoft YaHei UI", 8),
                    justify="center",
                    cursor="hand2",
                )
                lbl_txt.pack(pady=(4, 0))
                lbl_txt.bind("<Button-1>", lambda _e, idx=orig_i: _pick(idx))
                card.bind("<Button-1>", lambda _e, idx=orig_i: _pick(idx))
            canvas.yview_moveto(0.0)

        # Render filter radio-style pills (wrapping neatly across rows if many platforms)
        for idx_opt, (pid, text) in enumerate(filter_options):
            rr, cc = divmod(idx_opt, 6)
            rb = ttk.Radiobutton(
                tab_wrap,
                text=text,
                value=pid,
                variable=filter_var,
                command=_render_grid,
            )
            rb.grid(row=rr, column=cc, sticky="w", padx=4, pady=2)

        _render_grid()

    def _upscale_current(self):
        src = self.eyecatch_path or self.local_eyecatch_path
        if src is None or not src.is_file():
            messagebox.showinfo("提示", "当前没有可放大的底图，请先选择底图或搜高清封面。")
            return
        info = self.songs[self.index]
        sid = info["sid"]
        gen = self._load_gen
        self._set_hd_buttons_state(True)
        self.status_var.set(f"正在 4 倍超清放大 ({cover_hd.upscale_engine_name()}) ...")

        def worker():
            from PIL import Image

            try:
                up_path, engine = cover_hd.upscale_4x_file(src)
                with Image.open(up_path) as im:
                    w, h = im.size
                err = None
            except Exception as exc:
                up_path, engine, w, h, err = None, "", 0, 0, exc

            def finish():
                if gen != self._load_gen:
                    return
                self._set_hd_buttons_state(False)
                if err is not None or up_path is None:
                    self.status_var.set(f"{sid}: 4倍放大失败: {err}")
                    return
                self._apply_eyecatch(up_path, f"{sid}: 已完成 {engine} ({w}x{h})")

            self.root.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    def _restore_local(self):
        info = self.songs[self.index]
        if self.local_eyecatch_path is None or not self.local_eyecatch_path.is_file():
            messagebox.showinfo("提示", "未找到该歌曲对应的 1代 原底图。")
            return
        self._apply_eyecatch(
            self.local_eyecatch_path,
            f"{info['sid']}: 已恢复 1代原底图 {self.local_eyecatch_path.name}",
        )

    def _reset_pos(self):
        rec_zoom = round(self.composer.recommended_zoom, 2) if self.eyecatch_path else 1.0
        self._set_vars(0.0, 0.0, rec_zoom)
        self._render_preview(fast=False)

    def _pick_image(self):
        path = filedialog.askopenfilename(
            title="选择封面底图",
            filetypes=[("图片文件", "*.png;*.jpg;*.jpeg;*.bmp;*.webp"), ("所有文件", "*.*")],
        )
        if path:
            p = Path(path)
            self._apply_eyecatch(p, f"已选择本地底图: {p.name}")

    def _open_web_search(self, engine: str):
        info = self.songs[self.index]
        title = self.title_var.get().strip() or info["sid"]
        singer = self.singer_var.get().strip()
        queries, want_titles, want_singers = cover_hd._build_query_plan(title, singer)
        q_t = want_titles[0] if want_titles else title
        q_s = want_singers[0] if want_singers else singer
        if engine == "google":
            kw = f"{q_t} {q_s} album cover".strip()
            url = "https://www.google.com/search?" + urllib.parse.urlencode({"q": kw, "udm": "2"})
            label = "谷歌图片"
        else:
            kw = f"{title} {q_s} 专辑封面".strip()
            url = "https://image.baidu.com/search/index?" + urllib.parse.urlencode({"tn": "baiduimage", "word": kw})
            label = "百度图片"
        webbrowser.open(url)
        self.status_var.set(f"已在浏览器打开{label}（右键“复制图片”后回到此处按 Ctrl+V 即可直接粘贴）")

    def _on_ctrl_v(self, event):
        # Allow normal text paste when focus is inside an Entry widget
        if isinstance(event.widget, (tk.Entry, ttk.Entry)):
            return None
        self._paste_clipboard_image()
        return "break"

    def _paste_clipboard_image(self):
        from PIL import Image, ImageGrab

        try:
            clip = ImageGrab.grabclipboard()
        except Exception as exc:
            messagebox.showerror("粘贴失败", f"无法读取剪贴板：{exc}")
            return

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
            messagebox.showinfo("剪贴板无图片", "剪贴板中没有图片。请在浏览器图片上右键“复制图片”后再粘贴。")
            return

        info = self.songs[self.index]
        sid = info["sid"]
        paste_dir = cover_hd.HD_CACHE_DIR / "pasted"
        paste_dir.mkdir(parents=True, exist_ok=True)
        out_path = paste_dir / f"{sid}_{int(time.time())}.png"
        img.save(out_path, format="PNG")
        w, h = img.size
        cover_hd.save_online_cover_choice(sid, out_path, {
            "platform": "clipboard",
            "source": "剪贴板粘贴",
            "tier_label": "手动选图",
            "track": self.title_var.get().strip() or sid,
            "artist": self.singer_var.get().strip(),
            "album": "手动粘贴",
            "url": "",
            "size": f"{w}x{h}",
        })
        self._apply_eyecatch(out_path, f"{sid}: 已从剪贴板粘贴图片 ({w}x{h})")

    def _schedule_render(self, fast: bool = True):
        if self._render_after_id is not None:
            return
        self._render_after_id = self.root.after(14, lambda: self._flush_render(fast))

    def _flush_render(self, fast: bool):
        self._render_after_id = None
        self._render_preview(fast=fast)

    def _on_slider_move(self, _val):
        if self._suppress_scale_cb:
            return
        self._schedule_render(fast=True)

    def _on_text_change(self, _event):
        if self._text_after_id is not None:
            self.root.after_cancel(self._text_after_id)
        self._text_after_id = self.root.after(120, self._flush_text)

    def _flush_text(self):
        self._text_after_id = None
        self.composer.set_text(self.title_var.get(), self.singer_var.get())
        self._render_preview(fast=False)

    def _on_drag_start(self, event):
        self.drag_start = (event.x, event.y, self.offset_x.get(), self.offset_y.get())

    def _on_drag_move(self, event):
        if not self.drag_start or self.eyecatch_path is None:
            return
        sx, sy, ox, oy = self.drag_start
        factor = max(1, self.zoom_view.get())
        self._set_vars(
            round(ox + (event.x - sx) / factor),
            round(oy + (event.y - sy) / factor),
            self.scale_val.get(),
        )
        self._schedule_render(fast=True)

    def _on_drag_end(self, _event):
        if self.drag_start is not None:
            self.drag_start = None
            self._render_preview(fast=False)

    def _on_wheel(self, event):
        if self.eyecatch_path is None:
            return
        step = 0.05 if event.delta > 0 else -0.05
        val = max(0.25, min(4.0, round(self.scale_val.get() + step, 2)))
        self._set_vars(self.offset_x.get(), self.offset_y.get(), val)
        self._schedule_render(fast=True)

    def _render_preview(self, fast: bool = False):
        from PIL import Image, ImageTk

        factor = max(1, self.zoom_view.get())
        if self.eyecatch_path is not None and self.eyecatch_path.is_file():
            disp = self.composer.render_preview_image(
                scale_factor=factor,
                offset_x=self.offset_x.get(),
                offset_y=self.offset_y.get(),
                zoom=self.scale_val.get(),
                fast=fast,
                ambient_fill=self.ambient_fill.get(),
            )
        elif self.fallback_pil_img is not None:
            disp = (
                self.fallback_pil_img
                if factor == 1
                else self.fallback_pil_img.resize((540 * factor, 116 * factor), Image.LANCZOS)
            )
        else:
            return

        self.preview_photo = ImageTk.PhotoImage(disp, master=self.root)
        self.canvas.configure(width=540 * factor, height=116 * factor)
        assert self.canvas_img_id is not None
        self.canvas.itemconfig(self.canvas_img_id, image=self.preview_photo)

    def _save_pak(self):
        info = self.songs[self.index]
        try:
            if self.eyecatch_path is not None and self.eyecatch_path.is_file():
                self.composer.set_text(self.title_var.get(), self.singer_var.get())
                png = self.composer.render_png(
                    offset_x=self.offset_x.get(),
                    offset_y=self.offset_y.get(),
                    zoom=self.scale_val.get(),
                    fast=False,
                    ambient_fill=self.ambient_fill.get(),
                )
            elif self.fallback_pil_img is not None:
                buf = BytesIO()
                self.fallback_pil_img.save(buf, format="PNG")
                png = buf.getvalue()
            else:
                return

            self.current_png = png
            song = ct.Song(info["main_pak"])
            song.replace_cover(png)
            song.save_pair(info["main_pak"], as_pak=True)
            cover_out = info["dir"] / f"{info['main_pak'].stem}_cover.png"
            try:
                cover_out.write_bytes(png)
            except OSError:
                pass
            self.status_var.set(f"[已保存] {info['preview_pak'].name} 与 {cover_out.name}")
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc))


def launch_cover_editor(
    target: Path,
    pack_dir: Path | None = None,
    addsong_dir: Path | None = None,
    initial_sid: str | None = None,
) -> None:
    root = tk.Tk()
    CoverEditorApp(
        root,
        target,
        pack_dir=pack_dir,
        addsong_dir=addsong_dir,
        initial_sid=initial_sid,
    )
    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python cover_editor.py <TopStar2_Music_or_SongDir>")
        raise SystemExit(1)
    launch_cover_editor(Path(sys.argv[1]))
