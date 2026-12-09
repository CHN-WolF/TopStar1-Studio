#!/usr/bin/env python3
"""Pack already extracted TopStar1 songs into TopStar2 Music pak pairs.

This script does not unpack .pak archives. Extract first with
extract_topstar1_pak.py, then pack one of:

1. Addsong-style extracted folder (info.csv next to xml/ogg/avi/png):
     topstar1_extracted/Abing Abing/...

2. Official TopStar1 Pack directory containing Pattern.pak + Script.pak
   (also uses Preview.pak, BG1/BG2.pak, Eyecatch.pak):
     <Steam>\\steamapps\\common\\TopStar1\\Pack

Converted songs are written beside topstar1_extracted:
  <same folder>\\TopStar2_Music\\<SongId>\\
    <SongId>.pak
    preview_<SongId>.pak
    <SongId>.avi
    preview_<SongId>.avi

Packing uses the donor paks and scripts shipped in this tool.
"""
from __future__ import annotations

import argparse
import csv
import re
import shutil
import sys
from pathlib import Path

import extract_topstar1_pak as ts1pak

SCRIPT_DIR = Path(__file__).resolve().parent
TOOL_ROOT = SCRIPT_DIR.parent
COMMON = TOOL_ROOT.parent


def _existing_dir(*candidates: Path) -> Path:
    for path in candidates:
        if path.is_dir():
            return path
    return candidates[0]


DEFAULT_DONOR = TOOL_ROOT / "donor" / "1234.pak"
DEFAULT_TEMPLATE = TOOL_ROOT / "donor" / "cover_template.png"
DEFAULT_PACK = _existing_dir(
    COMMON / "TopStar1" / "Pack",
    Path(r"G:\SteamLibrary\steamapps\common\TopStar1\Pack"),
)


def resolve_donor(donor: Path) -> Path:
    """Use the donor paks shipped in this tool."""
    preview = donor.with_name("preview_" + donor.name)
    if donor.is_file() and preview.is_file():
        return donor
    raise FileNotFoundError(f"donor pak missing: {donor}")


def resolve_template(template: Path, donor: Path) -> Path:
    if template.is_file():
        return template
    bundled = TOOL_ROOT / "donor" / "cover_template.png"
    if bundled.is_file():
        return bundled
    # Build once from donor cover.
    ct = _ensure_chart_tool()
    bundled.parent.mkdir(parents=True, exist_ok=True)
    song = ct.Song(donor)
    bundled.write_bytes(song.export_cover_png())
    print(f"[ok] wrote cover template -> {bundled}")
    return bundled


def _ensure_chart_tool():
    import chart_tool as ct  # noqa: WPS433
    return ct


def _decode_text(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    encs = ("utf-8-sig", "utf-8", "mbcs", "gbk", "cp949", "gb18030") if sys.platform == "win32" else ("utf-8-sig", "utf-8", "gbk", "cp949", "gb18030")
    for enc in encs:
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", errors="replace")


_INFO_FILENAMES = ("info.csv", "infor.csv")
_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tga")


def _is_mini_image(name: str) -> bool:
    stem = Path(name).stem.lower()
    return "_mini" in stem or "-mini" in stem or stem.endswith("mini")


def find_matching_song_dir(directory: Path, name: str) -> Path | None:
    """Find a song subdir matching exact/case-insensitive name or sanitized song ID."""
    hit = _find_case_insensitive_dir(directory, name)
    if hit is not None:
        return hit
    if not directory.is_dir():
        return None
    try:
        target_sid = sanitize_song_id(name).lower()
    except ValueError:
        return None
    for child in directory.iterdir():
        if not child.is_dir():
            continue
        try:
            if sanitize_song_id(child.name).lower() == target_sid:
                return child
        except ValueError:
            continue
    # Also check one nested subfolder level (e.g. extracted under Addsong/<song>/)
    for child in directory.iterdir():
        if not child.is_dir():
            continue
        sub = _find_case_insensitive_dir(child, name)
        if sub is not None and _has_info_csv(sub):
            return sub
        for grand in child.iterdir():
            if not grand.is_dir():
                continue
            try:
                if sanitize_song_id(grand.name).lower() == target_sid and _has_info_csv(grand):
                    return grand
            except ValueError:
                continue
    return None


def find_addsong_eyecatch(song_dir: Path, info: dict | None = None) -> Path | None:
    """Locate the main eyecatch image for an Addsong/exported TopStar1 song folder.

    Checks info.csv's png2 field first, then common eyecatch filename patterns,
    and finally falls back to the widest non-mini image in the folder.
    """
    if not song_dir.is_dir():
        return None
    if info is None and _has_info_csv(song_dir):
        try:
            info = _read_info_csv(song_dir)
        except Exception:
            info = None

    # 1. Exact/case-insensitive png2 entry from info.csv / infor.csv
    if info:
        raw_png2 = (info.get("png2") or "").strip()
        if raw_png2:
            candidates = [raw_png2]
            base = Path(raw_png2.replace("\\", "/")).name
            if base and base != raw_png2:
                candidates.append(base)
            for cand in candidates:
                try:
                    return _resolve(song_dir, cand)
                except FileNotFoundError:
                    pass

    # 2. Common eyecatch filename patterns (excluding mini thumbnails)
    images = [
        p for p in sorted(song_dir.iterdir())
        if p.is_file() and p.suffix.lower() in _IMAGE_EXTS
    ]
    non_mini = [p for p in images if not _is_mini_image(p.name)]

    for p in non_mini:
        if p.stem.lower().startswith("eyecatch"):
            return p
    for p in non_mini:
        if p.stem.lower().endswith("2"):
            return p

    # 3. Fallback: pick the widest non-mini image (excluding png1/png3 when others exist)
    if not non_mini:
        return None
    excluded = set()
    if info:
        for key in ("png1", "png3"):
            val = (info.get(key) or "").strip()
            if val:
                excluded.add(Path(val.replace("\\", "/")).name.lower())
    pool = [p for p in non_mini if p.name.lower() not in excluded] or non_mini

    best: Path | None = None
    best_score = (-1, -1)
    try:
        from PIL import Image
    except Exception:
        Image = None

    for p in pool:
        if Image is not None:
            try:
                with Image.open(p) as im:
                    w, h = im.size
                score = (w, w * h)
            except Exception:
                score = (0, p.stat().st_size)
        else:
            score = (0, p.stat().st_size)
        if score > best_score:
            best_score = score
            best = p
    return best


def _is_info_name(name: str) -> bool:
    return name.lower() in _INFO_FILENAMES


def _info_csv_path(song_dir: Path) -> Path:
    for name in _INFO_FILENAMES:
        path = song_dir / name
        if path.is_file():
            return path
    if song_dir.is_dir():
        for child in song_dir.iterdir():
            if child.is_file() and _is_info_name(child.name):
                return child
    raise FileNotFoundError(f"missing info.csv in {song_dir}")


def _has_info_csv(directory: Path) -> bool:
    try:
        _info_csv_path(directory)
    except FileNotFoundError:
        return False
    return True


def _looks_like_asset_filename(text: str) -> bool:
    low = text.strip().lower()
    return low.endswith((".xml", ".ogg", ".avi", ".png", ".jpg", ".jpeg", ".bmp", ".wav", ".mp3"))


def parse_info_csv_bytes(raw: bytes) -> dict[str, str]:
    """Tolerantly extract folder/title/singer metadata from Addsong info.csv / infor.csv bytes."""
    text = _decode_text(raw).lstrip("\ufeff")
    raw_lines = [line.strip() for line in text.splitlines()]
    # Drop leading blank lines only so positional blank singer line is preserved
    while raw_lines and raw_lines[0] == "":
        raw_lines.pop(0)
    non_empty = [line for line in raw_lines if line != ""]
    if not non_empty:
        return {"folder": "", "title": "", "singer": ""}

    # Case 1: Single-row or header+row comma-separated CSV (rare custom packs)
    if len(non_empty) <= 2 and "," in non_empty[0]:
        rows = list(csv.reader(non_empty))
        row = rows[-1] if rows else []
        if len(row) >= 3:
            return {
                "folder": row[0].strip(),
                "title": row[1].strip(),
                "singer": row[2].strip(),
            }

    # Case 2: Standard TopStar1 line-oriented info.csv (lines 0=folder, 1=title, 2=singer, 3/4=levels)
    if len(raw_lines) >= 5 and raw_lines[3].isdigit() and raw_lines[4].isdigit():
        folder = raw_lines[0]
        title = raw_lines[1]
        singer = raw_lines[2]
        if _looks_like_asset_filename(singer):
            singer = ""
        return {"folder": folder, "title": title, "singer": singer}

    folder = non_empty[0] if len(non_empty) >= 1 else ""
    title = non_empty[1] if len(non_empty) >= 2 else ""
    singer = non_empty[2] if len(non_empty) >= 3 else ""
    # Guard against blank singer causing level0 integer to shift into line 2
    if singer and (
        _looks_like_asset_filename(singer)
        or (singer.isdigit() and len(non_empty) >= 4 and non_empty[3].isdigit() and not (len(non_empty) >= 5 and non_empty[4].isdigit()))
    ):
        singer = ""
    return {"folder": folder, "title": title, "singer": singer}


def read_addsong_pak_meta(pak_path: Path) -> tuple[str, str]:
    """Read (title, singer) directly from info.csv/infor.csv inside an Addsong .pak without disk extraction."""
    def _is_info_entry(name: str) -> bool:
        base = name.replace("\\", "/").rsplit("/", 1)[-1].lower()
        return base in _INFO_FILENAMES

    try:
        entries = ts1pak.read_matching_entry_bytes(pak_path, _is_info_entry, max_matches=1)
        if not entries:
            entries = ts1pak.read_matching_entry_bytes(
                pak_path,
                lambda n: n.replace("\\", "/").rsplit("/", 1)[-1].lower().endswith(".csv"),
                max_matches=1,
            )
        if not entries:
            return "", ""
        meta = parse_info_csv_bytes(entries[0][1])
        return meta.get("title", ""), meta.get("singer", "")
    except Exception:
        return "", ""


def _read_info_csv(song_dir: Path) -> dict:
    path = _info_csv_path(song_dir)
    raw = path.read_bytes()
    meta = parse_info_csv_bytes(raw)
    text = _decode_text(raw)
    lines = [line.strip() for line in text.splitlines() if line.strip() != ""]
    if len(lines) < 12:
        raise ValueError(f"info.csv too short ({len(lines)} lines) in {song_dir}")
    return {
        "folder": meta["folder"] or lines[0],
        "title": meta["title"] or lines[1],
        "singer": meta["singer"],
        "level0": int(lines[3]),
        "level1": int(lines[4]),
        "chart0": lines[7],
        "chart1": lines[8],
        "avi": lines[9],
        "preview_avi": lines[10],
        "preview_ogg": lines[11],
        "png1": lines[12] if len(lines) > 12 else "",
        "png2": lines[13] if len(lines) > 13 else "",
        "png3": lines[14] if len(lines) > 14 else "",
    }


def sanitize_song_id(name: str) -> str:
    raw = name.strip()
    raw = raw.replace(" ", "_")
    safe = "".join(ch for ch in raw if ch not in '\\/:*?"<>|')
    if not safe:
        raise ValueError(f"empty song id from {name!r}")
    return safe


def _find_main_ogg(song_dir: Path, info: dict) -> Path:
    preview_name = info["preview_ogg"].lower()
    oggs = sorted(song_dir.glob("*.ogg"))
    for path in oggs:
        if path.name.lower() == preview_name:
            continue
        if path.name.lower().startswith("preview_"):
            continue
        return path
    raise FileNotFoundError(f"main .ogg not found in {song_dir}")


def _resolve(song_dir: Path, name: str) -> Path:
    path = song_dir / name
    if path.is_file():
        return path
    # Case-insensitive fallback (TopStar1 names are often mixed-case).
    lower = name.lower()
    for child in song_dir.iterdir():
        if child.is_file() and child.name.lower() == lower:
            return child
    raise FileNotFoundError(f"{name} not found in {song_dir}")


def _rewrite_ins_name(xml: bytes, ogg_name: str) -> bytes:
    text = xml.decode("utf-8", errors="replace")
    updated, n = re.subn(
        r'(<ins\s+name=")([^"]*)(")',
        rf'\1{ogg_name}\3',
        text,
        count=1,
    )
    if n == 0:
        return xml
    return updated.encode("utf-8")


def _build_cover_from_eyecatch(
    eyecatch: Path,
    title: str,
    singer: str,
    template: Path,
) -> bytes | None:
    try:
        from make_topstar2_cover import compose_cover
    except Exception:
        return None
    try:
        return compose_cover(template, eyecatch, title, singer)
    except Exception as exc:
        print(f"[warn] cover compose failed: {exc}")
        return None


def _build_cover(info: dict, song_dir: Path, template: Path) -> bytes | None:
    eye = find_addsong_eyecatch(song_dir, info)
    if eye is None:
        return None
    return _build_cover_from_eyecatch(eye, info["title"], info["singer"], template)


def convert_song_assets(
    *,
    sid: str,
    title: str,
    singer: str,
    level0: int,
    level1: int,
    chart0: bytes,
    chart1: bytes,
    main_ogg: bytes,
    preview_ogg: bytes,
    avi: Path,
    preview_avi: Path,
    out_root: Path,
    donor: Path,
    template: Path,
    keep_cover: bool = False,
    cover_png: Path | None = None,
    eyecatch: Path | None = None,
) -> Path:
    ct = _ensure_chart_tool()
    chart0 = _rewrite_ins_name(chart0, f"{sid}.ogg")
    chart1 = _rewrite_ins_name(chart1, f"{sid}.ogg")

    if not donor.is_file():
        raise FileNotFoundError(f"donor pak missing: {donor}")
    preview_donor = donor.with_name("preview_" + donor.name)
    if not preview_donor.is_file():
        raise FileNotFoundError(f"donor preview pak missing: {preview_donor}")

    song = ct.Song(donor)
    if len([x for x in song.chart_ids if x]) < 2:
        raise ValueError("donor must have at least 2 chart slots")

    slots = [pid for pid in song.chart_ids if pid]
    song.replace(slots[0], chart0)
    song.replace(slots[1], chart1)
    song.rename_charts({
        slots[0]: f"0_{level0}",
        slots[1]: f"1_{level1}",
    })
    # TopStar1 has no master chart. An empty slot and star < 0 is how TopStar2
    # leaves that difficulty off the select list.
    if len(song.chart_ids) > 2 and song.chart_ids[2]:
        song.delete_chart(2)

    song.replace_main_audio(main_ogg)
    if song.can_replace_preview:
        song.replace_preview_audio(preview_ogg)
    else:
        raise ValueError("donor preview audio cannot be replaced")

    stars = [ct.star_from_level(level0), ct.star_from_level(level1), -1]
    bpm = ct.bpm_of(chart0)
    try:
        bpm_i = int(float(bpm)) if bpm not in ("", None) else None
    except ValueError:
        bpm_i = None
    song.apply_info(
        sid.encode("utf-8"),
        title.encode("utf-8"),
        singer.encode("utf-8"),
        stars,
        [bpm_i, bpm_i, None],
    )

    if cover_png is not None:
        song.replace_cover(Path(cover_png).read_bytes())
    elif not keep_cover:
        if not template.is_file():
            print("[warn] no cover template; keeping donor cover")
        else:
            cover = None
            if eyecatch is not None and eyecatch.is_file():
                cover = _build_cover_from_eyecatch(eyecatch, title, singer, template)
            if cover is None:
                print("[warn] could not build cover; keeping donor cover")
            else:
                song.replace_cover(cover)

    out_dir = out_root / sid
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{sid}.pak"
    written = song.save_pair(target, as_pak=True)

    shutil.copy2(avi, out_dir / f"{sid}.avi")
    shutil.copy2(preview_avi, out_dir / f"preview_{sid}.avi")

    check = ct.Song(target)
    if check.song_id != sid.encode("utf-8"):
        raise RuntimeError(f"song id mismatch after save: {check.song_id!r}")
    if check.audio_size("main") != len(main_ogg):
        raise RuntimeError("main audio size mismatch after save")

    print(f"[ok] {sid}")
    print(f"     title={title!r} singer={singer!r} levels={level0}/{level1}")
    for path in written:
        print(f"     {path}  ({path.stat().st_size:,} bytes)")
    print(f"     {out_dir / f'{sid}.avi'}")
    print(f"     {out_dir / f'preview_{sid}.avi'}")
    return out_dir


def convert_song(
    song_dir: Path,
    out_root: Path,
    donor: Path,
    template: Path,
    song_id: str | None = None,
    keep_cover: bool = False,
    cover_png: Path | None = None,
    eyecatch_override: Path | None = None,
) -> Path:
    song_dir = song_dir.resolve()
    info = _read_info_csv(song_dir)
    sid = song_id or sanitize_song_id(info["folder"])
    eye = eyecatch_override if (eyecatch_override is not None and eyecatch_override.is_file()) else find_addsong_eyecatch(song_dir, info)

    return convert_song_assets(
        sid=sid,
        title=info["title"],
        singer=info["singer"],
        level0=info["level0"],
        level1=info["level1"],
        chart0=_resolve(song_dir, info["chart0"]).read_bytes(),
        chart1=_resolve(song_dir, info["chart1"]).read_bytes(),
        main_ogg=_find_main_ogg(song_dir, info).read_bytes(),
        preview_ogg=_resolve(song_dir, info["preview_ogg"]).read_bytes(),
        avi=_resolve(song_dir, info["avi"]),
        preview_avi=_resolve(song_dir, info["preview_avi"]),
        out_root=out_root,
        donor=donor,
        template=template,
        keep_cover=keep_cover,
        cover_png=cover_png,
        eyecatch=eye,
    )


# ---- Official Pack mode ----------------------------------------------------

def _place_of(path: Path) -> Path:
    """Folder that holds topstar1_extracted, or the folder you dragged."""
    path = path.resolve()
    if path.is_file():
        path = path.parent
    for candidate in (path, *path.parents):
        if candidate.name.lower() == "topstar1_extracted":
            return candidate.parent
    if path.is_dir() and _has_info_csv(path):
        return path.parent
    return path


def music_output_root(path: Path, explicit: Path | None = None) -> Path:
    """TopStar2 songs sit beside the extract, in TopStar2_Music."""
    if explicit is not None:
        return explicit
    return _place_of(path) / "TopStar2_Music"


def is_official_pack_dir(path: Path) -> bool:
    return path.is_dir() and (path / "Pattern.pak").is_file() and (path / "Script.pak").is_file()


def resolve_pack_dir(hint: Path | None = None, explicit: Path | None = None) -> Path | None:
    """Locate an official TopStar1 Pack directory automatically."""
    candidates: list[Path] = []
    if explicit is not None:
        candidates.append(explicit)
    if hint is not None:
        p = hint.resolve()
        base = p if p.is_dir() else p.parent
        candidates.extend([
            base,
            base / "Pack",
            base.parent / "Pack",
            base.parent.parent / "Pack",
            base.parent / "TopStar1" / "Pack",
            base.parent.parent / "TopStar1" / "Pack",
        ])
    candidates.append(DEFAULT_PACK)
    seen: set[str] = set()
    for cand in candidates:
        key = str(cand)
        if key in seen:
            continue
        seen.add(key)
        if is_official_pack_dir(cand):
            return cand.resolve()
    return None


def is_extracted_official_dir(path: Path) -> bool:
    """True when path is an extracted TopStar1 official Pack root."""
    if not path.is_dir() or is_official_pack_dir(path):
        return False
    if (path / "resource" / "Script" / "Info" / "DiscStock.csv").is_file():
        return True
    if (path / "pattern").is_dir() and not _is_unpacked_song_drop(path):
        return True
    return False


def _find_extracted_root_above(path: Path) -> Path | None:
    p = path.resolve()
    for parent in (p, p.parent, p.parent.parent):
        if is_extracted_official_dir(parent):
            return parent
    return None


def _is_loose_official_song_dir(path: Path) -> bool:
    """True when folder has <sid>.ogg + *_0.xml + *_1.xml without info.csv."""
    if not path.is_dir() or _has_info_csv(path):
        return False
    has_ogg = any(path.glob("*.ogg"))
    has_0 = any(path.glob("*_0.xml"))
    has_1 = any(path.glob("*_1.xml"))
    return has_ogg and has_0 and has_1


def _find_case_insensitive_file(directory: Path, filename: str) -> Path | None:
    if not directory.is_dir():
        return None
    direct = directory / filename
    if direct.is_file():
        return direct
    target = filename.lower()
    for child in directory.iterdir():
        if child.is_file() and child.name.lower() == target:
            return child
    return None


def _find_case_insensitive_dir(directory: Path, name: str) -> Path | None:
    if not directory.is_dir():
        return None
    direct = directory / name
    if direct.is_dir():
        return direct
    target = name.lower()
    for child in directory.iterdir():
        if child.is_dir() and child.name.lower() == target:
            return child
    return None


def _find_extracted_eyecatch(extracted_root: Path, sid: str) -> Path | None:
    res_dir = _find_case_insensitive_dir(extracted_root, "resource")
    if res_dir is None:
        return None
    eye_dir = _find_case_insensitive_dir(res_dir, "eyecatch")
    if eye_dir is None:
        return None
    prefix = f"eyecatch_{sid.lower()}"
    fallback: Path | None = None
    for child in sorted(eye_dir.iterdir()):
        low = child.name.lower()
        if not child.is_file() or _is_mini_image(child.name):
            continue
        if low.startswith(prefix + "."):
            return child
        if fallback is None and low.startswith(prefix):
            fallback = child
    return fallback


def _require_pak(pack_dir: Path, name: str) -> Path:
    path = pack_dir / name
    if not path.is_file():
        raise FileNotFoundError(f"missing {name} in {pack_dir}")
    return path


def _cache_root(pack_dir: Path) -> Path:
    root = pack_dir / "topstar1_extracted"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _find_extracted_discstock(extracted_root: Path) -> Path | None:
    res = _find_case_insensitive_dir(extracted_root, "resource")
    if res is None:
        return None
    scr = _find_case_insensitive_dir(res, "Script")
    if scr is None:
        return None
    inf = _find_case_insensitive_dir(scr, "Info")
    if inf is None:
        return None
    return _find_case_insensitive_file(inf, "DiscStock.csv")


def _ensure_discstock(pack_dir: Path | None, extracted_root: Path | None = None) -> Path:
    if extracted_root is not None:
        existing = _find_extracted_discstock(extracted_root)
        if existing is not None and existing.stat().st_size > 0:
            return existing
    if pack_dir is None:
        raise FileNotFoundError("DiscStock.csv not found and no official Pack directory was found")
    cache = _cache_root(pack_dir)
    target = cache / "resource" / "Script" / "Info" / "DiscStock.csv"
    if target.is_file() and target.stat().st_size > 0:
        return target
    script_pak = _require_pak(pack_dir, "Script.pak")
    written = ts1pak.extract_files(
        script_pak,
        ["resource\\Script\\Info\\DiscStock.csv"],
        cache,
        skip_existing=True,
    )
    for name, path in written.items():
        if name.replace("/", "\\").lower().endswith("discstock.csv"):
            return path
    if target.is_file():
        return target
    raise FileNotFoundError("DiscStock.csv not found in Script.pak")


def read_discstock(pack_dir: Path | None, extracted_root: Path | None = None) -> list[dict]:
    path = _ensure_discstock(pack_dir, extracted_root)
    text = _decode_text(path.read_bytes())
    rows = []
    for row in csv.reader(text.splitlines(), delimiter="\t"):
        if not row or not row[0].strip().isdigit():
            continue
        if len(row) < 7:
            continue
        rows.append({
            "index": int(row[0]),
            "id": row[1].strip(),
            "title": row[2].strip(),
            "singer": row[3].strip(),
            "bg": row[4].strip(),
            "level0": int(row[5]),
            "level1": int(row[6]),
        })
    if not rows:
        raise ValueError(f"no songs in {path}")
    return rows


def _pick_cached(written: dict[str, Path], *suffixes: str) -> Path:
    lowers = [s.lower().replace("/", "\\") for s in suffixes]
    for name, path in written.items():
        key = name.replace("/", "\\").lower()
        if any(key.endswith(suf) or key == suf for suf in lowers):
            return path
    for name, path in written.items():
        return path
    raise FileNotFoundError(f"expected one of {suffixes}")


def _find_eyecatch_names(eye_pak: Path, song_id: str) -> list[str]:
    sid = song_id.lower()
    prefix = f"resource\\eyecatch\\eyecatch_{sid}"
    names = ts1pak.find_entry_names(
        eye_pak,
        lambda n: n.replace("/", "\\").lower().startswith(prefix)
        and not _is_mini_image(n.replace("/", "\\").split("\\")[-1]),
    )
    exact = [n for n in names if n.replace("/", "\\").lower().startswith(prefix + ".")]
    return exact or names


def _find_extracted_pattern_files(extracted_root: Path, sid: str) -> dict[str, Path]:
    pat_dir = _find_case_insensitive_dir(extracted_root, "pattern")
    if pat_dir is None:
        return {}
    song_dir = _find_case_insensitive_dir(pat_dir, sid)
    if song_dir is None:
        return {}
    found: dict[str, Path] = {}
    for key, fname in (
        ("chart0", f"{sid}_0.xml"),
        ("chart1", f"{sid}_1.xml"),
        ("main_ogg", f"{sid}.ogg"),
    ):
        hit = _find_case_insensitive_file(song_dir, fname)
        if hit is not None:
            found[key] = hit
    return found


def _find_extracted_preview_files(extracted_root: Path, sid: str) -> dict[str, Path]:
    res_dir = _find_case_insensitive_dir(extracted_root, "resource")
    if res_dir is None:
        return {}
    prev_dir = _find_case_insensitive_dir(res_dir, "Preview")
    if prev_dir is None:
        return {}
    found: dict[str, Path] = {}
    for key, fname in (
        ("preview_ogg", f"preview_{sid}.ogg"),
        ("preview_avi", f"preview_{sid}.avi"),
    ):
        hit = _find_case_insensitive_file(prev_dir, fname)
        if hit is not None:
            found[key] = hit
    return found


def _find_extracted_bg_avi(extracted_root: Path, bg_name: str, sid: str) -> Path | None:
    bg_dir = _find_case_insensitive_dir(extracted_root, bg_name)
    if bg_dir is None:
        return None
    return _find_case_insensitive_file(bg_dir, f"{sid}.avi")


def assemble_official_song(
    pack_dir: Path | None,
    meta: dict,
    extracted_root: Path | None = None,
    local_song_dir: Path | None = None,
) -> dict:
    """Assemble one official song from local/extracted dirs, filling gaps from Pack."""
    sid = meta["id"]
    bg_name = meta["bg"]
    if bg_name.upper() not in ("BG1", "BG2"):
        raise ValueError(f"{sid}: unexpected BG_Folder {bg_name!r}")

    chart0_path = _find_case_insensitive_file(local_song_dir, f"{sid}_0.xml") if local_song_dir else None
    chart1_path = _find_case_insensitive_file(local_song_dir, f"{sid}_1.xml") if local_song_dir else None
    main_ogg_path = _find_case_insensitive_file(local_song_dir, f"{sid}.ogg") if local_song_dir else None
    preview_ogg_path = _find_case_insensitive_file(local_song_dir, f"preview_{sid}.ogg") if local_song_dir else None
    preview_avi_path = _find_case_insensitive_file(local_song_dir, f"preview_{sid}.avi") if local_song_dir else None
    avi_path = _find_case_insensitive_file(local_song_dir, f"{sid}.avi") if local_song_dir else None
    eyecatch_path: Path | None = None
    if local_song_dir:
        for pat in (f"eyecatch_{sid}*", "*2.png"):
            hits = [p for p in local_song_dir.glob(pat) if p.is_file() and "_mini" not in p.name.lower()]
            if hits:
                eyecatch_path = hits[0]
                break

    if extracted_root is not None:
        pat_found = _find_extracted_pattern_files(extracted_root, sid)
        chart0_path = chart0_path or pat_found.get("chart0")
        chart1_path = chart1_path or pat_found.get("chart1")
        main_ogg_path = main_ogg_path or pat_found.get("main_ogg")

        prev_found = _find_extracted_preview_files(extracted_root, sid)
        preview_ogg_path = preview_ogg_path or prev_found.get("preview_ogg")
        preview_avi_path = preview_avi_path or prev_found.get("preview_avi")

        avi_path = avi_path or _find_extracted_bg_avi(extracted_root, bg_name, sid)
        eyecatch_path = eyecatch_path or _find_extracted_eyecatch(extracted_root, sid)

    need_pattern = not (chart0_path and chart1_path and main_ogg_path)
    need_preview = not (preview_ogg_path and preview_avi_path)
    need_bg = avi_path is None
    need_eye = eyecatch_path is None

    if (need_pattern or need_preview or need_bg) and pack_dir is None:
        missing_parts = []
        if need_pattern:
            missing_parts.append("Pattern (.ogg/.xml)")
        if need_preview:
            missing_parts.append("Preview (preview_*.ogg/.avi)")
        if need_bg:
            missing_parts.append(f"{bg_name.upper()} ({sid}.avi)")
        raise FileNotFoundError(
            f"{sid}: missing {', '.join(missing_parts)} and no official Pack directory found"
        )

    cache = extracted_root or (_cache_root(pack_dir) if pack_dir else None)
    if pack_dir is not None and (need_pattern or need_preview or need_bg or need_eye):
        print(f"  extracting missing assets for {sid} from {pack_dir.name} ...")
        assert cache is not None
        if need_pattern:
            pattern_pak = _require_pak(pack_dir, "Pattern.pak")
            pat = ts1pak.extract_files(pattern_pak, [
                f"pattern\\{sid}\\{sid}.ogg",
                f"pattern\\{sid}\\{sid}_0.xml",
                f"pattern\\{sid}\\{sid}_1.xml",
            ], cache)
            chart0_path = chart0_path or _pick_cached(pat, f"{sid}_0.xml")
            chart1_path = chart1_path or _pick_cached(pat, f"{sid}_1.xml")
            main_ogg_path = main_ogg_path or _pick_cached(pat, f"{sid}.ogg")

        if need_preview:
            preview_pak = _require_pak(pack_dir, "Preview.pak")
            prev = ts1pak.extract_files(preview_pak, [
                f"resource\\Preview\\preview_{sid}.ogg",
                f"resource\\Preview\\preview_{sid}.avi",
            ], cache)
            preview_ogg_path = preview_ogg_path or _pick_cached(prev, f"preview_{sid}.ogg")
            preview_avi_path = preview_avi_path or _pick_cached(prev, f"preview_{sid}.avi")

        if need_bg:
            bg_pak = _require_pak(pack_dir, f"{bg_name.upper()}.pak")
            bg_names = ts1pak.find_entry_names(
                bg_pak,
                lambda n: n.replace("/", "\\").lower() == f"{bg_name.lower()}\\{sid.lower()}.avi",
            )
            if not bg_names:
                raise FileNotFoundError(f"{sid}.avi not in {bg_pak.name}")
            bg = ts1pak.extract_files(bg_pak, bg_names, cache)
            avi_path = _pick_cached(bg, f"{sid}.avi")

        if need_eye:
            eye_pak = _require_pak(pack_dir, "Eyecatch.pak")
            eye_names = _find_eyecatch_names(eye_pak, sid)
            if not eye_names:
                print(f"[warn] {sid}: no eyecatch image in Eyecatch.pak")
            else:
                eye = ts1pak.extract_files(eye_pak, eye_names, cache)
                eyecatch_path = next(iter(eye.values()))

    assert chart0_path and chart1_path and main_ogg_path and preview_ogg_path and preview_avi_path and avi_path
    return {
        "sid": sid,
        "title": meta["title"],
        "singer": meta["singer"],
        "level0": meta["level0"],
        "level1": meta["level1"],
        "chart0": chart0_path.read_bytes(),
        "chart1": chart1_path.read_bytes(),
        "main_ogg": main_ogg_path.read_bytes(),
        "preview_ogg": preview_ogg_path.read_bytes(),
        "avi": avi_path,
        "preview_avi": preview_avi_path,
        "eyecatch": eyecatch_path,
    }


def export_official_song(assets: dict, out_root: Path) -> Path:
    """Export an official song as a self-contained TopStar1 folder with info.csv."""
    sid = sanitize_song_id(assets["sid"])
    song_dir = out_root / sid
    song_dir.mkdir(parents=True, exist_ok=True)

    (song_dir / f"{sid}.ogg").write_bytes(assets["main_ogg"])
    (song_dir / f"{sid}_0.xml").write_bytes(assets["chart0"])
    (song_dir / f"{sid}_1.xml").write_bytes(assets["chart1"])
    (song_dir / f"preview_{sid}.ogg").write_bytes(assets["preview_ogg"])
    shutil.copy2(assets["avi"], song_dir / f"{sid}.avi")
    shutil.copy2(assets["preview_avi"], song_dir / f"preview_{sid}.avi")

    eye_name = ""
    if assets["eyecatch"] is not None and assets["eyecatch"].is_file():
        ext = assets["eyecatch"].suffix or ".png"
        eye_name = f"eyecatch_{sid}{ext}"
        shutil.copy2(assets["eyecatch"], song_dir / eye_name)

    info_lines = [
        sid,
        assets["title"],
        assets["singer"],
        str(assets["level0"]),
        str(assets["level1"]),
        "1",
        "0",
        f"{sid}_0.xml",
        f"{sid}_1.xml",
        f"{sid}.avi",
        f"preview_{sid}.avi",
        f"preview_{sid}.ogg",
        eye_name,
        eye_name,
        eye_name,
    ]
    (song_dir / "info.csv").write_text("\r\n".join(info_lines) + "\r\n", encoding="utf-8-sig")
    print(f"[ok] exported {sid} -> {song_dir}")
    return song_dir


def _run_official_job(
    assets: dict,
    out_root: Path,
    donor: Path,
    template: Path,
    keep_cover: bool = False,
    cover_png: Path | None = None,
    export_only: bool = False,
) -> None:
    if export_only:
        export_official_song(assets, out_root)
        return
    convert_song_assets(
        sid=assets["sid"],
        title=assets["title"],
        singer=assets["singer"],
        level0=assets["level0"],
        level1=assets["level1"],
        chart0=assets["chart0"],
        chart1=assets["chart1"],
        main_ogg=assets["main_ogg"],
        preview_ogg=assets["preview_ogg"],
        avi=assets["avi"],
        preview_avi=assets["preview_avi"],
        out_root=out_root,
        donor=donor,
        template=template,
        keep_cover=keep_cover,
        cover_png=cover_png,
        eyecatch=assets["eyecatch"],
    )


def convert_official_pack(
    pack_dir: Path | None,
    out_root: Path,
    donor: Path,
    template: Path,
    song_ids: list[str] | None = None,
    keep_cover: bool = False,
    cover_png: Path | None = None,
    extracted_root: Path | None = None,
    export_only: bool = False,
) -> list[str]:
    if pack_dir is not None:
        pack_dir = pack_dir.resolve()
    if extracted_root is not None:
        extracted_root = extracted_root.resolve()
    catalog = read_discstock(pack_dir, extracted_root)
    if song_ids:
        wanted = {s.lower() for s in song_ids}
        catalog = [row for row in catalog if row["id"].lower() in wanted]
        missing = wanted - {row["id"].lower() for row in catalog}
        if missing:
            raise SystemExit("unknown song id(s): " + ", ".join(sorted(missing)))

    failed: list[str] = []
    for meta in catalog:
        print(f"\n== {meta['id']} ({meta['title']}) ==")
        try:
            assets = assemble_official_song(pack_dir, meta, extracted_root=extracted_root)
            _run_official_job(
                assets,
                out_root,
                donor,
                template,
                keep_cover=keep_cover,
                cover_png=cover_png,
                export_only=export_only,
            )
        except Exception as exc:
            failed.append(meta["id"])
            print(f"[fail] {meta['id']}: {exc}")
    return failed


def rebuild_covers_for_pack(
    pack_dir: Path,
    music_root: Path,
    template: Path,
    song_ids: list[str] | None = None,
) -> list[str]:
    """Re-compose and rewrite covers in already-converted TopStar2 song folders."""
    from make_topstar2_cover import compose_cover

    ct = _ensure_chart_tool()
    catalog = read_discstock(pack_dir)
    if song_ids:
        wanted = {s.lower() for s in song_ids}
        catalog = [row for row in catalog if row["id"].lower() in wanted]

    eye_pak = _require_pak(pack_dir, "Eyecatch.pak")
    cache = _cache_root(pack_dir)
    failed: list[str] = []
    for meta in catalog:
        sid = meta["id"]
        pak = music_root / sid / f"{sid}.pak"
        if not pak.is_file():
            print(f"[skip] {sid}: no pak at {pak}")
            continue
        print(f"\n== rebuild cover {sid} ==")
        try:
            eye_names = _find_eyecatch_names(eye_pak, sid)
            if not eye_names:
                raise FileNotFoundError("no eyecatch")
            eye = ts1pak.extract_files(eye_pak, eye_names, cache)
            eyecatch = next(iter(eye.values()))
            cover = compose_cover(template, eyecatch, meta["title"], meta["singer"])
            song = ct.Song(pak)
            song.replace_cover(cover)
            written = song.save_pair(pak, as_pak=True)
            for path in written:
                print(f"     {path}")
            # Preview PNG for inspection (ignore lock errors if the file is open).
            preview_png = music_root / sid / f"{sid}_cover.png"
            try:
                preview_png.write_bytes(cover)
            except OSError as exc:
                alt = music_root / sid / f"{sid}_cover_new.png"
                alt.write_bytes(cover)
                print(f"[warn] could not write {preview_png.name} ({exc}); wrote {alt.name}")
            print(f"[ok] {sid} cover updated")
        except Exception as exc:
            failed.append(sid)
            print(f"[fail] {sid}: {exc}")
    return failed


def export_output_root(path: Path, explicit: Path | None = None) -> Path:
    if explicit is not None:
        return explicit.resolve()
    p = path.resolve()
    if p.is_dir() and _is_loose_official_song_dir(p):
        return p.parent / "topstar1_songs"
    return _place_of(p) / "topstar1_songs"


def _is_loose_official_drop(path: Path) -> bool:
    if _is_loose_official_song_dir(path):
        return True
    if not path.is_dir():
        return False
    return any(child.is_dir() and _is_loose_official_song_dir(child) for child in path.iterdir())


def _is_unpacked_song_drop(path: Path) -> bool:
    """True when this folder is already extracted song data, not a pak pile."""
    if _has_info_csv(path) or is_extracted_official_dir(path) or _is_loose_official_drop(path):
        return True
    if not path.is_dir():
        return False
    return any(child.is_dir() and _has_info_csv(child) for child in path.iterdir())


def _needs_extract_first(path: Path) -> bool:
    if path.is_file() and path.suffix.lower() == ".pak":
        return True
    if not path.is_dir() or is_official_pack_dir(path) or _is_unpacked_song_drop(path):
        return False
    return any(path.glob("*.pak"))


def _collect_song_dirs(path: Path) -> list[Path]:
    path = path.resolve()
    if path.is_file() and _is_info_name(path.name):
        return [path.parent]
    if path.is_dir() and _has_info_csv(path):
        return [path]
    if path.is_dir():
        found = sorted(
            child for child in path.iterdir()
            if child.is_dir() and _has_info_csv(child)
        )
        if found:
            return found
    raise SystemExit(f"no TopStar1 song folder (with info.csv) under {path}")


def _collect_loose_official_dirs(path: Path) -> list[Path]:
    path = path.resolve()
    if _is_loose_official_song_dir(path):
        return [path]
    if path.is_dir():
        found = sorted(
            child for child in path.iterdir()
            if child.is_dir() and _is_loose_official_song_dir(child)
        )
        if found:
            return found
    return []


def convert_loose_official_songs(
    song_dirs: list[Path],
    out_root: Path,
    donor: Path,
    template: Path,
    pack_dir: Path | None = None,
    extracted_root: Path | None = None,
    keep_cover: bool = False,
    cover_png: Path | None = None,
    export_only: bool = False,
) -> list[str]:
    catalog = read_discstock(pack_dir, extracted_root)
    by_id = {row["id"].lower(): row for row in catalog}
    failed: list[str] = []
    for song_dir in song_dirs:
        sid_guess = song_dir.name
        meta = by_id.get(sid_guess.lower())
        if meta is None:
            print(f"[fail] {song_dir.name}: not found in DiscStock.csv")
            failed.append(song_dir.name)
            continue
        print(f"\n== {meta['id']} ({meta['title']}) ==")
        try:
            assets = assemble_official_song(
                pack_dir,
                meta,
                extracted_root=extracted_root,
                local_song_dir=song_dir,
            )
            _run_official_job(
                assets,
                out_root,
                donor,
                template,
                keep_cover=keep_cover,
                cover_png=cover_png,
                export_only=export_only,
            )
        except Exception as exc:
            failed.append(song_dir.name)
            print(f"[fail] {song_dir.name}: {exc}")
    return failed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "input", type=Path, nargs="*",
        help="extracted song folder, topstar1_extracted, or official Pack. "
             f"Default Pack: {DEFAULT_PACK}",
    )
    parser.add_argument(
        "--out", type=Path, default=None,
        help="output root (default: TopStar2_Music beside topstar1_extracted)",
    )
    parser.add_argument(
        "--pack", type=Path, default=None,
        help="official TopStar1 Pack directory used to auto-fill missing files",
    )
    parser.add_argument("--donor", type=Path, default=DEFAULT_DONOR)
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument(
        "--id", dest="song_ids", action="append", default=None,
        help="official Pack song id filter; repeatable (e.g. --id aidebaobao)",
    )
    parser.add_argument("--cover", type=Path, default=None,
                        help="use this 540x116 PNG as cover")
    parser.add_argument("--keep-cover", action="store_true",
                        help="keep donor cover art")
    parser.add_argument(
        "--rebuild-covers", action="store_true",
        help="only rebuild covers already written next to the Pack folder",
    )
    parser.add_argument(
        "--export-song", action="store_true",
        help="export official songs as self-contained TopStar1 folders with info.csv",
    )
    args = parser.parse_args(argv)

    if not args.export_song:
        try:
            donor = resolve_donor(args.donor)
            template = resolve_template(args.template, donor)
        except Exception as exc:
            print(f"[fail] {exc}", file=sys.stderr)
            return 1
    else:
        donor = args.donor
        template = args.template

    inputs = list(args.input) if args.input else [DEFAULT_PACK]
    for item in inputs:
        if _needs_extract_first(item):
            print(
                "This step only packs songs that are already extracted.\n"
                "Drag the pak onto TopStar1 Studio.bat first, or extract it with extract_topstar1_pak.py before packing.",
                file=sys.stderr,
            )
            return 1

    pack_dirs = [p.resolve() for p in inputs if is_official_pack_dir(p)]
    extracted_official_dirs = [p.resolve() for p in inputs if is_extracted_official_dir(p)]
    other_inputs = [
        p for p in inputs
        if not is_official_pack_dir(p) and not is_extracted_official_dir(p)
    ]

    failed: list[str] = []
    out_roots: list[Path] = []

    if args.rebuild_covers:
        if not pack_dirs:
            raise SystemExit("--rebuild-covers needs an official Pack directory")
        for pack_dir in pack_dirs:
            out_root = music_output_root(pack_dir, args.out)
            out_roots.append(out_root)
            print(f"\n#### Rebuild covers: {out_root}")
            failed.extend(rebuild_covers_for_pack(
                pack_dir, out_root, template, song_ids=args.song_ids,
            ))
        if failed:
            print("\nFailed: " + ", ".join(failed))
            return 1
        print(f"\nDone. Covers updated under {out_roots[0]}")
        return 0

    def _out_for(target: Path) -> Path:
        if args.export_song:
            return export_output_root(target, args.out)
        if target.is_dir() and _is_loose_official_song_dir(target):
            return (args.out.resolve() if args.out is not None else target.resolve().parent / "TopStar2_Music")
        return music_output_root(target, args.out)

    for pack_dir in pack_dirs:
        out_root = _out_for(pack_dir)
        out_roots.append(out_root)
        print(f"\n#### Official Pack: {pack_dir}")
        failed.extend(convert_official_pack(
            pack_dir,
            out_root,
            donor,
            template,
            song_ids=args.song_ids,
            keep_cover=args.keep_cover,
            cover_png=args.cover,
            export_only=args.export_song,
        ))

    for ext_dir in extracted_official_dirs:
        out_root = _out_for(ext_dir)
        out_roots.append(out_root)
        linked_pack = resolve_pack_dir(ext_dir, args.pack)
        print(f"\n#### Extracted Official Dir: {ext_dir}")
        if linked_pack:
            print(f"     auto-linked Pack: {linked_pack}")
        failed.extend(convert_official_pack(
            linked_pack,
            out_root,
            donor,
            template,
            song_ids=args.song_ids,
            keep_cover=args.keep_cover,
            cover_png=args.cover,
            extracted_root=ext_dir,
            export_only=args.export_song,
        ))

    if other_inputs:
        loose_groups: list[tuple[Path, list[Path]]] = []
        addsong_inputs: list[Path] = []
        for item in other_inputs:
            loose = _collect_loose_official_dirs(item)
            if loose and not _has_info_csv(item):
                loose_groups.append((item, loose))
            else:
                addsong_inputs.append(item)

        for item, loose_dirs in loose_groups:
            out_root = _out_for(item)
            if out_root not in out_roots:
                out_roots.append(out_root)
            ext_root = _find_extracted_root_above(item)
            linked_pack = resolve_pack_dir(item, args.pack)
            print(f"\n#### Official Song Folder: {item.resolve()}")
            if linked_pack:
                print(f"     auto-linked Pack: {linked_pack}")
            failed.extend(convert_loose_official_songs(
                loose_dirs,
                out_root,
                donor,
                template,
                pack_dir=linked_pack,
                extracted_root=ext_root,
                keep_cover=args.keep_cover,
                cover_png=args.cover,
                export_only=args.export_song,
            ))

        if addsong_inputs:
            if args.export_song:
                raise SystemExit("--export-song is for official Pack / official song folders (Addsong folders already have info.csv)")
            if args.song_ids and not pack_dirs and not extracted_official_dirs:
                # --id as song-id override for a single Addsong folder.
                if len(args.song_ids) != 1:
                    raise SystemExit("for Addsong folders use a single --id override")
            jobs: list[tuple[Path, Path]] = []
            seen = set()
            for item in addsong_inputs:
                out_root = music_output_root(item, args.out)
                for song_dir in _collect_song_dirs(item):
                    key = str(song_dir.resolve())
                    if key in seen:
                        continue
                    seen.add(key)
                    jobs.append((song_dir, out_root))

            if args.song_ids and not pack_dirs and not extracted_official_dirs and len(jobs) != 1:
                raise SystemExit("--id override only works with a single Addsong song folder")

            override = args.song_ids[0] if (args.song_ids and not pack_dirs and not extracted_official_dirs) else None
            for song_dir, out_root in jobs:
                if out_root not in out_roots:
                    out_roots.append(out_root)
                print(f"\n== {song_dir.name} ==")
                try:
                    convert_song(
                        song_dir,
                        out_root,
                        donor,
                        template,
                        song_id=override,
                        keep_cover=args.keep_cover,
                        cover_png=args.cover,
                    )
                except Exception as exc:
                    failed.append(song_dir.name)
                    print(f"[fail] {song_dir.name}: {exc}")

    if not pack_dirs and not extracted_official_dirs and not other_inputs:
        print("nothing to convert", file=sys.stderr)
        return 1

    if failed:
        print("\nFailed: " + ", ".join(failed))
        return 1
    if not out_roots:
        print("\nDone. Nothing to pack.")
        return 0
    print(f"\nDone. Songs are in {out_roots[0]}\\<SongId>\\")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(SCRIPT_DIR))
    raise SystemExit(main())
