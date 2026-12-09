#!/usr/bin/env python3
"""Isolated pure Win32 COM IFileOpenDialog helper process.

Runs completely outside the PyWebView / WinForms / WebView2 / pythonnet process
so native folder & file pickers use a clean STA message pump with Per-Monitor
DPI v2 and zero WebView2/WinForms owner-window or timer interference while
dragging.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import os
import sys


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @classmethod
    def from_str(cls, text: str) -> "GUID":
        s = text.strip().strip("{}")
        parts = s.split("-")
        d1 = int(parts[0], 16)
        d2 = int(parts[1], 16)
        d3 = int(parts[2], 16)
        tail = bytes.fromhex(parts[3] + parts[4])
        return cls(d1, d2, d3, (ctypes.c_ubyte * 8)(*tail))


class COMDLG_FILTERSPEC(ctypes.Structure):
    _fields_ = [
        ("pszName", wintypes.LPCWSTR),
        ("pszSpec", wintypes.LPCWSTR),
    ]


CLSID_FileOpenDialog = GUID.from_str("{DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7}")
IID_IFileOpenDialog = GUID.from_str("{D57C7288-D4AD-4768-BE02-9D969532D960}")
IID_IShellItem = GUID.from_str("{43826D1E-E718-42EE-BC55-A1E261C37BFE}")

CLSCTX_INPROC_SERVER = 0x1
FOS_PICKFOLDERS = 0x00000020
FOS_FORCEFILESYSTEM = 0x00000040
FOS_NOCHANGEDIR = 0x00000008
FOS_PATHMUSTEXIST = 0x00000800
FOS_FILEMUSTEXIST = 0x00001000
FOS_DONTADDTORECENT = 0x02000000

SIGDN_FILESYSPATH = 0x80058000
HRESULT_CANCELLED = 0x800704C7


def _enable_dpi_v2() -> None:
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = (DPI_AWARENESS_CONTEXT)-4
        u32 = ctypes.windll.user32
        u32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        u32.SetProcessDpiAwarenessContext.restype = wintypes.BOOL
        if u32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _vtable_fn(com_ptr: ctypes.c_void_p, index: int, restype, *argtypes):
    vtbl_ptr = ctypes.cast(com_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    fn_addr = vtbl_ptr[index]
    proto = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)
    return proto(fn_addr)


def _com_release(com_ptr: ctypes.c_void_p | None) -> None:
    if com_ptr and com_ptr.value:
        release = _vtable_fn(com_ptr, 2, wintypes.ULONG)
        release(com_ptr)


def _create_shell_item(path: str) -> ctypes.c_void_p | None:
    if not path or not os.path.isdir(path):
        return None
    shell32 = ctypes.windll.shell32
    shell32.SHCreateItemFromParsingName.argtypes = [
        wintypes.LPCWSTR,
        ctypes.c_void_p,
        ctypes.POINTER(GUID),
        ctypes.POINTER(ctypes.c_void_p),
    ]
    shell32.SHCreateItemFromParsingName.restype = ctypes.c_long
    item = ctypes.c_void_p(0)
    hr = shell32.SHCreateItemFromParsingName(
        os.path.abspath(path),
        None,
        ctypes.byref(IID_IShellItem),
        ctypes.byref(item),
    )
    if hr >= 0 and item.value:
        return item
    return None


def _run_dialog(req: dict, dry_run: bool = False) -> dict:
    _enable_dpi_v2()

    ole32 = ctypes.windll.ole32
    ole32.OleInitialize.argtypes = [ctypes.c_void_p]
    ole32.OleInitialize.restype = ctypes.c_long
    ole32.OleUninitialize.argtypes = []
    ole32.OleUninitialize.restype = None
    ole32.CoCreateInstance.argtypes = [
        ctypes.POINTER(GUID),
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(GUID),
        ctypes.POINTER(ctypes.c_void_p),
    ]
    ole32.CoCreateInstance.restype = ctypes.c_long
    ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    ole32.CoTaskMemFree.restype = None

    hr_init = ole32.OleInitialize(None)
    need_uninit = hr_init in (0, 1)  # S_OK or S_FALSE

    dlg = ctypes.c_void_p(0)
    init_item = None
    res_item = None
    try:
        hr = ole32.CoCreateInstance(
            ctypes.byref(CLSID_FileOpenDialog),
            None,
            CLSCTX_INPROC_SERVER,
            ctypes.byref(IID_IFileOpenDialog),
            ctypes.byref(dlg),
        )
        if hr < 0 or not dlg.value:
            return {"ok": False, "error": f"CoCreateInstance failed: 0x{hr & 0xFFFFFFFF:08X}"}

        mode = str(req.get("mode") or "folder").lower()
        title = str(req.get("title") or "").strip()
        initial_dir = str(req.get("initial_dir") or "").strip()
        filters = req.get("filters") or []

        # GetOptions (vtable index 10) & SetOptions (vtable index 9)
        get_options = _vtable_fn(dlg, 10, ctypes.c_long, ctypes.POINTER(wintypes.DWORD))
        set_options = _vtable_fn(dlg, 9, ctypes.c_long, wintypes.DWORD)
        opts = wintypes.DWORD(0)
        get_options(dlg, ctypes.byref(opts))

        flags = opts.value | FOS_FORCEFILESYSTEM | FOS_NOCHANGEDIR | FOS_PATHMUSTEXIST | FOS_DONTADDTORECENT
        if mode == "folder":
            flags |= FOS_PICKFOLDERS
        else:
            flags |= FOS_FILEMUSTEXIST
        set_options(dlg, wintypes.DWORD(flags))

        # SetTitle (vtable index 17)
        if title:
            set_title = _vtable_fn(dlg, 17, ctypes.c_long, wintypes.LPCWSTR)
            set_title(dlg, title)

        # SetFileTypes (vtable index 4) for file mode
        filter_arr = None
        if mode != "folder" and filters:
            specs = []
            for entry in filters:
                if isinstance(entry, (list, tuple)) and len(entry) == 2:
                    specs.append(COMDLG_FILTERSPEC(str(entry[0]), str(entry[1])))
            if specs:
                filter_arr = (COMDLG_FILTERSPEC * len(specs))(*specs)
                set_types = _vtable_fn(dlg, 4, ctypes.c_long, wintypes.UINT, ctypes.POINTER(COMDLG_FILTERSPEC))
                set_types(dlg, len(specs), filter_arr)
                set_type_idx = _vtable_fn(dlg, 5, ctypes.c_long, wintypes.UINT)
                set_type_idx(dlg, 1)

        # SetFolder (vtable index 12)
        if initial_dir:
            init_item = _create_shell_item(initial_dir)
            if init_item is not None:
                set_folder = _vtable_fn(dlg, 12, ctypes.c_long, ctypes.c_void_p)
                set_folder(dlg, init_item)

        if dry_run:
            return {"ok": True, "dry_run": True}

        # Show(hwndOwner=0) (vtable index 3): zero cross-process AttachThreadInput
        show_fn = _vtable_fn(dlg, 3, ctypes.c_long, wintypes.HWND)
        hr_show = show_fn(dlg, None)
        if (hr_show & 0xFFFFFFFF) == HRESULT_CANCELLED:
            return {"ok": True, "cancelled": True, "paths": []}
        if hr_show < 0:
            return {"ok": False, "error": f"Show failed: 0x{hr_show & 0xFFFFFFFF:08X}"}

        # GetResult (vtable index 20)
        res_item = ctypes.c_void_p(0)
        get_result = _vtable_fn(dlg, 20, ctypes.c_long, ctypes.POINTER(ctypes.c_void_p))
        hr_res = get_result(dlg, ctypes.byref(res_item))
        if hr_res < 0 or not res_item.value:
            return {"ok": True, "cancelled": True, "paths": []}

        # IShellItem::GetDisplayName (vtable index 5)
        psz_name = ctypes.c_void_p(0)
        get_name = _vtable_fn(res_item, 5, ctypes.c_long, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p))
        hr_name = get_name(res_item, wintypes.DWORD(SIGDN_FILESYSPATH), ctypes.byref(psz_name))
        if hr_name < 0 or not psz_name.value:
            return {"ok": True, "cancelled": True, "paths": []}
        try:
            chosen_path = ctypes.wstring_at(psz_name.value)
        finally:
            ole32.CoTaskMemFree(psz_name)

        return {"ok": True, "cancelled": False, "paths": [chosen_path]}
    finally:
        _com_release(res_item)
        _com_release(init_item)
        _com_release(dlg)
        if need_uninit:
            ole32.OleUninitialize()


def main() -> int:
    dry_run = "--dry-run" in sys.argv[1:]
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace").strip()
    req = json.loads(raw) if raw else {}
    out = _run_dialog(req, dry_run=dry_run)
    sys.stdout.buffer.write(json.dumps(out, ensure_ascii=False).encode("utf-8"))
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
