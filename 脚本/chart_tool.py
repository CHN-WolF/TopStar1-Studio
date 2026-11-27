#!/usr/bin/env python3
"""Replace TopStar chart TextAssets and write the bundle or pak back."""

from __future__ import annotations

import base64
import ctypes
import lzma
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import tkinter as tk
import uuid
import zlib
from ctypes import wintypes
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "_test_unpack"))

import extract_bundle as eb  # noqa: E402
import i18n  # noqa: E402
from i18n import t  # noqa: E402
import unpack_pak as up  # noqa: E402


def align(pos, n):
    return (pos + n - 1) & ~(n - 1)


class Reader:
    def __init__(self, data, big_id):
        self.data = data
        self.p = 0
        self.big_id = big_id

    def i32(self):
        value = struct.unpack_from("<i", self.data, self.p)[0]
        self.p += 4
        return value

    def u8(self):
        value = self.data[self.p]
        self.p += 1
        return value

    def align4(self):
        self.p = align(self.p, 4)

    def pptr(self):
        self.i32()
        if self.big_id:
            value = struct.unpack_from("<q", self.data, self.p)[0]
            self.p += 8
        else:
            value = self.i32()
        return value

    def string(self):
        size = self.i32()
        raw = self.data[self.p:self.p + size]
        self.p += size
        self.align4()
        return raw

    def mono_base(self):
        self.pptr()
        self.u8()
        self.align4()
        self.pptr()
        self.string()


def parse_objects(data):
    pos = 0
    _, pos = eb.read_u32(data, pos, ">")
    file_size, pos = eb.read_u32(data, pos, ">")
    version, pos = eb.read_u32(data, pos, ">")
    data_offset, pos = eb.read_u32(data, pos, ">")
    if version != 9:
        raise ValueError(f"serialized version {version}, expected 9")
    little = data[pos] == 0
    pos += 4
    if not little:
        raise ValueError("big-endian serialized metadata is not supported")
    _, pos = eb.read_cstring(data, pos)
    _, pos = eb.read_i32(data, pos)
    type_count, pos = eb.read_i32(data, pos)
    for _ in range(type_count):
        _, pos = eb.read_i32(data, pos)
        pos = eb.skip_type_tree(data, pos)
    big_id, pos = eb.read_i32(data, pos)
    count_at = pos
    count, pos = eb.read_i32(data, pos)
    objects = []
    for _ in range(count):
        if big_id:
            path_id, pos = eb.read_i64(data, pos)
        else:
            path_id, pos = eb.read_i32(data, pos)
        start_field = pos
        rel, pos = eb.read_u32(data, pos)
        size_field = pos
        size, pos = eb.read_u32(data, pos)
        type_id, pos = eb.read_i32(data, pos)
        class_id, pos = eb.read_u16(data, pos)
        _, pos = eb.read_u16(data, pos)
        absolute = data_offset + rel
        objects.append({
            "path_id": path_id,
            "class_id": class_id,
            "type_id": type_id,
            "start_field": start_field,
            "size_field": size_field,
            "data": data[absolute:absolute + size],
        })
    return {
        "file_size": file_size,
        "data_offset": data_offset,
        "big_id": big_id,
        "count_at": count_at,
        "records_end": pos,
        "objects": objects,
        "meta": bytearray(data[:data_offset]),
    }


def rebuild_serialized(doc):
    meta = bytearray(doc["meta"])
    data_offset = doc["data_offset"]
    cursor = data_offset
    chunks = []
    for obj in doc["objects"]:
        if cursor % 8:
            pad = 8 - (cursor % 8)
            chunks.append(b"\x00" * pad)
            cursor += pad
        struct.pack_into("<I", meta, obj["start_field"], cursor - data_offset)
        struct.pack_into("<I", meta, obj["size_field"], len(obj["data"]))
        chunks.append(obj["data"])
        cursor += len(obj["data"])
    struct.pack_into(">I", meta, 4, cursor)
    return bytes(meta) + b"".join(chunks)


def add_text_asset(doc, name, script):
    sample = next(obj for obj in doc["objects"] if obj["class_id"] == 49)
    path_id = max(obj["path_id"] for obj in doc["objects"]) + 1
    data = pack_string(name) + pack_string(script) + b"\x00" * 4
    big_id = doc["big_id"]
    record = struct.pack("<q" if big_id else "<i", path_id)
    record += struct.pack("<IIiHH", 0, len(data), sample["type_id"], 49, 0)
    meta = bytearray(doc["meta"])
    at = doc["records_end"]
    meta[at:at] = record
    count = struct.unpack_from("<i", meta, doc["count_at"])[0] + 1
    struct.pack_into("<i", meta, doc["count_at"], count)
    old_meta_size = struct.unpack_from(">I", meta, 0)[0]
    new_meta_size = old_meta_size + len(record)
    data_offset = align(20 + new_meta_size, 16)
    if len(meta) < data_offset:
        meta += b"\x00" * (data_offset - len(meta))
    elif len(meta) > data_offset:
        del meta[data_offset:]
    struct.pack_into(">I", meta, 0, new_meta_size)
    struct.pack_into(">I", meta, 12, data_offset)
    doc["meta"] = meta
    doc["data_offset"] = data_offset
    doc["records_end"] = at + len(record)
    doc["objects"].append({
        "path_id": path_id,
        "class_id": 49,
        "type_id": sample["type_id"],
        "start_field": at + (8 if big_id else 4),
        "size_field": at + (12 if big_id else 8),
        "data": data,
    })
    return path_id


def set_chart_slot(data, big_id, index, path_id):
    reader = Reader(data, big_id)
    reader.mono_base()
    count = reader.i32()
    if index < 0 or index >= count:
        raise ValueError(t("没有这个难度"))
    for slot in range(count):
        at = reader.p
        current = reader.pptr()
        if slot != index:
            continue
        if current:
            raise ValueError(t("这个难度已经有谱面"))
        out = bytearray(data)
        struct.pack_into("<i", out, at, 0)
        if big_id:
            struct.pack_into("<q", out, at + 4, path_id)
        else:
            struct.pack_into("<i", out, at + 4, path_id)
        return bytes(out)
    raise ValueError(t("没有这个难度"))


def clear_chart_slot(data, big_id, index):
    """Turn one difficulty back into an empty slot. Official songs already use path id 0."""
    reader = Reader(data, big_id)
    reader.mono_base()
    count = reader.i32()
    if index < 0 or index >= count:
        raise ValueError(t("没有这个难度"))
    for slot in range(count):
        at = reader.p
        current = reader.pptr()
        if slot != index:
            continue
        if not current:
            raise ValueError(t("这个难度没有谱面"))
        out = bytearray(data)
        struct.pack_into("<i", out, at, 0)
        if big_id:
            struct.pack_into("<q", out, at + 4, 0)
        else:
            struct.pack_into("<i", out, at + 4, 0)
        return bytes(out)
    raise ValueError(t("没有这个难度"))


def add_bundle_asset(data, big_id, key, path_id):
    pos = 0
    _name, pos = eb.read_string(data, pos)
    head = data[:pos]
    count, pos = eb.read_i32(data, pos)
    preload = data[pos:]
    preload_at = pos
    for _ in range(count):
        _, pos = eb.read_pptr(data, pos, big_id)
    preload = data[preload_at:pos]
    container_count, pos = eb.read_i32(data, pos)
    entries = []
    for _ in range(container_count):
        entry_at = pos
        entry_key, pos = eb.read_string(data, pos)
        _, pos = eb.read_i32(data, pos)
        _, pos = eb.read_i32(data, pos)
        _, pos = eb.read_pptr(data, pos, big_id)
        entries.append((entry_key, data[entry_at:pos]))
    tail = data[pos:]
    if any(entry_key == key for entry_key, _entry in entries):
        raise ValueError(t("已经有同名谱面"))
    pointer = struct.pack("<i", 0) + (struct.pack("<q", path_id) if big_id else struct.pack("<i", path_id))
    entries.append((key, pack_string(key) + struct.pack("<ii", count, 1) + pointer))
    entries.sort(key=lambda item: item[0])
    out = head + struct.pack("<i", count + 1) + preload + pointer
    out += struct.pack("<i", container_count + 1)
    for _entry_key, raw in entries:
        out += raw
    return out + tail


def remove_bundle_asset(data, big_id, path_id):
    """Drop one container entry. The preload table stays, so other assets keep their indexes."""
    pos = 0
    _name, pos = eb.read_string(data, pos)
    preload_count, pos = eb.read_i32(data, pos)
    for _ in range(preload_count):
        _, pos = eb.read_pptr(data, pos, big_id)
    preload_end = pos
    container_count, pos = eb.read_i32(data, pos)
    kept = []
    removed = False
    for _ in range(container_count):
        entry_at = pos
        _key, pos = eb.read_string(data, pos)
        _, pos = eb.read_i32(data, pos)
        _, pos = eb.read_i32(data, pos)
        current, pos = eb.read_pptr(data, pos, big_id)
        if current == path_id and not removed:
            removed = True
            continue
        kept.append(data[entry_at:pos])
    if not removed:
        raise ValueError(t("谱面不在包里"))
    out = data[:preload_end] + struct.pack("<i", len(kept))
    for raw in kept:
        out += raw
    return out + data[pos:]


def _files_from_drop(handle):
    query = ctypes.windll.shell32.DragQueryFileW
    query.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_uint]
    query.restype = ctypes.c_uint
    finish = ctypes.windll.shell32.DragFinish
    finish.argtypes = [ctypes.c_void_p]
    try:
        count = query(handle, 0xFFFFFFFF, None, 0)
        if count > 64:
            return []
        paths = []
        for index in range(count):
            length = query(handle, index, None, 0)
            if length > 32768:
                continue
            buffer = ctypes.create_unicode_buffer(length + 1)
            query(handle, index, buffer, length + 1)
            if buffer.value:
                paths.append(buffer.value)
        return paths
    finally:
        finish(handle)


def enable_file_drop(widget, callback):
    """Accept files dragged onto a Tk window. The returned state must be kept alive.

    The Windows callback must not touch Tk. Calling into Tk from that callback
    re-enters the interpreter and the process exits.
    """
    hwnd = widget.winfo_id()
    user32 = ctypes.windll.user32
    shell32 = ctypes.windll.shell32
    drop_message = 0x0233
    window_proc_index = -4
    result_type = ctypes.c_ssize_t
    window_proc = ctypes.WINFUNCTYPE(result_type, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    pointer = ctypes.c_void_p
    get_long = user32.GetWindowLongPtrW if ctypes.sizeof(pointer) == 8 else user32.GetWindowLongW
    set_long = user32.SetWindowLongPtrW if ctypes.sizeof(pointer) == 8 else user32.SetWindowLongW
    get_long.argtypes = [wintypes.HWND, ctypes.c_int]
    get_long.restype = pointer
    set_long.argtypes = [wintypes.HWND, ctypes.c_int, pointer]
    set_long.restype = pointer
    user32.CallWindowProcW.argtypes = [pointer, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.CallWindowProcW.restype = result_type
    shell32.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
    previous = get_long(hwnd, window_proc_index)
    state = {"paths": []}

    def poll():
        queued = state["paths"]
        state["paths"] = []
        for paths in queued:
            try:
                callback(paths)
            except Exception as exc:
                messagebox.showerror(t("打不开"), str(exc))
        try:
            widget.after(100, poll)
        except tk.TclError:
            return

    def handle(window, message, wparam, lparam):
        if message != drop_message:
            return user32.CallWindowProcW(previous, window, message, wparam, lparam)
        try:
            state["paths"].append(_files_from_drop(wparam))
        except Exception:
            pass
        return 0

    state["proc"] = window_proc(handle)
    set_long(hwnd, window_proc_index, state["proc"])
    shell32.DragAcceptFiles(hwnd, True)
    widget.after(100, poll)
    return state


def unpack_bundles(paths):
    """Write only the .assetbundle from each pak into a sibling upack folder."""
    written = []
    errors = []
    for path in paths:
        pak = Path(path)
        try:
            written.extend(up.unpack_pak(pak, pak.parent / "upack"))
        except Exception as exc:
            errors.append(f"{pak.name}: {exc}")
    return written, errors


def format_size(size):
    size = int(size or 0)
    if size <= 0:
        return "—"
    if size >= 1024 * 1024:
        text = f"{size / (1024 * 1024):.1f}".rstrip("0").rstrip(".")
        return t("{size} MB", size=text)
    if size >= 1024:
        text = f"{size / 1024:.1f}".rstrip("0").rstrip(".")
        return t("{size} KB", size=text)
    return t("{size} 字节", size=size)


def _audio_suffix(audio):
    if audio.startswith(b"OggS"):
        return ".ogg"
    if audio.startswith(b"RIFF"):
        return ".wav"
    return None


BUTTON_GAP = 8


def pack_across(widget, before=None):
    options = {"side": "left", "padx": (0, BUTTON_GAP)}
    if before is not None:
        options["before"] = before
    widget.pack(**options)


def pack_down(widget, before=None):
    options = {"anchor": "w", "pady": (0, BUTTON_GAP)}
    if before is not None:
        options["before"] = before
    widget.pack(**options)


def find_ffplay():
    bundled = ROOT.parent / "程序" / "ffplay.exe"
    if bundled.is_file():
        return str(bundled)
    found = shutil.which("ffplay")
    if found:
        return found
    for candidate in (Path(r"D:\ffmpeg\bin\ffplay.exe"), Path(r"C:\ffmpeg\bin\ffplay.exe")):
        if candidate.is_file():
            return str(candidate)
    return None


def replace_script(obj_data, script):
    name, _pos = eb.read_string(obj_data, 0)
    out = struct.pack("<i", len(name)) + name
    out += b"\x00" * ((4 - len(out) % 4) % 4)
    out += struct.pack("<i", len(script)) + script
    out += b"\x00" * ((4 - len(out) % 4) % 4)
    # Official charts keep four trailing bytes. The type tree reads them.
    return out + b"\x00" * 4


def load_unityweb(blob):
    pos = 0
    signature, pos = eb.read_cstring(blob, pos)
    if signature != "UnityWeb":
        raise ValueError(t("不是 UnityWeb assetbundle"))
    version, pos = eb.read_u32(blob, pos, ">")
    player, pos = eb.read_cstring(blob, pos)
    engine, pos = eb.read_cstring(blob, pos)
    if version != 3:
        raise ValueError(f"UnityWeb version {version} is not supported")
    serialized = eb.decompress_unityweb(blob)
    # directory name sits at the start of the decompressed block
    raw = lzma.decompress(_compressed_body(blob))
    _count, j = eb.read_i32(raw, 0, ">")
    cab_name, _j = eb.read_cstring(raw, j)
    return {
        "player": player,
        "engine": engine,
        "cab_name": cab_name,
        "serialized": serialized,
        "doc": parse_objects(serialized),
    }


def _compressed_body(blob):
    pos = 0
    _, pos = eb.read_cstring(blob, pos)
    _, pos = eb.read_u32(blob, pos, ">")
    _, pos = eb.read_cstring(blob, pos)
    _, pos = eb.read_cstring(blob, pos)
    _, pos = eb.read_u32(blob, pos, ">")
    header_size, pos = eb.read_u32(blob, pos, ">")
    _, pos = eb.read_u32(blob, pos, ">")
    level_count, pos = eb.read_i32(blob, pos, ">")
    pos += 8 * (level_count - 1)
    compressed_size, _pos = eb.read_u32(blob, pos, ">")
    return blob[header_size:header_size + compressed_size]


def save_unityweb(bundle):
    cab = bundle["cab_name"].encode("ascii") + b"\x00"
    directory = struct.pack(">i", 1) + cab + struct.pack(">II", 0, len(bundle["serialized"]))
    directory += b"\x00" * ((4 - len(directory) % 4) % 4)
    offset = len(directory)
    directory = struct.pack(">i", 1) + cab + struct.pack(">II", offset, len(bundle["serialized"]))
    directory += b"\x00" * ((4 - len(directory) % 4) % 4)
    uncompressed = directory + bundle["serialized"]
    compressed = compress_unity_lzma(uncompressed)
    prefix = b"UnityWeb\x00" + struct.pack(">I", 3)
    prefix += bundle["player"].encode("ascii") + b"\x00"
    prefix += bundle["engine"].encode("ascii") + b"\x00"
    header_size = align(len(prefix) + 32, 4)
    total = header_size + len(compressed)
    header = prefix
    header += struct.pack(">I", total)
    header += struct.pack(">I", header_size)
    header += struct.pack(">I", 1)
    header += struct.pack(">i", 1)
    header += struct.pack(">I", len(compressed))
    header += struct.pack(">I", len(uncompressed))
    header += struct.pack(">I", total)
    header += struct.pack(">I", len(directory))
    header += b"\x00" * (header_size - len(header))
    return header + compressed


def lzma_exe():
    for candidate in (ROOT / "lzma.exe", ROOT.parent / "程序" / "lzma.exe"):
        if candidate.is_file():
            return candidate
    raise RuntimeError(t("缺少 lzma.exe，不能打出游戏能读的包"))


def compress_unity_lzma(data):
    """Unity 4.6 rejects a stream that ends with an end marker. lzma.exe writes the real size and no marker."""
    exe = lzma_exe()
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "in.bin"
        dst = Path(folder) / "out.lzma"
        src.write_bytes(data)
        proc = subprocess.run(
            [str(exe), "e", str(src), str(dst), "-d19"],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if proc.returncode != 0 or not dst.is_file():
            detail = proc.stderr.decode("utf-8", "replace").strip()
            raise RuntimeError(detail or t("lzma 压缩失败"))
        return dst.read_bytes()


def pkzip_encrypt(data, password):
    k0, k1, k2 = 0x12345678, 0x23456789, 0x34567890
    for b in password:
        k0 = (k0 >> 8) ^ up._CRC[(k0 ^ b) & 255]
        k1 = ((k1 + (k0 & 255)) * 134775813 + 1) & 0xFFFFFFFF
        k2 = (k2 >> 8) ^ up._CRC[(k2 ^ (k1 >> 24)) & 255]
    out = bytearray()
    for b in data:
        t = (k2 | 2) & 0xFFFF
        c = b ^ (((t * (t ^ 1)) >> 8) & 255)
        out.append(c)
        k0 = (k0 >> 8) ^ up._CRC[(k0 ^ b) & 255]
        k1 = ((k1 + (k0 & 255)) * 134775813 + 1) & 0xFFFFFFFF
        k2 = (k2 >> 8) ^ up._CRC[(k2 ^ (k1 >> 24)) & 255]
    return bytes(out)


def build_pak(bundle_bytes, entry_name, dos_time=0x4A8C6E93):
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import pad

    compressor = zlib.compressobj(9, zlib.DEFLATED, -15)
    deflated = compressor.compress(bundle_bytes) + compressor.flush()
    crc = zlib.crc32(bundle_bytes) & 0xFFFFFFFF
    check = (dos_time >> 8) & 0xFF
    header = bytes(11) + bytes([check])
    encrypted = pkzip_encrypt(header + deflated, up.ZIP_PW)
    name = entry_name.encode("utf-8")
    extra = struct.pack("<HHQQ", 1, 16, len(bundle_bytes), len(encrypted))
    local = struct.pack(
        "<IHHHHHIIIHH",
        0x04034B50, 45, 9, 8, dos_time & 0xFFFF, (dos_time >> 16) & 0xFFFF,
        crc, 0xFFFFFFFF, 0xFFFFFFFF, len(name), len(extra),
    ) + name + extra + encrypted
    # Mono's SharpZipLib treats these entries as Zip64 and reads 8-byte sizes.
    descriptor = struct.pack("<IIQQ", 0x08074B50, crc, len(encrypted), len(bundle_bytes))
    cd = struct.pack(
        "<IHHHHHHIIIHHHHHII",
        0x02014B50, 51, 45, 9, 8, dos_time & 0xFFFF, (dos_time >> 16) & 0xFFFF,
        crc, 0xFFFFFFFF, 0xFFFFFFFF, len(name), len(extra), 0, 0, 0, 0, 0,
    ) + name + extra
    eocd = struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, 1, 1, len(cd), len(local) + len(descriptor), 0)
    zip_bytes = local + descriptor + cd + eocd
    return AES.new(up.aes_key(), AES.MODE_ECB).encrypt(pad(zip_bytes, 16))


def container_map(doc):
    bundle = next(obj for obj in doc["objects"] if obj["class_id"] == 142)
    return dict(eb.container_paths(bundle["data"], doc["big_id"]))


def set_asset_name(data, new_name):
    _name, pos = eb.read_string(data, 0)
    return pack_string(new_name) + data[pos:]


def rewrite_container_keys(data, big_id, names_by_id):
    """Replace AssetBundle container keys. names_by_id maps path id to raw name bytes."""
    pos = 0
    _, pos = eb.read_string(data, pos)
    count, pos = eb.read_i32(data, pos)
    for _ in range(count):
        _, pos = eb.read_pptr(data, pos, big_id)
    preload_end = pos
    count, pos = eb.read_i32(data, pos)
    entries = []
    changed = False
    for _ in range(count):
        key, pos = eb.read_string(data, pos)
        key_end = pos
        _, pos = eb.read_i32(data, pos)
        _, pos = eb.read_i32(data, pos)
        path_id, pos = eb.read_pptr(data, pos, big_id)
        new_name = names_by_id.get(path_id, key)
        if new_name != key:
            changed = True
        entries.append((new_name, data[key_end:pos]))
    if not changed:
        return data
    entries.sort(key=lambda item: item[0])
    out = data[:preload_end] + struct.pack("<i", count)
    for key, rest in entries:
        out += pack_string(key) + rest
    return out + data[pos:]


def gameobject_name_span(data):
    count = struct.unpack_from("<i", data, 0)[0]
    pos = 4 + count * 12 + 4
    _name, end = eb.read_string(data, pos)
    return _name, pos, end


def set_gameobject_name(data, new_name):
    name, pos, end = gameobject_name_span(data)
    if name == new_name:
        return data
    return data[:pos] + pack_string(new_name) + data[end:]


def text_of(obj):
    _name, pos = eb.read_string(obj["data"], 0)
    script, _pos = eb.read_string(obj["data"], pos)
    return script


def object_map(doc):
    return {obj["path_id"]: obj for obj in doc["objects"]}


def read_playing(obj, big_id):
    reader = Reader(obj["data"], big_id)
    reader.mono_base()
    count = reader.i32()
    charts = [reader.pptr() for _ in range(count)]
    music = reader.pptr()
    return charts, music


def pack_string(raw):
    out = struct.pack("<i", len(raw)) + raw
    return out + b"\x00" * ((4 - len(out) % 4) % 4)


def text_of_bytes(raw):
    return raw.decode("utf-8", "replace")


def parse_preview(data, big_id):
    reader = Reader(data, big_id)
    reader.mono_base()
    head = data[:reader.p]
    song_id = reader.string()
    song_name = reader.string()
    singer = reader.string()
    fixed_at = reader.p
    reader.pptr()
    reader.i32()
    fixed = data[fixed_at:reader.p]
    star_count = reader.i32()
    stars = [reader.i32() for _ in range(star_count)]
    score_count = reader.i32()
    reader.p += 4 * score_count
    music = reader.pptr()
    reader.i32()
    for _ in range(3):
        count = reader.i32()
        reader.p += 4 * count
    diff_count = reader.i32()
    bpms = []
    diff_pos = []
    for _ in range(diff_count):
        diff_pos.append(reader.p)
        bpms.append(reader.i32())
        reader.p += 16
    return {
        "head": head,
        "song_id": song_id,
        "song_name": song_name,
        "singer": singer,
        "fixed": fixed,
        "stars": stars,
        "music": music,
        "bpms": bpms,
        "tail": data[reader.p:],
        "diff_pos": diff_pos,
    }


def level_from_star(star):
    """The select screen prints the stored star plus one."""
    if star in (None, -1):
        return None
    star = int(star)
    if star < 0:
        return None
    return star + 1


def star_from_level(level):
    level = int(level)
    if level < 1:
        raise ValueError(t("星级从 1 开始"))
    return level - 1


def rewrite_preview(data, big_id, song_id, song_name, singer, stars, bpms):
    reader = Reader(data, big_id)
    reader.mono_base()
    head = data[:reader.p]
    reader.string()
    reader.string()
    reader.string()
    fixed_at = reader.p
    reader.pptr()
    reader.i32()
    fixed = data[fixed_at:reader.p]
    star_count = reader.i32()
    reader.p += 4 * star_count
    after_stars = reader.p
    score_count = reader.i32()
    reader.p += 4 * score_count
    reader.pptr()
    reader.i32()
    for _ in range(3):
        count = reader.i32()
        reader.p += 4 * count
    diff_count_at = reader.p
    diff_count = reader.i32()
    middle = data[after_stars:diff_count_at]
    diffs = []
    for index in range(diff_count):
        bpm = reader.i32()
        rest = data[reader.p:reader.p + 16]
        reader.p += 16
        if index < len(bpms) and bpms[index] is not None:
            bpm = int(bpms[index])
        diffs.append(struct.pack("<i", bpm) + rest)
    tail = data[reader.p:]
    stars = [int(star) for star in stars]
    if len(stars) < star_count:
        stars = stars + [-1] * (star_count - len(stars))
    # The select screen indexes stars[0..2] for every song. A short array throws
    # while building the list. star < 0 keeps that difficulty from listing the song.
    while len(stars) < 3:
        stars.append(-1)
    # Opening 大师 still reads difficultyInfos[2] for the song on screen, even
    # when that star is -1 and the song is not listed. A short array throws
    # first, so the list never refreshes and the old songs stay up as LV 0.
    while len(diffs) < 3:
        if diffs:
            diffs.append(diffs[-1])
        else:
            diffs.append(struct.pack("<i", 0) + b"\x00" * 16)
    star_count = len(stars)
    out = head + pack_string(song_id) + pack_string(song_name) + pack_string(singer) + fixed
    out += struct.pack("<i", star_count)
    out += b"".join(struct.pack("<i", int(star)) for star in stars)
    out += middle + struct.pack("<i", len(diffs)) + b"".join(diffs) + tail
    return out


def replace_audio(obj_data, audio):
    for sig in (b"OggS", b"RIFF"):
        at = obj_data.find(sig)
        if at < 4:
            continue
        size = struct.unpack_from("<i", obj_data, at - 4)[0]
        if size <= 0 or at + size > len(obj_data):
            continue
        out = obj_data[:at - 4] + struct.pack("<i", len(audio)) + audio
        return out + b"\x00" * ((4 - len(out) % 4) % 4)
    raise ValueError(t("音频对象里没有 Ogg 或 Wav 数据"))


def texture_info(obj_data):
    """Unity Texture2D. Format 5 stores bottom-up pixels as A,R,G,B."""
    name, pos = eb.read_string(obj_data, 0)
    if pos + 16 > len(obj_data):
        raise ValueError(t("封面对象太短"))
    width, height, complete, fmt = struct.unpack_from("<iiii", obj_data, pos)
    if width <= 0 or height <= 0:
        raise ValueError(t("封面尺寸无效"))
    image_len = width * height * 4 if fmt == 5 else complete
    image_at = None
    for at in range(pos + 16, len(obj_data) - 4, 4):
        size = struct.unpack_from("<i", obj_data, at)[0]
        if size == image_len and at + 4 + size <= len(obj_data) and len(obj_data) - (at + 4 + size) < 16:
            image_at = at + 4
            break
    if image_at is None:
        raise ValueError(t("封面里没有像素数据"))
    return {
        "name": name,
        "width": width,
        "height": height,
        "format": fmt,
        "image_at": image_at,
        "image_len": image_len,
    }


def _paeth(left, up, upper_left):
    estimate = left + up - upper_left
    left_distance = abs(estimate - left)
    up_distance = abs(estimate - up)
    upper_left_distance = abs(estimate - upper_left)
    if left_distance <= up_distance and left_distance <= upper_left_distance:
        return left
    if up_distance <= upper_left_distance:
        return up
    return upper_left


def decode_png(data):
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(t("请选择 PNG 图片"))
    pos = 8
    header = None
    parts = []
    while pos + 8 <= len(data):
        length = int.from_bytes(data[pos:pos + 4], "big")
        kind = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            header = chunk
        elif kind == b"IDAT":
            parts.append(chunk)
        elif kind == b"IEND":
            break
    if header is None or not parts:
        raise ValueError(t("这张 PNG 不完整"))
    width, height, bit_depth, color, _comp, _filt, interlace = struct.unpack(">IIBBBBB", header)
    if bit_depth != 8 or interlace != 0 or color not in (2, 6):
        raise ValueError(t("请使用 24 位或 32 位、不交错的 PNG"))
    channels = 4 if color == 6 else 3
    stride = width * channels
    raw = zlib.decompress(b"".join(parts))
    expected = height * (1 + stride)
    if len(raw) < expected:
        raise ValueError(t("这张 PNG 的像素不完整"))
    rows = []
    cursor = 0
    previous = bytearray(stride)
    for _y in range(height):
        filter_type = raw[cursor]
        cursor += 1
        scan = bytearray(raw[cursor:cursor + stride])
        cursor += stride
        recon = bytearray(stride)
        for x in range(stride):
            left = recon[x - channels] if x >= channels else 0
            up = previous[x]
            upper_left = previous[x - channels] if x >= channels else 0
            if filter_type == 0:
                value = scan[x]
            elif filter_type == 1:
                value = (scan[x] + left) & 255
            elif filter_type == 2:
                value = (scan[x] + up) & 255
            elif filter_type == 3:
                value = (scan[x] + ((left + up) // 2)) & 255
            elif filter_type == 4:
                value = (scan[x] + _paeth(left, up, upper_left)) & 255
            else:
                raise ValueError(t("这张 PNG 的扫描行无法读取"))
            recon[x] = value
        previous = recon
        if channels == 3:
            rgba = bytearray(width * 4)
            for x in range(width):
                rgba[x * 4:x * 4 + 3] = recon[x * 3:x * 3 + 3]
                rgba[x * 4 + 3] = 255
            rows.append(rgba)
        else:
            rows.append(recon)
    return width, height, b"".join(rows)


def encode_png(width, height, rgba):
    if len(rgba) != width * height * 4:
        raise ValueError(t("封面像素数量不对"))
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw += rgba[y * stride:(y + 1) * stride]

    def chunk(kind, payload):
        return (
            struct.pack(">I", len(payload))
            + kind
            + payload
            + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def texture_rgba(obj_data):
    info = texture_info(obj_data)
    if info["format"] != 5:
        raise ValueError(t(
            "这张封面是压缩格式（{width}×{height}），只能替换 32 位未压缩封面",
            width=info["width"],
            height=info["height"],
        ))
    pixels = obj_data[info["image_at"]:info["image_at"] + info["image_len"]]
    width, height = info["width"], info["height"]
    rgba = bytearray(width * height * 4)
    for y in range(height):
        src = (height - 1 - y) * width * 4
        dst = y * width * 4
        for _x in range(width):
            alpha, red, green, blue = pixels[src:src + 4]
            rgba[dst:dst + 4] = bytes((red, green, blue, alpha))
            src += 4
            dst += 4
    return info, bytes(rgba)


def replace_texture(obj_data, png):
    info, _current = texture_rgba(obj_data)
    width, height, rgba = decode_png(png)
    if (width, height) != (info["width"], info["height"]):
        raise ValueError(t(
            "封面必须是 {width}×{height} 的 PNG，这张是 {got_width}×{got_height}",
            width=info["width"],
            height=info["height"],
            got_width=width,
            got_height=height,
        ))
    argb = bytearray(info["image_len"])
    for y in range(height):
        src = (height - 1 - y) * width * 4
        dst = y * width * 4
        for _x in range(width):
            red, green, blue, alpha = rgba[src:src + 4]
            argb[dst:dst + 4] = bytes((alpha, red, green, blue))
            src += 4
            dst += 4
    start = info["image_at"]
    return obj_data[:start] + bytes(argb) + obj_data[start + info["image_len"]:]


def set_chart_bpm(script, bpm):
    text = script.decode("utf-8")
    updated, count = re.subn(
        r'(<songinfo\b[^>]*\bbpm=")[^"]*(")',
        rf"\g<1>{int(bpm)}\2",
        text,
        count=1,
    )
    if count != 1:
        raise ValueError(t("谱面里没有 bpm 属性"))
    return updated.encode("utf-8")


def bpm_of(script):
    text = script.decode("utf-8", "replace")
    marker = 'bpm="'
    at = text.find(marker)
    if at < 0:
        return ""
    end = text.find('"', at + len(marker))
    return text[at + len(marker):end]


def load_source(path):
    path = Path(path)
    raw = path.read_bytes()
    if raw.startswith(b"UnityWeb"):
        return path.name, raw, 0x4A8C6E93, False
    zip_bytes = up.decrypt_pak(raw)
    dos_time = struct.unpack_from("<I", zip_bytes, 10)[0]
    entries = up.extract_entries(zip_bytes, up.ZIP_PW)
    name, data = entries[0]
    return name, data, dos_time, True


def sibling_preview(path):
    path = Path(path)
    stem = path.stem
    if stem.startswith("preview_"):
        other = path.with_name(stem[len("preview_"):] + path.suffix)
    else:
        other = path.with_name("preview_" + path.name)
    return other if other.is_file() else None


class PackedBundle:
    def __init__(self, path):
        self.path = Path(path)
        self.entry_name, blob, self.dos_time, self.from_pak = load_source(path)
        self.bundle = load_unityweb(blob)
        self.doc = self.bundle["doc"]
        self.names = {path_id: name for name, path_id in container_map(self.doc).items()}
        self.dirty = False

    def commit(self):
        self.bundle["serialized"] = rebuild_serialized(self.doc)
        self.doc = parse_objects(self.bundle["serialized"])
        self.bundle["doc"] = self.doc
        self.names = {path_id: name for name, path_id in container_map(self.doc).items()}

    def bundle_bytes(self):
        self.commit()
        # Unity refuses to load two bundles that still carry the donor song's id.
        self.bundle["cab_name"] = "CAB-" + uuid.uuid4().hex
        return save_unityweb(self.bundle)

    def pak_bytes(self, entry_name=None):
        return build_pak(self.bundle_bytes(), entry_name or self.entry_name, self.dos_time)

    def mono(self):
        return next(obj for obj in self.doc["objects"] if obj["class_id"] == 114)


class Song:
    def __init__(self, path):
        opened = PackedBundle(path)
        preview_names = set(opened.names.values())
        if opened.path.stem.startswith("preview_") or "previewmusicinfo" in preview_names:
            self.preview = opened
            main_path = sibling_preview(opened.path)
            if main_path is None:
                raise ValueError(t("这是预览包，旁边没有正式曲 pak / assetbundle"))
            self.main = PackedBundle(main_path)
        else:
            self.main = opened
            self.preview = None
            other = sibling_preview(opened.path)
            if other is not None:
                try:
                    self.preview = PackedBundle(other)
                except Exception:
                    self.preview = None
        self.opened = opened
        self.path = self.main.path
        mono = self.main.mono()
        self.chart_ids, self.music_id = read_playing(mono, self.main.doc["big_id"])
        self.song_id = self.path.stem.encode("utf-8")
        self.song_name = self.song_id
        self.singer = b""
        self.stars = []
        self.preview_music_id = 0
        self._read_preview()
        self.can_replace_preview = bool(
            self.preview is not None and self.preview.from_pak and self.preview_music_id
        )
        self.replaced = set()

    def song_file_stem(self):
        raw = self._show(self.song_id).strip()
        safe = "".join(ch for ch in raw if ch not in '\\/:*?"<>|')
        if safe:
            return safe
        stem = self.main.path.stem
        if stem.startswith("preview_"):
            stem = stem[len("preview_"):]
        return stem

    def _read_preview(self):
        if self.preview is None:
            return
        info = parse_preview(self.preview.mono()["data"], self.preview.doc["big_id"])
        self.song_id = info["song_id"]
        self.song_name = info["song_name"]
        self.singer = info["singer"]
        self.stars = info["stars"]
        self.preview_music_id = info["music"]
        self.preview_bpms = info["bpms"]

    def _show(self, raw):
        return text_of_bytes(raw) if isinstance(raw, (bytes, bytearray)) else str(raw)

    def rows(self):
        by_id = object_map(self.main.doc)
        rows = []
        for index, path_id in enumerate(self.chart_ids):
            star = self.stars[index] if index < len(self.stars) else None
            if not path_id or path_id not in by_id:
                rows.append({"index": index, "path_id": 0, "name": "", "star": star, "size": 0, "bpm": ""})
                continue
            script = text_of(by_id[path_id])
            rows.append({
                "index": index,
                "path_id": path_id,
                "name": self.main.names.get(path_id, str(path_id)),
                "star": star,
                "size": len(script),
                "bpm": bpm_of(script),
            })
        return rows

    def add_chart(self, index, name, script):
        if index < 0 or index >= len(self.chart_ids) or self.chart_ids[index]:
            raise ValueError(t("这个难度不是空的"))
        cleaned = name.strip()
        if not cleaned or "/" in cleaned or "\\" in cleaned:
            raise ValueError(t("谱面名字不能为空，也不能包含路径"))
        if cleaned in self.main.names.values():
            raise ValueError(t("已经有叫 {name} 的文件", name=cleaned))
        raw = cleaned.encode("utf-8")
        path_id = add_text_asset(self.main.doc, raw, script)
        mono = self.main.mono()
        mono["data"] = set_chart_slot(mono["data"], self.main.doc["big_id"], index, path_id)
        bundle = next(obj for obj in self.main.doc["objects"] if obj["class_id"] == 142)
        bundle["data"] = add_bundle_asset(bundle["data"], self.main.doc["big_id"], raw, path_id)
        self.chart_ids[index] = path_id
        self.main.dirty = True
        self.main.commit()

    def delete_chart(self, index):
        if index < 0 or index >= len(self.chart_ids) or not self.chart_ids[index]:
            raise ValueError(t("这个难度没有谱面"))
        path_id = self.chart_ids[index]
        mono = self.main.mono()
        mono["data"] = clear_chart_slot(mono["data"], self.main.doc["big_id"], index)
        bundle = next(obj for obj in self.main.doc["objects"] if obj["class_id"] == 142)
        bundle["data"] = remove_bundle_asset(bundle["data"], self.main.doc["big_id"], path_id)
        self.chart_ids[index] = 0
        self.replaced.discard(path_id)
        self.main.dirty = True
        self.main.commit()
        if self.preview is None:
            return
        # star < 0 is how an official song stays out of a difficulty it has no chart for.
        stars = [int(star) for star in self.stars]
        while len(stars) < max(3, len(self.chart_ids)):
            stars.append(-1)
        stars[index] = -1
        self.apply_info(self.song_id, self.song_name, self.singer, stars, [])

    def replace(self, path_id, script):
        obj = object_map(self.main.doc)[path_id]
        obj["data"] = replace_script(obj["data"], script)
        self.replaced.add(path_id)
        self.main.dirty = True
        self.main.commit()

    def replace_main_audio(self, audio):
        obj = object_map(self.main.doc)[self.music_id]
        obj["data"] = replace_audio(obj["data"], audio)
        self.main.dirty = True
        self.main.commit()

    def rename_charts(self, names):
        current = dict(self.main.names)
        finals = dict(current)
        for path_id, name in names.items():
            if path_id not in current:
                raise ValueError(t("没有这个谱面"))
            cleaned = name.strip()
            if not cleaned or "/" in cleaned or "\\" in cleaned:
                raise ValueError(t("谱面名字不能为空，也不能包含路径"))
            finals[path_id] = cleaned
        if finals == current:
            return
        if len(set(finals.values())) != len(finals):
            raise ValueError(t("谱面名字重复"))
        bundle = next(obj for obj in self.main.doc["objects"] if obj["class_id"] == 142)
        raw_names = {path_id: name.encode("utf-8") for path_id, name in finals.items() if name != current.get(path_id)}
        bundle["data"] = rewrite_container_keys(bundle["data"], self.main.doc["big_id"], raw_names)
        for path_id, raw in raw_names.items():
            chart = object_map(self.main.doc)[path_id]
            chart["data"] = set_asset_name(chart["data"], raw)
        self.main.dirty = True
        self.main.commit()

    def replace_preview_audio(self, audio):
        if not self.can_replace_preview or not self.preview_music_id:
            raise ValueError(t("旁边没有 preview pak，不能替换预览音频"))
        obj = object_map(self.preview.doc)[self.preview_music_id]
        obj["data"] = replace_audio(obj["data"], audio)
        self.preview.dirty = True
        self.preview.commit()
        self._read_preview()

    def cover_object(self):
        if self.preview is None:
            raise ValueError(t("旁边没有预览包，封面在 preview 里"))
        textures = [obj for obj in self.preview.doc["objects"] if obj["class_id"] == 28]
        for obj in textures:
            name, _pos = eb.read_string(obj["data"], 0)
            if name == b"song_info":
                return obj
        if textures:
            return textures[0]
        raise ValueError(t("预览包里没有封面"))

    def cover_label(self):
        try:
            info = texture_info(self.cover_object()["data"])
        except ValueError:
            return ""
        return f"{info['width']}×{info['height']}"

    def export_cover_png(self):
        _info, rgba = texture_rgba(self.cover_object()["data"])
        info = texture_info(self.cover_object()["data"])
        return encode_png(info["width"], info["height"], rgba)

    def replace_cover(self, png):
        obj = self.cover_object()
        obj["data"] = replace_texture(obj["data"], png)
        self.preview.dirty = True
        self.preview.commit()

    def _rename_root(self, packed, go_name, key_name):
        go = next(obj for obj in packed.doc["objects"] if obj["class_id"] == 1)
        renamed = set_gameobject_name(go["data"], go_name)
        key_text = key_name.decode("utf-8")
        if renamed == go["data"] and packed.names.get(go["path_id"]) == key_text:
            return
        go["data"] = renamed
        bundle = next(obj for obj in packed.doc["objects"] if obj["class_id"] == 142)
        bundle["data"] = rewrite_container_keys(
            bundle["data"], packed.doc["big_id"], {go["path_id"]: key_name}
        )
        packed.dirty = True
        packed.commit()

    def sync_names(self):
        """Point the bundle root at the song id. The game loads that object."""
        raw = self.song_id if isinstance(self.song_id, (bytes, bytearray)) else str(self.song_id).encode("utf-8")
        if not raw:
            return
        key = raw.decode("utf-8", "replace").lower().encode("utf-8")
        self._rename_root(self.main, bytes(raw), key)
        if self.preview is not None:
            self._rename_root(self.preview, b"preview_" + bytes(raw), b"preview_" + key)

    def apply_info(self, song_id, song_name, singer, stars, bpms):
        if self.preview is None:
            raise ValueError(t("旁边没有预览包，歌曲信息写在 preview 里"))
        stored_stars = [int(star) for star in stars]
        listed = max((index + 1 for index, star in enumerate(stored_stars) if star >= 0), default=0)
        info_changed = (
            song_id != self.song_id
            or song_name != self.song_name
            or singer != self.singer
            or stored_stars != [int(star) for star in self.stars]
            or listed > len(self.preview_bpms)
        )
        if info_changed:
            info_obj = self.preview.mono()
            info_obj["data"] = rewrite_preview(
                info_obj["data"], self.preview.doc["big_id"], song_id, song_name, singer, stars, []
            )
            self.preview.dirty = True
            self.preview.commit()
            self._read_preview()
        self.sync_names()
        for index, path_id in enumerate(self.chart_ids):
            if not path_id or index >= len(bpms) or bpms[index] is None:
                continue
            chart = object_map(self.main.doc)[path_id]
            chart["data"] = replace_script(chart["data"], set_chart_bpm(text_of(chart), bpms[index]))
            self.main.dirty = True
        if self.main.dirty:
            self.main.commit()

    def audio_bytes(self, which):
        if which == "main":
            return eb.source_bytes(object_map(self.main.doc)[self.music_id]["data"], 83) or b""
        if self.preview is None or not self.preview_music_id:
            return b""
        return eb.source_bytes(object_map(self.preview.doc)[self.preview_music_id]["data"], 83) or b""

    def audio_size(self, which):
        return len(self.audio_bytes(which))

    def save_pair(self, chosen, as_pak):
        self.sync_names()
        chosen = Path(chosen)
        ext = ".pak" if as_pak else ".assetbundle"
        folder = chosen.parent
        song = self.song_file_stem()
        written = []
        blob = self.main.pak_bytes(chosen.stem + ".assetbundle") if as_pak else self.main.bundle_bytes()
        chosen.write_bytes(blob)
        written.append(chosen)
        if self.preview is not None and self.preview.dirty:
            preview_path = folder / f"preview_{song}{ext}"
            blob = self.preview.pak_bytes(preview_path.stem + ".assetbundle") if as_pak else self.preview.bundle_bytes()
            preview_path.write_bytes(blob)
            written.append(preview_path)
        return written


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TopStar2 pak Tool")
        self.geometry("900x600")
        self.resizable(True, False)
        self.song = None
        self.rows = []
        self.cover_photo = None
        self._player = None
        self._phrases = []
        self._refreshing = False
        self._level_index = None
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        top = ttk.Frame(self, padding=(8, 8, 8, 0))
        top.pack(fill="x")
        self.lang_button = ttk.Button(
            top, text=self._other_language(), command=self.toggle_language, style="Toolbutton"
        )
        self.lang_button.pack(side="right", padx=(24, 0))
        self._button(top, "打开 pak / assetbundle", self.open_file)
        self._button(top, "解包 pak", self.unpack_paks)
        self._button(top, "提取铺面", self.extract_chart)
        self._button(top, "提取正式音频", self.extract_main_audio)
        self.extract_preview_button = self._button(top, "提取预览音频", self.extract_preview_audio, pack=False)
        self.export_cover_button = self._button(top, "提取封面", self.export_cover, pack=False)
        self.hint = tk.StringVar(value=t("把 pak 拖进窗口，或点左边按钮打开"))
        self.hint_label = ttk.Label(self, textvariable=self.hint)
        self.hint_label.pack(fill="x", padx=8, pady=(6, 0))
        form = ttk.Frame(self, padding=(8, 8, 8, 0))
        form.pack(fill="x")
        self.song_id = tk.StringVar()
        self.song_name = tk.StringVar()
        self.singer = tk.StringVar()
        self.audio_info = tk.StringVar(value="")
        self.info = tk.StringVar(value="")
        self.info_label = ttk.Label(form, textvariable=self.info)
        self.info_label.pack(side="right")
        widths = {"歌曲 ID": 12, "歌名": 26, "歌手": 16}
        for key, var in (("歌曲 ID", self.song_id), ("歌名", self.song_name), ("歌手", self.singer)):
            self._label(form, key).pack(side="left")
            ttk.Entry(form, textvariable=var, width=widths[key]).pack(side="left", padx=(2, 10))
        self._button(form, "应用歌曲信息", self.apply_info, pack=False).pack(side="left")
        ttk.Label(self, textvariable=self.audio_info).pack(anchor="w", padx=8)
        media = ttk.Frame(self, padding=(8, 4))
        media.pack(fill="x")
        self.cover_view = ttk.Label(media)
        self.cover_view.pack(side="left")
        plays = ttk.Frame(media)
        plays.pack(side="left", padx=(8, 0))
        pack_down(self._button(plays, "播放正式音频", self.play_main, pack=False))
        self.play_preview_button = self._button(plays, "播放预览音频", self.play_preview, pack=False)
        self.stop_audio_button = self._button(plays, "停止播放", self.stop_audio, pack=False)
        pack_down(self.stop_audio_button)
        self.name_vars = []
        self.star_vars = []
        self.bpm_vars = []
        columns = ("diff", "name", "star", "bpm", "size", "state")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=3)
        self._headings = ("难度", "谱面", "星级", None, "大小", "状态")
        for key, heading, width in zip(columns, self._headings, self._column_widths()):
            self.tree.heading(key, text="BPM" if heading is None else t(heading))
            self.tree.column(key, width=width, anchor="center")
        self.tree.pack(fill="x", padx=8, pady=(8, 4))
        self.tree.bind("<<TreeviewSelect>>", self._on_select_level)
        self.level_bar = ttk.Frame(self, padding=(8, 0))
        self.level_bar.pack(fill="x")
        self.level_caption = ttk.Label(self.level_bar)
        self.level_caption.pack(side="left")
        self.level_fields = ttk.Frame(self.level_bar)
        self._label(self.level_fields, "名字").pack(side="left")
        self.name_entry = ttk.Entry(self.level_fields, width=16)
        self.name_entry.pack(side="left", padx=(2, 8))
        self._label(self.level_fields, "星级").pack(side="left")
        self.star_entry = ttk.Entry(self.level_fields, width=6)
        self.star_entry.pack(side="left", padx=(2, 8))
        ttk.Label(self.level_fields, text="BPM").pack(side="left")
        self.bpm_entry = ttk.Entry(self.level_fields, width=8)
        self.bpm_entry.pack(side="left", padx=(2, 0))
        self._show_level(None)
        buttons = ttk.Frame(self, padding=(8, 8))
        buttons.pack(fill="x")
        edits = ttk.Frame(buttons)
        edits.pack(side="left")
        saves = ttk.Frame(buttons)
        saves.pack(side="right")
        self._button(edits, "替换选中的谱面", self.replace_selected)
        self._button(edits, "删除选中的谱面", self.delete_selected)
        self._button(edits, "替换正式音频", self.replace_main_audio)
        self.preview_button = self._button(edits, "替换预览音频", self.replace_preview_audio, pack=False)
        self.replace_cover_button = self._button(edits, "替换封面", self.replace_cover, pack=False)
        self.save_button = tk.Button(
            saves,
            text=t("保存"),
            command=self.save,
            bg="#1f6feb",
            fg="white",
            activebackground="#1a5fd0",
            activeforeground="white",
            relief="flat",
            padx=12,
            pady=2,
            cursor="hand2",
        )
        self._phrases.append((self.save_button, "保存"))
        self.save_button.pack(side="right")
        self.update_idletasks()
        self._drop_proc = enable_file_drop(self, self.open_dropped)
        self._fit_window()

    def _show_level(self, index):
        self._level_index = index
        if index is None or index >= len(self.name_vars):
            self.level_fields.pack_forget()
            self.level_caption.configure(text=t("先在列表里选中一个难度。"))
            return
        self.level_caption.configure(text=t("难度 {n}", n=index + 1))
        self.level_fields.pack(side="left", padx=(8, 0))
        self.name_entry.configure(state="normal", textvariable=self.name_vars[index])
        self.star_entry.configure(state="normal", textvariable=self.star_vars[index])
        self.bpm_entry.configure(state="normal", textvariable=self.bpm_vars[index])

    def _on_select_level(self, _event=None):
        if self._refreshing:
            return
        row = self.selected_row()
        self._show_level(None if row is None else row["index"])

    def _button(self, parent, key, command, pack=True):
        button = ttk.Button(parent, text=t(key), command=command)
        self._phrases.append((button, key))
        if pack:
            pack_across(button)
        return button

    def _label(self, parent, key):
        label = ttk.Label(parent, text=t(key))
        self._phrases.append((label, key))
        return label

    def _other_language(self):
        return "English" if i18n.chinese else "中文"

    def _fit_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        if width < 100:
            size = self.geometry().split("+", 1)[0]
            width = int(size.split("x", 1)[0] or 900)
        height = self.winfo_reqheight()
        if height < 100:
            return
        self.geometry(f"{width}x{height}")

    def _column_widths(self):
        if i18n.chinese:
            return (70, 160, 70, 70, 100, 80)
        return (110, 160, 70, 70, 80, 90)

    def toggle_language(self):
        i18n.set_chinese(not i18n.chinese)
        for widget, key in self._phrases:
            widget.configure(text=t(key))
        self.lang_button.configure(text=self._other_language())
        columns = ("diff", "name", "star", "bpm", "size", "state")
        for key, heading, width in zip(columns, self._headings, self._column_widths()):
            self.tree.heading(key, text="BPM" if heading is None else t(heading))
            self.tree.column(key, width=width)
        if self.song is None:
            self.hint.set(t("把 pak 拖进窗口，或点左边按钮打开"))
            self._fit_window()
        else:
            self.refresh()
        self._show_level(self._level_index)

    def open_dropped(self, paths):
        chosen = None
        for path in paths:
            name = Path(path).name.lower()
            if not name.endswith((".pak", ".assetbundle")):
                continue
            if not name.startswith("preview_"):
                chosen = path
                break
            if chosen is None:
                chosen = path
        if chosen is None:
            messagebox.showerror(t("打不开"), t("请把 pak 或 assetbundle 拖进来。"))
            return
        self.load_song(chosen)

    def unpack_paks(self):
        if self.song is None:
            messagebox.showerror(t("还没有打开"), t("先打开要解包的 pak。"))
            return
        paths = []
        for bundle in (self.song.main, self.song.preview):
            if bundle is None or not bundle.from_pak:
                continue
            if bundle.path not in paths:
                paths.append(bundle.path)
        if not paths:
            messagebox.showerror(t("不用解包"), t("当前打开的已经是 assetbundle。"))
            return
        written, errors = unpack_bundles(paths)
        lines = [str(path) for path in written]
        if errors:
            lines.append("")
            lines.extend(errors)
        if not lines:
            messagebox.showerror(t("没有解出来"), t("没有写出 assetbundle。"))
            return
        title = t("解包完成") if not errors else t("有的包没解开")
        messagebox.showinfo(title, "\n".join(lines))

    def open_file(self):
        path = filedialog.askopenfilename(
            title=t("打开歌曲"),
            filetypes=[("TopStar", "*.pak *.assetbundle"), (t("全部"), "*.*")],
        )
        if path:
            self.load_song(path)

    def load_song(self, path):
        try:
            self.song = Song(path)
        except Exception as exc:
            messagebox.showerror(t("打不开"), str(exc))
            return
        self.refresh()

    def refresh(self):
        self._refreshing = True
        song = self.song
        self.hint_label.pack_forget()
        self.song_id.set(song._show(song.song_id))
        self.song_name.set(song._show(song.song_name))
        self.singer.set(song._show(song.singer))
        cover = song.cover_label()
        parts = [t("正式音频 {size}", size=format_size(song.audio_size("main")))]
        if song.can_replace_preview:
            parts.append(t("预览音频 {size}", size=format_size(song.audio_size("preview"))))
        if cover:
            parts.append(t("封面 {size}", size=cover))
        self.audio_info.set("    ".join(parts))
        self.preview_button.pack_forget()
        self.extract_preview_button.pack_forget()
        self.play_preview_button.pack_forget()
        self.export_cover_button.pack_forget()
        self.replace_cover_button.pack_forget()
        if song.can_replace_preview:
            pack_across(self.preview_button)
            pack_across(self.extract_preview_button)
            pack_down(self.play_preview_button, before=self.stop_audio_button)
        if cover:
            pack_across(self.export_cover_button)
            pack_across(self.replace_cover_button)
        self.show_cover()
        self.info.set(t("来源 {name}", name=song.path.name))
        picked = self.tree.selection()
        keep = int(picked[0]) if picked else None
        self.tree.delete(*self.tree.get_children())
        self.rows = song.rows()
        self.tree.configure(height=max(len(self.rows), 1))
        self.name_vars = []
        self.star_vars = []
        self.bpm_vars = []
        for row in self.rows:
            level = level_from_star(row["star"])
            star = "—" if level is None else level
            state = t("已替换") if row["path_id"] in song.replaced else ""
            name = row["name"] or t("无谱面")
            self.tree.insert("", "end", iid=str(row["index"]), values=(
                t("难度 {n}", n=row["index"] + 1),
                name, star, row["bpm"] or "—", format_size(row["size"]), state,
            ))
            self.name_vars.append(tk.StringVar(value=row["name"]))
            self.star_vars.append(tk.StringVar(value="" if level is None else str(level)))
            self.bpm_vars.append(tk.StringVar(value="" if not row["bpm"] else str(row["bpm"])))
        self._refreshing = False
        if not self.rows:
            self._show_level(None)
            self._fit_window()
            return
        index = keep if keep is not None and keep < len(self.rows) else 0
        self.tree.selection_set(str(index))
        self.tree.focus(str(index))
        self._show_level(index)
        self._fit_window()

    def selected_row(self):
        picked = self.tree.selection()
        if not picked or self.song is None:
            return None
        return self.rows[int(picked[0])]

    def replace_selected(self):
        row = self.selected_row()
        if row is None:
            return
        path = filedialog.askopenfilename(
            title=t("替换 {name}", name=row["name"]),
            filetypes=[(t("谱面"), "*.xml *.txt"), (t("全部"), "*.*")],
        )
        if not path:
            return
        script = Path(path).read_bytes()
        if not script.lstrip().startswith(b"<?xml") and not script.lstrip().startswith(b"<root"):
            if not messagebox.askyesno(t("不是 XML"), t("这个文件看起来不是谱面 XML，仍然替换吗？")):
                return
        try:
            if row["path_id"]:
                self.song.replace(row["path_id"], script)
            else:
                name = self.name_vars[row["index"]].get().strip() or Path(path).stem
                bpm_text = self.bpm_vars[row["index"]].get().strip()
                if bpm_text:
                    script = set_chart_bpm(script, int(bpm_text))
                self.song.add_chart(row["index"], name, script)
                star_text = self.star_vars[row["index"]].get().strip()
                if star_text and self.song.preview is not None:
                    stars = list(self.song.stars) or [-1] * len(self.song.chart_ids)
                    while len(stars) < len(self.song.chart_ids):
                        stars.append(-1)
                    stars[row["index"]] = star_from_level(star_text)
                    self.song.apply_info(
                        self.song.song_id, self.song.song_name, self.song.singer,
                        stars, [None] * len(self.song.chart_ids),
                    )
        except Exception as exc:
            messagebox.showerror(t("替换失败"), str(exc))
            return
        self.refresh()

    def extract_chart(self):
        if self.song is None:
            messagebox.showerror(t("还没有打开"), t("先打开 pak。"))
            return
        row = self.selected_row()
        if row is None:
            messagebox.showerror(t("没有选中"), t("先在列表里选中一个难度。"))
            return
        if not row["path_id"]:
            messagebox.showerror(t("没有铺面"), t("这个难度是空的，没有可以提取的铺面。"))
            return
        script = text_of(object_map(self.song.main.doc)[row["path_id"]])
        name = row["name"] or f"{row['index'] + 1}"
        safe = "".join(ch for ch in name if ch not in '\\/:*?"<>|') or f"{row['index'] + 1}"
        path = filedialog.asksaveasfilename(
            title=t("提取铺面"),
            defaultextension=".xml",
            initialfile=f"{self.song.song_file_stem()}_{safe}.xml",
            filetypes=[(t("铺面"), "*.xml"), (t("全部"), "*.*")],
        )
        if not path:
            return
        try:
            Path(path).write_bytes(script)
        except Exception as exc:
            messagebox.showerror(t("提取失败"), str(exc))
            return
        messagebox.showinfo(t("已提取"), path)

    def extract_main_audio(self):
        self._extract_audio("main")

    def extract_preview_audio(self):
        self._extract_audio("preview")

    def _extract_audio(self, which):
        if self.song is None:
            messagebox.showerror(t("还没有打开"), t("先打开 pak。"))
            return
        audio = self.song.audio_bytes(which)
        if not audio:
            messagebox.showerror(t("没有音频"), t("这个包里没有这段音频。"))
            return
        suffix = _audio_suffix(audio)
        if suffix is None:
            messagebox.showerror(t("不能提取"), t("这段音频不是 Ogg 或 Wav。"))
            return
        stem = self.song.song_file_stem()
        default = stem + suffix if which == "main" else stem + t("_预览") + suffix
        title = t("提取正式音频") if which == "main" else t("提取预览音频")
        path = filedialog.asksaveasfilename(
            title=title,
            defaultextension=suffix,
            initialfile=default,
            filetypes=[(t("音频"), "*.ogg *.wav"), (t("全部"), "*.*")],
        )
        if not path:
            return
        try:
            Path(path).write_bytes(audio)
        except Exception as exc:
            messagebox.showerror(t("提取失败"), str(exc))
            return
        messagebox.showinfo(t("已提取"), path)

    def show_cover(self):
        self.cover_photo = None
        self.cover_view.configure(image="")
        if self.song is None or not self.song.cover_label():
            return
        try:
            png = self.song.export_cover_png()
        except Exception:
            return
        self.cover_photo = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
        self.cover_view.configure(image=self.cover_photo)

    def delete_selected(self):
        row = self.selected_row()
        if row is None:
            return
        if not row["path_id"]:
            messagebox.showerror(t("没有谱面"), t("这个难度是空的，没有可以删的谱面。"))
            return
        label = row["name"] or t("这首谱面")
        if not messagebox.askyesno(
            t("删除谱面"),
            t("删除 {name}？这个难度的选歌列表里不会再出现这首歌。", name=label),
        ):
            return
        try:
            self.song.delete_chart(row["index"])
        except Exception as exc:
            messagebox.showerror(t("删除失败"), str(exc))
            return
        self.refresh()

    def play_main(self):
        self._play_audio("main")

    def play_preview(self):
        self._play_audio("preview")

    def _play_audio(self, which):
        if self.song is None:
            return
        exe = find_ffplay()
        if not exe:
            messagebox.showerror(t("不能播放"), t("程序目录里没有 ffplay，没法预览音频。"))
            return
        audio = self.song.audio_bytes(which)
        if not audio:
            messagebox.showerror(t("没有音频"), t("这个包里没有这段音频。"))
            return
        suffix = _audio_suffix(audio)
        if suffix is None:
            messagebox.showerror(t("不能播放"), t("这段音频不是 Ogg 或 Wav。"))
            return
        self.stop_audio()
        folder = Path(tempfile.gettempdir()) / "topstar_preview"
        folder.mkdir(exist_ok=True)
        path = folder / f"{which}{suffix}"
        path.write_bytes(audio)
        self._player = subprocess.Popen(
            [exe, "-nodisp", "-autoexit", "-loglevel", "quiet", str(path)],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    def stop_audio(self):
        player = self._player
        self._player = None
        if player is not None and player.poll() is None:
            player.terminate()

    def on_close(self):
        self.stop_audio()
        self.destroy()

    def _bytes_from_field(self, current, text):
        if text == self.song._show(current):
            return current if isinstance(current, (bytes, bytearray)) else text.encode("utf-8")
        return text.encode("utf-8")

    def apply_info(self):
        if self.song is None:
            return
        try:
            names, stars, bpms = self._edited_levels()
            meta = (
                self.song_id.get() != self.song._show(self.song.song_id)
                or self.song_name.get() != self.song._show(self.song.song_name)
                or self.singer.get() != self.song._show(self.song.singer)
            )
            for row, star, bpm in zip(self.song.rows(), stars, bpms):
                if not row["path_id"]:
                    continue
                shown = -1 if row["star"] in (None, -1) else int(row["star"])
                bpm_changed = bpm is not None and str(bpm) != str(row["bpm"])
                if star != shown or bpm_changed:
                    meta = True
            listed = max((index + 1 for index, star in enumerate(stars) if star >= 0), default=0)
            if self.song.preview is not None and listed > len(self.song.preview_bpms):
                meta = True
            if meta and self.song.preview is None:
                raise ValueError(t("旁边没有预览包，歌曲信息写在 preview 里"))
            self.song.rename_charts({
                row["path_id"]: name
                for row, name in zip(self.song.rows(), names)
                if row["path_id"] and name
            })
            if not meta:
                self.refresh()
                return True
            self.song.apply_info(
                self._bytes_from_field(self.song.song_id, self.song_id.get()),
                self._bytes_from_field(self.song.song_name, self.song_name.get()),
                self._bytes_from_field(self.song.singer, self.singer.get()),
                stars,
                bpms,
            )
        except Exception as exc:
            messagebox.showerror(t("没有写上"), str(exc))
            return False
        self.refresh()
        return True

    def _edited_levels(self):
        names = []
        stars = []
        bpms = []
        for row, name_var, star_var, bpm_var in zip(self.rows, self.name_vars, self.star_vars, self.bpm_vars):
            names.append(name_var.get().strip())
            star_text = star_var.get().strip()
            bpm_text = bpm_var.get().strip()
            try:
                if star_text:
                    stars.append(star_from_level(star_text))
                elif row["path_id"]:
                    stars.append(-1 if row["star"] in (None, -1) else int(row["star"]))
                else:
                    # No chart: keep the song out of this difficulty's list.
                    stars.append(-1)
                bpms.append(int(bpm_text) if bpm_text else None)
            except ValueError as exc:
                if str(exc) == t("星级从 1 开始"):
                    raise
                raise ValueError(t("星级和 BPM 要填整数")) from exc
        return names, stars, bpms

    def _pending_info(self):
        song = self.song
        if self.song_id.get() != song._show(song.song_id):
            return True
        if self.song_name.get() != song._show(song.song_name):
            return True
        if self.singer.get() != song._show(song.singer):
            return True
        names, stars, bpms = self._edited_levels()
        for row, name, star, bpm in zip(song.rows(), names, stars, bpms):
            shown = -1 if row["star"] in (None, -1) else int(row["star"])
            bpm_changed = bpm is not None and str(bpm) != str(row["bpm"])
            if row["path_id"] and name != row["name"]:
                return True
            if star != shown or bpm_changed:
                return True
        return False

    def export_cover(self):
        if self.song is None:
            return
        path = filedialog.asksaveasfilename(
            title=t("提取封面"),
            defaultextension=".png",
            initialfile=self.song.song_file_stem() + t("_封面.png"),
            filetypes=[("PNG", "*.png")],
        )
        if not path:
            return
        try:
            Path(path).write_bytes(self.song.export_cover_png())
        except Exception as exc:
            messagebox.showerror(t("提取失败"), str(exc))
            return
        messagebox.showinfo(t("已提取"), path)

    def replace_cover(self):
        if self.song is None:
            return
        path = filedialog.askopenfilename(
            title=t("选择封面 PNG"),
            filetypes=[("PNG", "*.png"), (t("全部"), "*.*")],
        )
        if not path:
            return
        try:
            self.song.replace_cover(Path(path).read_bytes())
        except Exception as exc:
            messagebox.showerror(t("替换失败"), str(exc))
            return
        self.refresh()

    def replace_main_audio(self):
        self._replace_audio("main")

    def replace_preview_audio(self):
        self._replace_audio("preview")

    def _replace_audio(self, which):
        if self.song is None:
            return
        path = filedialog.askopenfilename(
            title=t("选择音频"),
            filetypes=[(t("音频"), "*.ogg *.wav"), (t("全部"), "*.*")],
        )
        if not path:
            return
        audio = Path(path).read_bytes()
        if not audio.startswith(b"OggS") and not audio.startswith(b"RIFF"):
            messagebox.showerror(t("不是音频"), t("请选择 Ogg 或 Wav 文件。"))
            return
        try:
            if which == "main":
                self.song.replace_main_audio(audio)
            else:
                self.song.replace_preview_audio(audio)
        except Exception as exc:
            messagebox.showerror(t("替换失败"), str(exc))
            return
        self.refresh()

    def _save(self, as_pak):
        if self.song is None:
            return
        try:
            pending = self._pending_info()
        except Exception as exc:
            messagebox.showerror(t("没有写上"), str(exc))
            return
        if pending and not self.apply_info():
            return
        if as_pak:
            suggested = self.song.path.name if self.song.path.suffix.lower() == ".pak" else self.song.path.stem + ".pak"
            path = filedialog.asksaveasfilename(
                title=t("保存 pak"),
                defaultextension=".pak",
                initialfile=suggested,
                filetypes=[("pak", "*.pak")],
            )
        else:
            path = filedialog.asksaveasfilename(
                title=t("保存 assetbundle"),
                defaultextension=".assetbundle",
                initialfile=self.song.main.entry_name,
                filetypes=[("assetbundle", "*.assetbundle")],
            )
        if not path:
            return
        written = self.song.save_pair(path, as_pak)
        messagebox.showinfo(t("已保存"), "\n".join(str(item) for item in written))

    def save(self):
        if self.song is None:
            return
        self._save(bool(self.song.main.from_pak))


def selftest():
    bundle_path = ROOT / "Heart_Attack" / "upack" / "Heart_Attack.assetbundle"
    song = Song(bundle_path)
    original = {
        row["name"]: text_of(object_map(song.main.doc)[row["path_id"]])
        for row in song.rows() if row["path_id"]
    }
    rebuilt = load_unityweb(song.main.bundle_bytes())
    again = {
        row["name"]: text_of(object_map(rebuilt["doc"])[row["path_id"]])
        for row in song.rows() if row["path_id"]
    }
    if again != original:
        raise SystemExit("noop rebuild changed a chart")
    song.main.dirty = False
    name = song.rows()[0]["name"]
    path_id = song.rows()[0]["path_id"]
    changed = original[name] + b"\n<!-- edited -->\n"
    song.replace(path_id, changed)
    if song.preview.dirty:
        raise SystemExit("replacing a chart marked the preview pak dirty")
    packed = load_unityweb(song.main.bundle_bytes())
    got = text_of(object_map(packed["doc"])[path_id])
    if got != changed:
        raise SystemExit("replaced chart did not round-trip")
    song.apply_info(b"NEWID", "新歌名".encode("utf-8"), b"Tester", [3, 8, -1], [140, 150, None])
    info = parse_preview(song.preview.mono()["data"], song.preview.doc["big_id"])
    if info["song_id"] != b"NEWID" or info["song_name"] != "新歌名".encode("utf-8") or info["singer"] != b"Tester":
        raise SystemExit(f"song info mismatch {info['song_id']!r} {info['song_name']!r} {info['singer']!r}")
    if info["stars"][:2] != [3, 8]:
        raise SystemExit(f"stars mismatch {info['stars']}")
    go = next(obj for obj in song.main.doc["objects"] if obj["class_id"] == 1)
    if gameobject_name_span(go["data"])[0] != b"NEWID" or "newid" not in song.main.names.values():
        raise SystemExit(f"main song asset was not renamed {song.main.names}")
    preview_go = next(obj for obj in song.preview.doc["objects"] if obj["class_id"] == 1)
    if gameobject_name_span(preview_go["data"])[0] != b"preview_NEWID":
        raise SystemExit("preview object was not renamed")
    if "preview_newid" not in song.preview.names.values():
        raise SystemExit(f"preview key was not renamed {song.preview.names}")
    donor_cab = song.main.bundle["cab_name"]
    saved = load_unityweb(song.main.bundle_bytes())
    if saved["cab_name"] == donor_cab or not saved["cab_name"].startswith("CAB-"):
        raise SystemExit(f"bundle id was not regenerated {saved['cab_name']}")
    chart = text_of(object_map(song.main.doc)[path_id])
    if b'bpm="140"' not in chart or b"<!-- edited -->" not in chart:
        raise SystemExit("bpm edit lost the chart or the bpm")
    if song.can_replace_preview:
        raise SystemExit("assetbundle should not allow preview audio")
    try:
        song.replace_preview_audio(b"OggS")
    except ValueError:
        pass
    else:
        raise SystemExit("preview audio was replaced without a preview pak")
    main_audio = eb.source_bytes(object_map(song.main.doc)[song.music_id]["data"], 83)
    song.replace_main_audio(main_audio[:-8] + b"EDITTEST")
    if eb.source_bytes(object_map(song.main.doc)[song.music_id]["data"], 83)[-8:] != b"EDITTEST":
        raise SystemExit("main audio did not round-trip")
    first_id, second_id = song.chart_ids[0], song.chart_ids[1]
    script_before = text_of(object_map(song.main.doc)[first_id])
    song.rename_charts({first_id: "9_99", second_id: song.main.names[first_id]})
    if song.main.names[first_id] != "9_99" or song.main.names[second_id] != "0_10":
        raise SystemExit(f"chart rename failed {song.main.names}")
    renamed = object_map(song.main.doc)[first_id]
    asset_name, _pos = eb.read_string(renamed["data"], 0)
    if asset_name != b"9_99" or text_of(renamed) != script_before:
        raise SystemExit("renamed chart lost its name or its notes")
    song.rename_charts({first_id: "0_10", second_id: "9_99"})
    if song.main.names[first_id] != "0_10" or song.main.names[second_id] != "9_99":
        raise SystemExit(f"chart swap failed {song.main.names}")
    pak = song.main.pak_bytes("NEWID.assetbundle")
    unity = up.extract_entries(up.decrypt_pak(pak), up.ZIP_PW)[0][1]
    props_at = next(
        pos for pos in range(len(unity) - 13)
        if unity[pos] == 0x5D and int.from_bytes(unity[pos + 1:pos + 5], "little") == 0x80000
    )
    if int.from_bytes(unity[props_at + 5:props_at + 13], "little") in (0, (1 << 64) - 1):
        raise SystemExit("lzma uncompressed size is missing")
    zip_bytes = up.decrypt_pak(pak)
    entries = up.extract_entries(zip_bytes, up.ZIP_PW)
    back = load_unityweb(entries[0][1])
    if text_of(object_map(back["doc"])[path_id]) != chart:
        raise SystemExit("pak round-trip mismatch")
    preview_pak = song.preview.pak_bytes()
    preview_zip = up.decrypt_pak(preview_pak)
    preview_entries = up.extract_entries(preview_zip, up.ZIP_PW)
    preview_back = load_unityweb(preview_entries[0][1])
    back_info = parse_preview(
        next(obj["data"] for obj in preview_back["doc"]["objects"] if obj["class_id"] == 114),
        preview_back["doc"]["big_id"],
    )
    if back_info["singer"] != b"Tester":
        raise SystemExit("preview pak lost the singer")
    normal_pak = Song(ROOT / "Heart_Attack" / "Heart_Attack.pak")
    if not normal_pak.can_replace_preview:
        raise SystemExit("opening the song pak should allow preview audio")
    if normal_pak.song_file_stem() != "Heart_Attack":
        raise SystemExit(f"song stem {normal_pak.song_file_stem()}")
    preview_audio = eb.source_bytes(object_map(normal_pak.preview.doc)[normal_pak.preview_music_id]["data"], 83)
    normal_pak.replace_preview_audio(preview_audio[:-8] + b"PREVIEW!")
    if not normal_pak.preview.dirty:
        raise SystemExit("preview audio did not mark the preview pak")
    if eb.source_bytes(object_map(normal_pak.preview.doc)[normal_pak.preview_music_id]["data"], 83)[-8:] != b"PREVIEW!":
        raise SystemExit("preview audio did not round-trip")
    if song.chart_ids[2] != 0:
        raise SystemExit("expected an empty third chart")
    added = b'<?xml version="1.0" encoding="UTF-8" standalone="no" ?><root><songinfo bpm="180" /></root>'
    song.add_chart(2, "2_20", added)
    if song.main.names.get(song.chart_ids[2]) != "2_20":
        raise SystemExit(f"added chart missing {song.main.names}")
    if text_of(object_map(song.main.doc)[song.chart_ids[2]]) != added:
        raise SystemExit("added chart bytes mismatch")
    again = load_unityweb(song.main.bundle_bytes())
    charts, _music = read_playing(
        next(obj for obj in again["doc"]["objects"] if obj["class_id"] == 114),
        again["doc"]["big_id"],
    )
    names = dict(container_map(again["doc"]))
    if charts[2] == 0 or names.get("2_20") != charts[2]:
        raise SystemExit(f"added chart did not reload {charts} {names}")
    original_cover_len = len(normal_pak.cover_object()["data"])
    cover_w, _pixels = texture_rgba(normal_pak.cover_object()["data"])
    if (cover_w["width"], cover_w["height"], cover_w["format"]) != (540, 116, 5):
        raise SystemExit(f"unexpected cover {cover_w}")
    _info, pixels = texture_rgba(normal_pak.cover_object()["data"])
    edited = bytearray(pixels)
    edited[0:4] = bytes((0x10, 0x20, 0x30, 0xFF))
    normal_pak.replace_cover(encode_png(cover_w["width"], cover_w["height"], bytes(edited)))
    if not normal_pak.preview.dirty:
        raise SystemExit("cover replace did not mark the preview pak")
    try:
        normal_pak.replace_cover(encode_png(2, 2, b"\x00" * 16))
    except ValueError:
        pass
    else:
        raise SystemExit("wrong size cover was accepted")
    cover_back = load_unityweb(normal_pak.preview.bundle_bytes())
    cover_obj = next(obj["data"] for obj in cover_back["doc"]["objects"] if obj["class_id"] == 28)
    _info, round_pixels = texture_rgba(cover_obj)
    if round_pixels[:4] != bytes((0x10, 0x20, 0x30, 0xFF)):
        raise SystemExit("cover pixel did not round-trip")
    if len(cover_obj) != original_cover_len:
        raise SystemExit("cover replace changed the texture size")
    deleter = Song(ROOT / "Heart_Attack" / "Heart_Attack.pak")
    gone_id = deleter.chart_ids[0]
    kept_id = deleter.chart_ids[1]
    gone_name = deleter.main.names[gone_id]
    kept_script = text_of(object_map(deleter.main.doc)[kept_id])
    kept_audio = deleter.audio_bytes("main")
    deleter.delete_chart(0)
    if deleter.chart_ids[0] != 0 or deleter.chart_ids[1] != kept_id:
        raise SystemExit(f"delete did not clear only the first chart {deleter.chart_ids}")
    if gone_name in deleter.main.names.values():
        raise SystemExit("deleted chart is still in the bundle")
    if text_of(object_map(deleter.main.doc)[kept_id]) != kept_script:
        raise SystemExit("deleting one chart changed another")
    if deleter.audio_bytes("main") != kept_audio:
        raise SystemExit("deleting a chart changed the audio")
    if not deleter.stars or int(deleter.stars[0]) != -1:
        raise SystemExit(f"deleted difficulty was not hidden {deleter.stars}")
    try:
        deleter.delete_chart(0)
    except ValueError:
        pass
    else:
        raise SystemExit("empty difficulty was deleted again")
    deleted_pak = deleter.main.pak_bytes("Heart_Attack.assetbundle")
    deleted_unity = up.extract_entries(up.decrypt_pak(deleted_pak), up.ZIP_PW)[0][1]
    deleted_back = load_unityweb(deleted_unity)
    deleted_charts, deleted_music = read_playing(
        next(obj for obj in deleted_back["doc"]["objects"] if obj["class_id"] == 114),
        deleted_back["doc"]["big_id"],
    )
    deleted_names = dict(container_map(deleted_back["doc"]))
    if deleted_charts[0] != 0 or deleted_charts[1] != kept_id or deleted_music == 0:
        raise SystemExit(f"deleted pak did not reload {deleted_charts} {deleted_music}")
    if gone_name in deleted_names or deleted_names.get(deleter.main.names[kept_id]) != kept_id:
        raise SystemExit(f"deleted pak container is wrong {deleted_names}")
    if text_of(object_map(deleted_back["doc"])[kept_id]) != kept_script:
        raise SystemExit("deleted pak lost the remaining chart")
    print(f"ok charts={list(original)} pak={len(pak)} preview_pak={len(preview_pak)}")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        selftest()
        return
    app = App()
    if len(sys.argv) > 1:
        dropped = sys.argv[1:]
        app.after(0, lambda paths=dropped: app.open_dropped(paths))
    app.mainloop()


if __name__ == "__main__":
    main()
