"""UI language. Chinese Windows stays Chinese. Every other display language uses English."""

from __future__ import annotations

import ctypes
import locale

_EN = {
    "打开 pak / assetbundle": "Open pak / assetbundle",
    "解包 pak": "Unpack pak",
    "提取铺面": "Extract chart",
    "提取正式音频": "Extract full audio",
    "提取预览音频": "Extract preview audio",
    "把 pak 拖进窗口，或点左边按钮打开": "Drop a pak onto the window, or use the button on the left",
    "歌曲 ID": "Song ID",
    "歌名": "Title",
    "歌手": "Artist",
    "应用歌曲信息": "Apply song info",
    "播放正式音频": "Play full audio",
    "播放预览音频": "Play preview audio",
    "停止播放": "Stop",
    "难度": "Difficulty",
    "谱面": "Chart",
    "星级": "Level",
    "大小": "Size",
    "状态": "Status",
    "替换选中的谱面": "Replace selected chart",
    "删除选中的谱面": "Delete selected chart",
    "替换正式音频": "Replace full audio",
    "替换预览音频": "Replace preview audio",
    "提取封面": "Extract cover",
    "替换封面": "Replace cover",
    "保存": "Save",
    "保存 assetbundle": "Save assetbundle",
    "保存 pak": "Save pak",
    "打不开": "Can't open",
    "请把 pak 或 assetbundle 拖进来。": "Drop a pak or an assetbundle.",
    "还没有打开": "Nothing open",
    "先打开要解包的 pak。": "Open a pak before unpacking.",
    "先打开 pak。": "Open a pak first.",
    "不用解包": "Nothing to unpack",
    "当前打开的已经是 assetbundle。": "This file is already an assetbundle.",
    "没有解出来": "Nothing unpacked",
    "没有写出 assetbundle。": "No assetbundle was written.",
    "解包完成": "Unpacked",
    "有的包没解开": "Some packs failed",
    "打开歌曲": "Open song",
    "全部": "All files",
    "正式音频 {size}": "Full audio {size}",
    "预览音频 {size}": "Preview audio {size}",
    "{size} MB": "{size} MB",
    "{size} KB": "{size} KB",
    "{size} 字节": "{size} bytes",
    "封面 {size}": "Cover {size}",
    "来源 {name}": "Source {name}",
    "难度 {n}": "Difficulty {n}",
    "已替换": "Replaced",
    "无谱面": "No chart",
    "名字": "Name",
    "替换 {name}": "Replace {name}",
    "不是 XML": "Not XML",
    "这个文件看起来不是谱面 XML，仍然替换吗？": "This file does not look like chart XML. Replace it anyway?",
    "替换失败": "Replace failed",
    "没有选中": "Nothing selected",
    "先在列表里选中一个难度。": "Select a difficulty in the list first.",
    "没有铺面": "No chart",
    "这个难度是空的，没有可以提取的铺面。": "This difficulty is empty, so there is no chart to extract.",
    "铺面": "Chart",
    "提取失败": "Extract failed",
    "已提取": "Extracted",
    "没有音频": "No audio",
    "这个包里没有这段音频。": "This pack has no audio for that.",
    "不能提取": "Can't extract",
    "这段音频不是 Ogg 或 Wav。": "This audio is not Ogg or Wav.",
    "_预览": "_preview",
    "音频": "Audio",
    "没有谱面": "No chart",
    "这个难度是空的，没有可以删的谱面。": "This difficulty is empty, so there is no chart to delete.",
    "这首谱面": "this chart",
    "删除谱面": "Delete chart",
    "删除 {name}？这个难度的选歌列表里不会再出现这首歌。": "Delete {name}? This song will no longer show up in the list for this difficulty.",
    "删除失败": "Delete failed",
    "不能播放": "Can't play",
    "程序目录里没有 ffplay，没法预览音频。": "ffplay is missing from the program folder, so the audio can't be played.",
    "没有写上": "Not applied",
    "星级和 BPM 要填整数": "Level and BPM must be whole numbers",
    "_封面.png": "_cover.png",
    "选择封面 PNG": "Choose a cover PNG",
    "选择音频": "Choose audio",
    "不是音频": "Not audio",
    "请选择 Ogg 或 Wav 文件。": "Choose an Ogg or Wav file.",
    "已保存": "Saved",
    "没有这个难度": "That difficulty does not exist",
    "这个难度已经有谱面": "This difficulty already has a chart",
    "这个难度没有谱面": "This difficulty has no chart",
    "已经有同名谱面": "A chart with that name already exists",
    "谱面不在包里": "The chart is not in the pack",
    "不是 UnityWeb assetbundle": "This is not a UnityWeb assetbundle",
    "缺少 lzma.exe，不能打出游戏能读的包": "lzma.exe is missing, so a pack the game can read can't be written",
    "lzma 压缩失败": "LZMA compression failed",
    "星级从 1 开始": "Level starts at 1",
    "音频对象里没有 Ogg 或 Wav 数据": "The audio object has no Ogg or Wav data",
    "封面对象太短": "The cover object is too short",
    "封面尺寸无效": "The cover size is invalid",
    "封面里没有像素数据": "The cover has no pixel data",
    "请选择 PNG 图片": "Choose a PNG image",
    "这张 PNG 不完整": "This PNG is incomplete",
    "请使用 24 位或 32 位、不交错的 PNG": "Use a non-interlaced 24-bit or 32-bit PNG",
    "这张 PNG 的像素不完整": "This PNG's pixels are incomplete",
    "这张 PNG 的扫描行无法读取": "This PNG's scanlines can't be read",
    "封面像素数量不对": "The cover has the wrong number of pixels",
    "这张封面是压缩格式（{width}×{height}），只能替换 32 位未压缩封面": "This cover is compressed ({width}×{height}). Only an uncompressed 32-bit cover can be replaced",
    "封面必须是 {width}×{height} 的 PNG，这张是 {got_width}×{got_height}": "The cover must be a {width}×{height} PNG. This one is {got_width}×{got_height}",
    "谱面里没有 bpm 属性": "The chart has no bpm attribute",
    "这是预览包，旁边没有正式曲 pak / assetbundle": "This is a preview pack, and the full song pak / assetbundle is not beside it",
    "这个难度不是空的": "This difficulty is not empty",
    "谱面名字不能为空，也不能包含路径": "The chart name can't be empty or contain a path",
    "已经有叫 {name} 的文件": "A file named {name} already exists",
    "没有这个谱面": "That chart does not exist",
    "谱面名字重复": "Chart names must be unique",
    "旁边没有 preview pak，不能替换预览音频": "There is no preview pak beside it, so the preview audio can't be replaced",
    "旁边没有预览包，封面在 preview 里": "There is no preview pack beside it. The cover lives in the preview pack",
    "预览包里没有封面": "The preview pack has no cover",
    "旁边没有预览包，歌曲信息写在 preview 里": "There is no preview pack beside it. Song info lives in the preview pack",
    "{name} 里没有 .assetbundle": "{name} has no .assetbundle",
}


def _display_language_is_chinese():
    """Windows display language, not the regional number format."""
    try:
        lang_id = int(ctypes.windll.kernel32.GetUserDefaultUILanguage())
    except Exception:
        lang_id = 0
    if lang_id:
        return (lang_id & 0x3FF) == 0x04
    for name in (locale.getlocale()[0],):
        if name and name.lower().replace("-", "_").startswith("zh"):
            return True
    return False


chinese = _display_language_is_chinese()


def set_chinese(value):
    global chinese
    chinese = bool(value)


def t(text, **kwargs):
    if not chinese:
        text = _EN.get(text, text)
    if kwargs:
        return text.format(**kwargs)
    return text
