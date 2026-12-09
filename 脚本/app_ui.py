#!/usr/bin/env python3
"""Minimal three-step desktop UI for TopStar1 -> TopStar2 conversion."""
from __future__ import annotations

import json
import queue
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

SCRIPT_DIR = Path(__file__).resolve().parent
TOOL_ROOT = SCRIPT_DIR.parent
CONFIG_PATH = SCRIPT_DIR / "tool_config.json"

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import cover_hd  # noqa: E402
import extract_topstar1_pak as ts1pak  # noqa: E402
import topstar1_to_topstar2 as ts2  # noqa: E402
from cover_editor import CoverEditorApp, open_platform_filter_dialog  # noqa: E402


def load_config() -> dict:
    if CONFIG_PATH.is_file():
        try:
            return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_config(cfg: dict) -> None:
    merged = load_config()
    merged.update(cfg)
    CONFIG_PATH.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")


def resolve_t1_subdirs(t1_root: Path | None) -> tuple[Path | None, Path | None]:
    """Identify Pack and Addsong strictly inside the user-selected TopStar1 folder."""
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
    """Identify Music folder strictly inside the user-selected TopStar2 folder."""
    if t2_root is None or not t2_root.is_dir():
        return None
    t2_root = t2_root.resolve()
    if t2_root.name.lower() == "music":
        return t2_root
    for name in ("Music", "music"):
        cand = t2_root / name
        if cand.is_dir():
            return cand
    # Allow direct selection of a folder containing <sid>/<sid>.pak
    for child in t2_root.iterdir():
        if child.is_dir() and any(child.glob("preview_*.pak")):
            return t2_root
    return None


def scan_songs(t1_root: Path | None, t2_music: Path | None) -> list[dict]:
    """Scan official Pack and Addsong songs and compare against TopStar2 Music."""
    pack_dir, addsong_dir = resolve_t1_subdirs(t1_root)
    existing_ids: set[str] = set()
    if t2_music is not None and t2_music.is_dir():
        for child in t2_music.iterdir():
            if child.is_dir() and any(child.glob("*.pak")):
                existing_ids.add(child.name.lower())

    rows: list[dict] = []
    if pack_dir is not None:
        try:
            for meta in ts2.read_discstock(pack_dir):
                sid = meta["id"]
                exists = sid.lower() in existing_ids
                rows.append({
                    "key": f"pack:{sid.lower()}",
                    "sid": sid,
                    "title": meta["title"],
                    "singer": meta["singer"],
                    "source": "官方Pack",
                    "kind": "pack",
                    "pack_dir": pack_dir,
                    "exists": exists,
                    "checked": False,
                })
        except Exception:
            pass

    extracted_cache = TOOL_ROOT / "topstar1_extracted"
    if addsong_dir is not None:
        for pak in sorted(addsong_dir.glob("*.pak")):
            if pak.stem.lower() == "copyright":
                continue
            sid = ts2.sanitize_song_id(pak.stem)
            exists = sid.lower() in existing_ids
            title = pak.stem
            singer = ""
            cached_dir = ts2.find_matching_song_dir(extracted_cache, pak.stem)
            if cached_dir is not None and ts2._has_info_csv(cached_dir):
                try:
                    info = ts2.parse_info_csv_bytes(ts2._info_csv_path(cached_dir).read_bytes())
                    title = info.get("title") or title
                    singer = info.get("singer") or singer
                except Exception:
                    pass
            if not singer:
                pak_title, pak_singer = ts2.read_addsong_pak_meta(pak)
                if pak_title:
                    title = pak_title
                if pak_singer:
                    singer = pak_singer
            rows.append({
                "key": f"add:{pak.name.lower()}",
                "sid": sid,
                "title": title,
                "singer": singer,
                "source": "Addsong",
                "kind": "addsong",
                "pak_path": pak,
                "exists": exists,
                "checked": False,
            })
    return rows


class TopStarApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("TopStar1 Studio")
        self.root.geometry("860x620")
        self.root.minsize(760, 520)

        self.cfg = load_config()
        self.t1_root_var = tk.StringVar(value=self.cfg.get("t1_root", ""))
        self.t2_root_var = tk.StringVar(value=self.cfg.get("t2_root", ""))
        self.t1_info_var = tk.StringVar(value="")
        self.t2_info_var = tk.StringVar(value="")
        self.search_var = tk.StringVar(value="")
        self.sel_info_var = tk.StringVar(value="已勾选: 0 首")
        self.status_var = tk.StringVar(value="请选择 1代 和 2代 游戏目录")
        self.progress_var = tk.DoubleVar(value=0.0)

        self.all_songs: list[dict] = []
        self.visible_songs: list[dict] = []
        self.worker_thread: threading.Thread | None = None
        self.msg_queue: queue.Queue = queue.Queue()
        self.show_log = tk.BooleanVar(value=False)
        self.use_online_hd = tk.BooleanVar(value=bool(self.cfg.get("use_online_hd", True)))
        self.use_upscale_4x = tk.BooleanVar(value=bool(self.cfg.get("use_upscale_4x", True)))

        self._build_ui()
        self._refresh_all()
        self.root.after(100, self._poll_queue)

    def _build_ui(self):
        pad = {"padx": 10, "pady": 6}

        # Step 1: Directories
        dir_frame = ttk.LabelFrame(self.root, text="第 1 步：选择游戏目录（自动识别内部 Pack / Addsong / Music）")
        dir_frame.pack(fill="x", **pad)
        dir_frame.columnconfigure(1, weight=1)

        ttk.Label(dir_frame, text="1代游戏目录:").grid(row=0, column=0, sticky="w", padx=8, pady=4)
        ttk.Entry(dir_frame, textvariable=self.t1_root_var, state="readonly").grid(row=0, column=1, sticky="ew", padx=4, pady=4)
        ttk.Button(dir_frame, text="选择目录...", command=self._pick_t1).grid(row=0, column=2, padx=8, pady=4)
        ttk.Label(dir_frame, textvariable=self.t1_info_var, foreground="#555").grid(row=1, column=1, columnspan=2, sticky="w", padx=4)

        ttk.Label(dir_frame, text="2代游戏目录:").grid(row=2, column=0, sticky="w", padx=8, pady=4)
        ttk.Entry(dir_frame, textvariable=self.t2_root_var, state="readonly").grid(row=2, column=1, sticky="ew", padx=4, pady=4)
        ttk.Button(dir_frame, text="选择目录...", command=self._pick_t2).grid(row=2, column=2, padx=8, pady=4)
        ttk.Label(dir_frame, textvariable=self.t2_info_var, foreground="#555").grid(row=3, column=1, columnspan=2, sticky="w", padx=4, pady=(0, 4))

        # Step 2: Song list
        list_frame = ttk.LabelFrame(self.root, text="第 2 步：勾选需要转换的歌曲（点击行首复选框切换勾选）")
        list_frame.pack(fill="both", expand=True, **pad)

        toolbar = ttk.Frame(list_frame)
        toolbar.pack(fill="x", padx=8, pady=6)
        ttk.Label(toolbar, text="搜索:").pack(side="left")
        search_entry = ttk.Entry(toolbar, textvariable=self.search_var, width=24)
        search_entry.pack(side="left", padx=(4, 10))
        search_entry.bind("<KeyRelease>", lambda _e: self._apply_filter())

        ttk.Button(toolbar, text="仅选未转换", command=self._select_missing).pack(side="left", padx=2)
        ttk.Button(toolbar, text="仅选已存在", command=self._select_existing).pack(side="left", padx=2)
        ttk.Button(toolbar, text="全选", command=lambda: self._set_all_checked(True)).pack(side="left", padx=2)
        ttk.Button(toolbar, text="取消全选", command=lambda: self._set_all_checked(False)).pack(side="left", padx=2)
        ttk.Button(toolbar, text="刷新列表", command=self._refresh_all).pack(side="right")
        ttk.Label(toolbar, textvariable=self.sel_info_var, foreground="#555").pack(side="right", padx=(0, 10))

        tree_wrap = ttk.Frame(list_frame)
        tree_wrap.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        cols = ("checked", "sid", "title", "singer", "source", "status")
        self.tree = ttk.Treeview(tree_wrap, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("checked", text="选")
        self.tree.heading("sid", text="歌曲 ID")
        self.tree.heading("title", text="歌名")
        self.tree.heading("singer", text="歌手")
        self.tree.heading("source", text="来源")
        self.tree.heading("status", text="状态")

        self.tree.column("checked", width=42, anchor="center", stretch=False)
        self.tree.column("sid", width=160, anchor="w")
        self.tree.column("title", width=210, anchor="w")
        self.tree.column("singer", width=150, anchor="w")
        self.tree.column("source", width=90, anchor="center")
        self.tree.column("status", width=100, anchor="center")

        vsb = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Button-1>", self._on_tree_click)
        self.tree.bind("<space>", self._on_tree_space)

        # Step 3: Actions & progress
        act_frame = ttk.LabelFrame(self.root, text="第 3 步：执行操作")
        act_frame.pack(fill="x", **pad)

        btn_row = ttk.Frame(act_frame)
        btn_row.pack(fill="x", padx=8, pady=6)
        self.btn_convert = ttk.Button(btn_row, text="转换选中到 2代 Music", command=self._start_convert)
        self.btn_convert.pack(side="left", padx=(0, 8))
        self.btn_rebuild_cover = ttk.Button(btn_row, text="仅重生成选中歌曲封面", command=self._start_rebuild_covers)
        self.btn_rebuild_cover.pack(side="left", padx=(0, 8))
        self.btn_export = ttk.Button(btn_row, text="导出为 1代标准单曲", command=self._start_export)
        self.btn_export.pack(side="left", padx=(0, 8))
        self.btn_cover = ttk.Button(btn_row, text="封面微调预览...", command=self._open_cover_editor)
        self.btn_cover.pack(side="left")

        ttk.Checkbutton(btn_row, text="显示详细日志", variable=self.show_log, command=self._toggle_log).pack(side="right")

        hd_row = ttk.Frame(act_frame)
        hd_row.pack(fill="x", padx=8, pady=(0, 6))
        ttk.Checkbutton(
            hd_row, text="联网获取高清封面（优先官方专辑图）",
            variable=self.use_online_hd, command=self._save_hd_options,
        ).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(
            hd_row, text=f"无高清时自动 4倍超清放大（{cover_hd.upscale_engine_name()}）",
            variable=self.use_upscale_4x, command=self._save_hd_options,
        ).pack(side="left")
        self.btn_platforms = ttk.Button(hd_row, text="", command=self._open_platform_filter)
        self.btn_platforms.pack(side="right")
        self._refresh_platform_btn()

        prog_row = ttk.Frame(act_frame)
        prog_row.pack(fill="x", padx=8, pady=(0, 6))
        self.progress = ttk.Progressbar(prog_row, variable=self.progress_var, maximum=100)
        self.progress.pack(fill="x")
        ttk.Label(prog_row, textvariable=self.status_var).pack(anchor="w", pady=(4, 0))

        self.log_box = tk.Text(self.root, height=8, state="disabled", bg="#1e1e1e", fg="#dcdcdc")

    def _refresh_platform_btn(self, enabled: set[str] | None = None):
        active = cover_hd.load_enabled_platforms() if enabled is None else enabled
        total = len(cover_hd.ALL_PLATFORM_IDS)
        self.btn_platforms.configure(text=f"搜索平台筛选 ({len(active)}/{total})...")

    def _open_platform_filter(self):
        open_platform_filter_dialog(self.root, on_saved=self._refresh_platform_btn)

    def _save_hd_options(self):
        self.cfg["use_online_hd"] = bool(self.use_online_hd.get())
        self.cfg["use_upscale_4x"] = bool(self.use_upscale_4x.get())
        save_config(self.cfg)

    def _toggle_log(self):
        if self.show_log.get():
            self.log_box.pack(fill="x", padx=10, pady=(0, 8))
        else:
            self.log_box.pack_forget()

    def _append_log(self, text: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _pick_t1(self):
        chosen = filedialog.askdirectory(
            title="选择 1代游戏根目录（或 Pack / Addsong 目录）",
            initialdir=self.t1_root_var.get() or str(TOOL_ROOT.parent),
        )
        if chosen:
            self.t1_root_var.set(str(Path(chosen).resolve()))
            self.cfg["t1_root"] = self.t1_root_var.get()
            save_config(self.cfg)
            self._refresh_all()

    def _pick_t2(self):
        chosen = filedialog.askdirectory(
            title="选择 2代游戏根目录（或 Music 目录）",
            initialdir=self.t2_root_var.get() or str(TOOL_ROOT.parent),
        )
        if chosen:
            self.t2_root_var.set(str(Path(chosen).resolve()))
            self.cfg["t2_root"] = self.t2_root_var.get()
            save_config(self.cfg)
            self._refresh_all()

    def _refresh_all(self):
        t1 = Path(self.t1_root_var.get()) if self.t1_root_var.get() else None
        t2 = Path(self.t2_root_var.get()) if self.t2_root_var.get() else None
        pack_dir, add_dir = resolve_t1_subdirs(t1)
        t2_music = resolve_t2_music_dir(t2)

        parts1 = []
        if pack_dir:
            parts1.append(f"官方Pack: {pack_dir.name}")
        if add_dir:
            parts1.append(f"Addsong: {add_dir.name}")
        self.t1_info_var.set(" | ".join(parts1) if parts1 else "未识别到 Pack 或 Addsong（请重新选择 1代目录）")
        self.t2_info_var.set(f"目标输出: {t2_music}" if t2_music else "未识别到 Music 目录（请重新选择 2代目录）")

        self.all_songs = scan_songs(t1, t2_music)
        self._apply_filter()

        missing_cnt = sum(1 for r in self.all_songs if not r["exists"])
        exist_cnt = sum(1 for r in self.all_songs if r["exists"])
        self.status_var.set(f"共扫描到 {len(self.all_songs)} 首（未转换 {missing_cnt}，2代已存在 {exist_cnt}）")

    def _update_selection_count(self):
        cnt = sum(1 for r in self.all_songs if r["checked"])
        self.sel_info_var.set(f"已勾选: {cnt} 首")

    def _apply_filter(self):
        kw = self.search_var.get().strip().lower()
        self.visible_songs = [
            r for r in self.all_songs
            if not kw or kw in r["sid"].lower() or kw in r["title"].lower() or kw in r["singer"].lower()
        ]
        self.tree.delete(*self.tree.get_children())
        for r in self.visible_songs:
            mark = "☑" if r["checked"] else "☐"
            status = "2代已存在" if r["exists"] else "未转换"
            self.tree.insert("", "end", iid=r["key"], values=(mark, r["sid"], r["title"], r["singer"], r["source"], status))
        self._update_selection_count()

    def _toggle_row(self, iid: str):
        for r in self.all_songs:
            if r["key"] == iid:
                r["checked"] = not r["checked"]
                mark = "☑" if r["checked"] else "☐"
                if self.tree.exists(iid):
                    self.tree.set(iid, "checked", mark)
                self._update_selection_count()
                break

    def _on_tree_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        col = self.tree.identify_column(event.x)
        if region == "heading" and col == "#1":
            all_vis_checked = bool(self.visible_songs) and all(r["checked"] for r in self.visible_songs)
            self._set_all_checked(not all_vis_checked)
            return
        if region != "cell":
            return
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        if col == "#1":
            self._toggle_row(iid)

    def _on_tree_space(self, _event):
        for iid in self.tree.selection():
            self._toggle_row(iid)
        return "break"

    def _select_missing(self):
        visible_keys = {r["key"] for r in self.visible_songs}
        for r in self.all_songs:
            r["checked"] = (r["key"] in visible_keys) and (not r["exists"])
        self._apply_filter()

    def _select_existing(self):
        visible_keys = {r["key"] for r in self.visible_songs}
        for r in self.all_songs:
            r["checked"] = (r["key"] in visible_keys) and bool(r["exists"])
        self._apply_filter()

    def _set_all_checked(self, state: bool):
        if state:
            visible_keys = {r["key"] for r in self.visible_songs}
            for r in self.all_songs:
                if r["key"] in visible_keys:
                    r["checked"] = True
        else:
            for r in self.all_songs:
                r["checked"] = False
        self._apply_filter()

    def _selected_songs(self) -> list[dict]:
        return [r for r in self.all_songs if r["checked"]]

    def _set_busy(self, busy: bool):
        state = "disabled" if busy else "normal"
        self.btn_convert.configure(state=state)
        self.btn_rebuild_cover.configure(state=state)
        self.btn_export.configure(state=state)
        self.btn_cover.configure(state=state)

    def _start_rebuild_covers(self):
        t2_music = resolve_t2_music_dir(Path(self.t2_root_var.get()) if self.t2_root_var.get() else None)
        if t2_music is None:
            messagebox.showwarning("缺少 2代目录", "请先在第 1 步选择有效的 2代游戏目录（需包含 Music 文件夹）。")
            return
        picked = [r for r in self._selected_songs() if r["exists"]]
        if not picked:
            messagebox.showinfo("提示", "请勾选至少一首“2代已存在”的歌曲来重生成封面。")
            return
        self._run_rebuild_covers_worker(picked, t2_music)

    def _run_rebuild_covers_worker(self, songs: list[dict], t2_music: Path):
        if self.worker_thread and self.worker_thread.is_alive():
            return
        self._set_busy(True)
        self.progress_var.set(0.0)
        t1_root = Path(self.t1_root_var.get()) if self.t1_root_var.get() else None
        pack_dir, _ = resolve_t1_subdirs(t1_root)
        extracted_cache = TOOL_ROOT / "topstar1_extracted"
        use_online_hd = bool(self.use_online_hd.get())
        use_upscale_4x = bool(self.use_upscale_4x.get())

        def worker():
            import chart_tool as ct
            from make_topstar2_cover import CoverComposer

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

            total = len(songs)
            failed: list[str] = []
            for idx, item in enumerate(songs, 1):
                sid = item["sid"]
                self.msg_queue.put(("status", f"({idx}/{total}) 正在重生成封面: {sid}", (idx - 1) * 100.0 / total))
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
                        pak_path: Path = item["pak_path"]
                        song_dir = ts2.find_matching_song_dir(extracted_cache, pak_path.stem)
                        info = None
                        if song_dir is not None and ts2._has_info_csv(song_dir):
                            info = ts2._read_info_csv(song_dir)
                            eye_path = ts2.find_addsong_eyecatch(song_dir, info)
                        if song_dir is None or info is None or eye_path is None:
                            # Fast partial extract: only info.csv/infor.csv + images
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

                    hd_path, src_label = cover_hd.resolve_hd_cover(
                        sid,
                        title,
                        singer,
                        eye_path,
                        use_online=use_online_hd,
                        upscale_fallback=use_upscale_4x,
                    )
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
                    self.msg_queue.put(("log", f"[封面已更新] {sid} ({src_label})"))
                except Exception as exc:
                    failed.append(sid)
                    self.msg_queue.put(("log", f"[失败] {sid}: {exc}"))
                self.msg_queue.put(("progress", idx * 100.0 / total))

            self.msg_queue.put(("done", t2_music, failed, "cover"))

        self.worker_thread = threading.Thread(target=worker, daemon=True)
        self.worker_thread.start()

    def _start_convert(self):
        t2_music = resolve_t2_music_dir(Path(self.t2_root_var.get()) if self.t2_root_var.get() else None)
        if t2_music is None:
            messagebox.showwarning("缺少 2代目录", "请先在第 1 步选择有效的 2代游戏目录（需包含 Music 文件夹）。")
            return
        picked = self._selected_songs()
        if not picked:
            messagebox.showinfo("未选择歌曲", "请先勾选至少一首歌曲。")
            return
        existing = [r["sid"] for r in picked if r["exists"]]
        if existing:
            preview = ", ".join(existing[:5]) + ("..." if len(existing) > 5 else "")
            if not messagebox.askyesno("覆盖确认", f"选中有 {len(existing)} 首在 2代 Music 中已存在（{preview}），是否覆盖？"):
                return

        self._run_worker(picked, t2_music, export_only=False)

    def _start_export(self):
        picked = [r for r in self._selected_songs() if r["kind"] == "pack"]
        if not picked:
            messagebox.showinfo("提示", "请勾选至少一首“官方Pack”歌曲来导出标准 1代单曲目录（Addsong 解包后已自带 info.csv）。")
            return
        out_root = TOOL_ROOT / "topstar1_songs"
        self._run_worker(picked, out_root, export_only=True)

    def _run_worker(self, songs: list[dict], out_root: Path, export_only: bool):
        if self.worker_thread and self.worker_thread.is_alive():
            return
        self._set_busy(True)
        self.progress_var.set(0.0)
        t1_root = Path(self.t1_root_var.get()) if self.t1_root_var.get() else None
        pack_dir, _ = resolve_t1_subdirs(t1_root)
        extracted_cache = TOOL_ROOT / "topstar1_extracted"
        use_online_hd = bool(self.use_online_hd.get())
        use_upscale_4x = bool(self.use_upscale_4x.get())

        def worker():
            donor = ts2.resolve_donor(ts2.DEFAULT_DONOR)
            template = ts2.resolve_template(ts2.DEFAULT_TEMPLATE, donor)
            catalog_by_id = {}
            if pack_dir is not None:
                catalog_by_id = {row["id"].lower(): row for row in ts2.read_discstock(pack_dir)}

            total = len(songs)
            failed: list[str] = []
            for idx, item in enumerate(songs, 1):
                sid = item["sid"]
                self.msg_queue.put(("status", f"({idx}/{total}) 正在处理: {sid}", (idx - 1) * 100.0 / total))
                try:
                    if item["kind"] == "pack":
                        meta = catalog_by_id[sid.lower()]
                        assets = ts2.assemble_official_song(item["pack_dir"], meta)
                        if not export_only:
                            hd_eye, _src = cover_hd.resolve_hd_cover(
                                sid,
                                meta["title"],
                                meta["singer"],
                                assets.get("eyecatch"),
                                use_online=use_online_hd,
                                upscale_fallback=use_upscale_4x,
                            )
                            if hd_eye is not None:
                                assets["eyecatch"] = hd_eye
                        ts2._run_official_job(assets, out_root, donor, template, export_only=export_only)
                    else:
                        pak_path: Path = item["pak_path"]
                        self.msg_queue.put(("log", f"解包 {pak_path.name} -> {extracted_cache}"))
                        ts1pak.extract_archive(pak_path, extracted_cache, list_only=False)
                        song_dir = ts2.find_matching_song_dir(extracted_cache, pak_path.stem)
                        if song_dir is None or not ts2._has_info_csv(song_dir):
                            song_dir = extracted_cache / pak_path.stem
                        hd_eye = None
                        if ts2._has_info_csv(song_dir):
                            info = ts2._read_info_csv(song_dir)
                            local_eye = ts2.find_addsong_eyecatch(song_dir, info)
                            hd_eye, _src = cover_hd.resolve_hd_cover(
                                sid,
                                info.get("title") or sid,
                                info.get("singer") or "",
                                local_eye,
                                use_online=use_online_hd,
                                upscale_fallback=use_upscale_4x,
                            )
                        ts2.convert_song(song_dir, out_root, donor, template, eyecatch_override=hd_eye)
                    self.msg_queue.put(("log", f"[完成] {sid}"))
                except Exception as exc:
                    failed.append(sid)
                    self.msg_queue.put(("log", f"[失败] {sid}: {exc}"))
                self.msg_queue.put(("progress", idx * 100.0 / total))

            self.msg_queue.put(("done", out_root, failed, export_only))

        self.worker_thread = threading.Thread(target=worker, daemon=True)
        self.worker_thread.start()

    def _poll_queue(self):
        try:
            while True:
                msg = self.msg_queue.get_nowait()
                kind = msg[0]
                if kind == "status":
                    self.status_var.set(msg[1])
                    self.progress_var.set(msg[2])
                elif kind == "progress":
                    self.progress_var.set(msg[1])
                elif kind == "log":
                    self._append_log(msg[1])
                elif kind == "done":
                    _, out_root, failed, export_only = msg
                    self._set_busy(False)
                    self._refresh_all()
                    if failed:
                        self.status_var.set(f"完成，但有 {len(failed)} 首失败: {', '.join(failed[:5])}")
                        messagebox.showwarning("部分失败", f"以下歌曲处理失败：\n{', '.join(failed)}")
                    else:
                        self.status_var.set(f"全部完成！已输出到: {out_root}")
                        if export_only == "cover":
                            label = "歌曲封面"
                        elif export_only:
                            label = "1代标准单曲"
                        else:
                            label = "2代歌曲"
                        messagebox.showinfo("完成", f"所选{label}已全部处理完成！\n输出目录：{out_root}")
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _open_cover_editor(self):
        t2_music = resolve_t2_music_dir(Path(self.t2_root_var.get()) if self.t2_root_var.get() else None)
        if t2_music is None or not t2_music.is_dir():
            chosen = filedialog.askdirectory(title="请选择 2代 Music 或单曲目录")
            if not chosen:
                return
            t2_music = Path(chosen)

        t1_root = Path(self.t1_root_var.get()) if self.t1_root_var.get() else None
        pack_dir, add_dir = resolve_t1_subdirs(t1_root)
        initial_sid: str | None = None

        sel = self.tree.selection()
        if sel:
            iid = sel[0]
            for r in self.all_songs:
                if r["key"] == iid:
                    initial_sid = r["sid"]
                    break

        try:
            win = tk.Toplevel(self.root)
            CoverEditorApp(
                win,
                t2_music,
                pack_dir=pack_dir,
                addsong_dir=add_dir,
                initial_sid=initial_sid,
            )
        except Exception as exc:
            messagebox.showerror("无法打开封面微调", str(exc))


def launch_app() -> None:
    try:
        import webview  # noqa: F401
        import webui_app

        webui_app.launch_app()
        return
    except ImportError:
        pass
    root = tk.Tk()
    TopStarApp(root)
    root.mainloop()


if __name__ == "__main__":
    launch_app()
