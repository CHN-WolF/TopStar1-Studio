#!/usr/bin/env python3
"""Extract TopStar1 Pack/*.pak and Addsong/*.pak archives (format version 2).

Usage:
  python extract_topstar1_pak.py song.pak
  python extract_topstar1_pak.py Pack --out extracted
  python extract_topstar1_pak.py song.pak --list

Optional: pip install numpy  (faster keystream)
"""
from __future__ import annotations

import argparse
import math
import mmap
import struct
import sys
import time
from pathlib import Path, PureWindowsPath

KEY = bytes.fromhex(
    "341201001e412b2aa16299418e7436881f5bcafa0d2fd582040c000e0e45700f051230f0"
    "6dbe6463a94d8dfdf1000445760ffadf3e1cb3550fa8803901463040070cfe00758c8850"
    "15decb39e10445a008ad9f7264ff304d4b3cd53901e464f0090af0907f14ef1ea19ad639"
    "01a005500a0fdf09e191f4436f8eda394556a6e0")
XOR_TABLE = bytes.fromhex(
    "6381638d6b88ea82b382f18163816382a082c882bd82f08e4582b582dc82b70d0a8e8482"
    "cd82a082c882bd82f0814188a482b582c482cd82a282dc82b982f182a982e781630d0a90"
    "b682ab82c481638389834a839381630d0a9553944e81638b4d95fb82f091d282c182c482"
    "a282bd82cc816390e7944e81638b4d95fb82c997f682b582c482a282bd82ed0d0a8e8481"
    "6390a28a4582e682e88b4d95fb82aa82d982b582a2816381630d0a96e98bf382c990af82"
    "aa8b5082ad82e682a482c9976e82af82bd905382cd97a382ea82c882a20d0a82bd82c682"
    "a682b182cc8ee882aa97a382ea82c482e082d382bd82e882aa82bb82ea82f0965982ea82"
    "ca8cc082")

_TEXT_EXTS = ("txt", "ini", "crc", "csv", "xml")


def _float_bits(seed: int, index: int) -> int:
    fn = math.cos if seed & 1 else math.sin
    value = fn(float((seed + index) & 0xFFFFFFFF))
    return struct.unpack("<I", struct.pack("<f", value))[0]


def _transform(data: bytes | bytearray, seed: int, words: int) -> bytearray:
    out = bytearray(data)
    if words <= 0:
        return out
    try:
        import numpy as np
    except ImportError:
        np = None
    if np is not None:
        index = (np.arange(words, dtype=np.uint64) + seed) & 0xFFFFFFFF
        trig = np.cos if seed & 1 else np.sin
        key = trig(index.astype(np.float64)).astype("<f4").view("<u4")
        view = np.frombuffer(out, dtype="<u4", count=words)
        view -= key
        return out
    for i in range(words):
        value = struct.unpack_from("<I", out, i * 4)[0]
        struct.pack_into("<I", out, i * 4,
                         (value - _float_bits(seed, i)) & 0xFFFFFFFF)
    return out


def _decode_header(data: memoryview | bytes) -> dict:
    if len(data) < 49:
        raise ValueError("file is too small")
    seed = struct.unpack_from("<I", data, 0x20)[0]
    header = _transform(bytes(data[0x24:0x24 + 52]), seed, 13)
    data_offset = struct.unpack_from("<I", header, 0)[0] ^ 0x18385865
    struct.pack_into("<I", header, 0, data_offset)
    struct.pack_into("<I", header, 4,
                     struct.unpack_from("<I", header, 4)[0] ^ data_offset)
    if header[4] != 2:
        raise ValueError(f"unsupported pack version: {header[4]}")
    return {
        "data_offset": data_offset,
        "count": struct.unpack_from("<I", header, 6)[0],
        "flag": header[10],
    }


def _decode_entry(raw: bytes, flag: int, key_byte: int):
    if len(raw) != 0x98:
        raise ValueError("truncated directory entry")
    entry = bytearray(raw)
    keep4, keep8 = entry[4:8], entry[8:12]
    for offset in range(0, 0x98, 4):
        entry[offset] ^= key_byte
    entry[4:8], entry[8:12] = keep4, keep8
    code = flag
    for offset in range(0, 0x98, 4):
        entry[offset] ^= XOR_TABLE[code]
        code = (code + 4) & 0xFF
    seed = struct.unpack_from("<I", entry, 0)[0]
    entry[12:140] = _transform(entry[12:140], seed, 32)
    name_bytes = entry[12:140].split(b"\0", 1)[0]
    enc = "mbcs" if sys.platform == "win32" else "gb18030"
    name = name_bytes.decode(enc, errors="strict")
    packed_size = ((entry[147] << 24) | (entry[141] << 16) |
                   (entry[145] << 8) | entry[143])
    original_size = ((entry[142] << 24) | (entry[144] << 16) |
                     (entry[140] << 8) | entry[146])
    return name, packed_size, original_size, name_bytes


def _recover_key_byte(raw: bytes, flag: int) -> int:
    fallback = None
    for candidate in range(256):
        try:
            name, packed, original, raw_name = _decode_entry(raw, flag, candidate)
        except (UnicodeDecodeError, ValueError):
            continue
        path = PureWindowsPath(name)
        valid_name = (len(raw_name) >= 5 and b"\\" in raw_name and
                      all(byte >= 0x20 and byte != 0x7F for byte in raw_name) and
                      path.suffix != "" and not path.is_absolute() and
                      not path.drive and ".." not in path.parts)
        if not (valid_name and packed < 0x10000000 and original < 0x10000000):
            continue
        if all(byte < 0x80 for byte in raw_name):
            return candidate
        if fallback is None:
            fallback = candidate
    if fallback is not None:
        return fallback
    raise ValueError("unable to recover directory key byte")


def _safe_path(root: Path, name: str) -> Path:
    win = PureWindowsPath(name)
    if win.is_absolute() or win.drive or ".." in win.parts:
        raise ValueError(f"unsafe archived path: {name!r}")
    target = root.joinpath(*win.parts)
    resolved_root = root.resolve()
    resolved_target = target.resolve()
    if resolved_root != resolved_target and resolved_root not in resolved_target.parents:
        raise ValueError(f"unsafe output path: {name!r}")
    return target


def _open_pak(path: Path):
    """Return (fh, mm, data). data is mmap or bytes; close mm/fh when done."""
    fh = path.open("rb")
    try:
        mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    except ValueError:
        fh.close()
        return None, None, path.read_bytes()
    return fh, mm, mm


def list_archive(path: Path):
    fh, mm, data = _open_pak(path)
    try:
        header = _decode_header(data)
        cursor = header["data_offset"]
        entries = []
        for index in range(header["count"]):
            if cursor + 0x98 > len(data):
                raise ValueError("directory extends beyond end of file")
            raw = bytes(data[cursor:cursor + 0x98])
            flag = (header["flag"] - index) & 0xFF
            key_byte = _recover_key_byte(raw, flag)
            name, packed, original, _ = _decode_entry(raw, flag, key_byte)
            cursor += 0x98
            if cursor + packed > len(data):
                raise ValueError(f"data for {name!r} extends beyond end of file")
            seed = ((struct.unpack_from("<I", raw, 0)[0] & 0xFFFFFF00) |
                    (raw[0] ^ key_byte ^ XOR_TABLE[flag]))
            entries.append((name, cursor, packed, original, seed))
            cursor += packed
        return fh, mm, data, entries
    except Exception:
        if mm is not None:
            mm.close()
        if fh is not None:
            fh.close()
        raise


def _decompress_chunk(src: bytes) -> bytes:
    from _reverse.lzo import decompress
    return decompress(src)


# The game decompresses each chunk into a 320KB window and keeps only that.
_CHUNK_OUT = 327680


def _extract_payload(data, offset: int, packed: int, original: int,
                     name: str) -> bytearray:
    payload = bytearray()
    cursor = offset
    remaining = packed
    while remaining:
        if remaining < 4:
            raise ValueError(f"truncated chunk header in {name!r}")
        chunk_size = struct.unpack_from("<I", data, cursor)[0]
        cursor += 4
        remaining -= 4
        if chunk_size > remaining:
            raise ValueError(f"invalid chunk size in {name!r}")
        decoded = _decompress_chunk(bytes(data[cursor:cursor + chunk_size]))
        if len(decoded) > _CHUNK_OUT:
            print(
                f"[warn] {name}: chunk ran {len(decoded) - _CHUNK_OUT} bytes "
                "past the 320KB window; trimmed"
            )
            decoded = decoded[:_CHUNK_OUT]
        payload += decoded
        cursor += chunk_size
        remaining -= chunk_size
    if len(payload) > original:
        raise ValueError(f"size mismatch in {name!r}: {len(payload)} != {original}")
    if len(payload) < original:
        # The game allocates the output zero-filled and keeps a short tail.
        missing = original - len(payload)
        print(f"[warn] {name}: decompressed {missing} bytes short; padded with zeros")
        payload.extend(b"\0" * missing)
    return payload


def _detransform_payload(payload: bytearray, name: str, seed: int) -> bytearray:
    # Whole-file for text types; first 1,000,000 bytes for everything else.
    ext = name[-3:].lower() if len(name) >= 3 else ""
    if ext in _TEXT_EXTS:
        cap = len(payload)
    else:
        cap = min(len(payload), 1_000_000)
    payload[:cap] = _transform(payload[:cap], seed, cap // 4)
    return payload


def _norm_arch_name(name: str) -> str:
    return name.replace("/", "\\").lower()


def extract_files(
    path: Path,
    wanted: list[str] | set[str],
    output_root: Path,
    *,
    skip_existing: bool = True,
    quiet: bool = False,
) -> dict[str, Path]:
    """Extract specific archived paths from a .pak into output_root.

    Matching is case-insensitive and treats / and \\ as equal.
    Returns {archived_name: written_path} for files that were found.
    """
    want = {_norm_arch_name(n) for n in wanted}
    if not want:
        return {}

    fh, mm, data, entries = list_archive(path)
    written: dict[str, Path] = {}
    try:
        for name, offset, packed, original, seed in entries:
            key = _norm_arch_name(name)
            if key not in want:
                continue
            target = _safe_path(output_root, name)
            if skip_existing and target.is_file() and target.stat().st_size == original:
                written[name] = target
                if not quiet:
                    print(f"[skip] {name}")
                continue
            if not quiet:
                print(f"[get] {name}  ({original:,} bytes)")
            payload = _extract_payload(data, offset, packed, original, name)
            payload = _detransform_payload(payload, name, seed)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(payload)
            written[name] = target
        return written
    finally:
        data = None
        if mm is not None:
            mm.close()
        if fh is not None:
            fh.close()


def find_entry_names(path: Path, predicate) -> list[str]:
    """Return archived names for which predicate(name) is true."""
    fh, mm, data, entries = list_archive(path)
    try:
        return [name for name, *_ in entries if predicate(name)]
    finally:
        data = None
        if mm is not None:
            mm.close()
        if fh is not None:
            fh.close()


def read_matching_entry_bytes(
    path: Path,
    predicate,
    *,
    max_matches: int = 0,
) -> list[tuple[str, bytes]]:
    """Decompress and detransform matching entries directly in memory without writing to disk."""
    fh, mm, data, entries = list_archive(path)
    results: list[tuple[str, bytes]] = []
    try:
        for name, offset, packed, original, seed in entries:
            if not predicate(name):
                continue
            payload = _extract_payload(data, offset, packed, original, name)
            payload = _detransform_payload(payload, name, seed)
            results.append((name, bytes(payload)))
            if max_matches > 0 and len(results) >= max_matches:
                break
        return results
    finally:
        data = None
        if mm is not None:
            mm.close()
        if fh is not None:
            fh.close()


def extract_archive(path: Path, output_root: Path, list_only: bool = False) -> int:
    fh, mm, data, entries = list_archive(path)
    # Write archived paths as-is under output_root (no extra pak-stem folder).
    root = output_root
    try:
        total = len(entries)
        for i, (name, offset, packed, original, seed) in enumerate(entries, 1):
            size_note = f"{original:,} bytes, packed {packed:,}"
            print(f"[{i}/{total}] {name}  ({size_note})")
            if list_only:
                continue
            payload = _extract_payload(data, offset, packed, original, name)
            payload = _detransform_payload(payload, name, seed)
            target = _safe_path(root, name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(payload)
        return total
    finally:
        data = None
        if mm is not None:
            mm.close()
        if fh is not None:
            fh.close()


def _collect_paks(input_path: Path) -> list[Path]:
    if input_path.is_dir():
        return sorted(input_path.glob("*.pak"))
    if input_path.suffix.lower() != ".pak":
        raise SystemExit(f"not a .pak file: {input_path}")
    return [input_path]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract TopStar1 .pak archives (Pack / Addsong).")
    parser.add_argument("input", type=Path, nargs="+",
                        help=".pak file(s) or directories containing .pak files")
    parser.add_argument("--out", type=Path, default=None,
                        help="output root (default: <pak_dir>/topstar1_extracted)")
    parser.add_argument("--list", action="store_true",
                        help="list files without extracting")
    args = parser.parse_args(argv)

    files: list[Path] = []
    for item in args.input:
        files.extend(_collect_paks(item))
    # de-dupe while preserving order
    seen = set()
    unique = []
    for path in files:
        key = str(path.resolve())
        if key not in seen:
            seen.add(key)
            unique.append(path)
    files = unique
    if not files:
        print("no .pak files found", file=sys.stderr)
        return 1

    failed: list[str] = []
    for path in files:
        out_root = args.out if args.out is not None else path.parent / "topstar1_extracted"
        print(f"\n== {path.name} ==")
        started = time.perf_counter()
        try:
            count = extract_archive(path, out_root, args.list)
            elapsed = time.perf_counter() - started
            if args.list:
                print(f"[ok] {count} file(s) listed ({elapsed:.1f}s)")
            else:
                print(f"[ok] {count} file(s) -> {out_root} ({elapsed:.1f}s)")
        except Exception as exc:
            failed.append(path.name)
            print(f"[fail] {path.name}: {exc}")

    if failed:
        print("\nFailed: " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    # Allow running from any cwd: keep this script's folder on sys.path.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raise SystemExit(main())
