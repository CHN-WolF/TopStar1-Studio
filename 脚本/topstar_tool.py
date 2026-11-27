#!/usr/bin/env python3
"""Unified entry point: launch desktop UI on double-click, or one-step convert on drop."""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import app_ui  # noqa: E402
import extract_topstar1_pak as ts1pak  # noqa: E402
import topstar1_to_topstar2 as ts2  # noqa: E402


def _is_t2_song_or_root(path: Path) -> bool:
    if not path.is_dir():
        return False
    if any(path.glob("preview_*.pak")):
        return True
    return any(child.is_dir() and any(child.glob("preview_*.pak")) for child in path.iterdir())


def convert_any(target: Path, pack_hint: Path | None = None) -> int:
    target = target.resolve()
    if _is_t2_song_or_root(target) and not ts2.is_official_pack_dir(target) and not ts2.is_extracted_official_dir(target):
        try:
            import webview  # noqa: F401
            import webui_app

            webui_app.launch_app(initial_studio_target=target)
        except ImportError:
            from cover_editor import launch_cover_editor

            launch_cover_editor(target, pack_dir=pack_hint)
        return 0

    if ts2._needs_extract_first(target):
        out_extracted = (target.parent if target.is_file() else target) / "topstar1_extracted"
        paks = ts1pak._collect_paks(target)
        if not paks:
            print(f"[fail] 未找到 .pak 文件: {target}", file=sys.stderr)
            return 1
        print(f"== 解包 {len(paks)} 个 pak 到 {out_extracted}（保留中间文件）==")
        for pak in paks:
            print(f"  解包: {pak.name}")
            ts1pak.extract_archive(pak, out_extracted, list_only=False)
        print("\n== 打包为 2 代歌曲 ==")
        argv = [str(out_extracted)]
        if pack_hint is not None:
            argv.extend(["--pack", str(pack_hint)])
        return ts2.main(argv)

    argv = [str(target)]
    if pack_hint is not None:
        argv.extend(["--pack", str(pack_hint)])
    return ts2.main(argv)


def _clear_deps_stamp() -> None:
    import os

    local = os.environ.get("LOCALAPPDATA")
    if local:
        stamp = Path(local) / "TopStar1Studio" / "deps_ok.txt"
        try:
            if stamp.is_file():
                stamp.unlink()
        except OSError:
            pass


def _show_error_box(title: str, text: str) -> None:
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, text, title, 0x10)
    except Exception:
        pass


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        try:
            app_ui.launch_app()
        except ImportError as exc:
            _clear_deps_stamp()
            _show_error_box(
                "TopStar1 Studio",
                f"缺少依赖组件 ({exc})，已重置环境缓存。\n请重新双击 TopStar1 Studio.bat 自动补装依赖。",
            )
            return 1
        except Exception as exc:
            import traceback

            err_log = SCRIPT_DIR / "last_error.log"
            try:
                err_log.write_text(traceback.format_exc(), encoding="utf-8")
            except OSError:
                pass
            _show_error_box("TopStar1 Studio 启动失败", f"{exc}\n\n详细日志已保存到：{err_log}")
            return 1
        return 0

    cfg = app_ui.load_config()
    t1_root = Path(cfg["t1_root"]) if cfg.get("t1_root") else None
    pack_hint, _ = app_ui.resolve_t1_subdirs(t1_root)

    rc = 0
    for item in args:
        print(f"\n== {Path(item).name} ==")
        if convert_any(Path(item), pack_hint=pack_hint) != 0:
            rc = 1
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
