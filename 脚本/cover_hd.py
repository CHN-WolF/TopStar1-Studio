#!/usr/bin/env python3
"""Multi-platform & search-engine HD cover fetcher + 4x upscaler for TopStar2 covers.

Two-stage search architecture (multi-language: Chinese / Korean / Japanese / English):
  Stage 1 — Authoritative Music Platforms (12 platforms, concurrent):
    - Apple Music / iTunes (US / TW / CN / JP: song, musicVideo, verified artistId albums)
    - Melon (Korea: 1000x1000 official K-Pop covers & artist photos)
    - Naver VIBE (Korea: uncompressed 1000px-3400px master studio covers & artist photos)
    - Genie Music (Korea: 600x600 official Korean album covers)
    - QQ Music (China: 800x800 studio covers)
    - NetEase Cloud Music (China: full-res studio covers)
    - KuGou Music (China: 1000x1000 studio covers)
    - KuWo Music (China: 500x500 studio covers)
    - Deezer (Global: 1000x1000 covers + verified artist HD portraits)
    - Genius (Global: 1000x1000 official song artwork)
    - YouTube Official MV (1280x720 16:9 HD MV stills)
    - MusicBrainz + Cover Art Archive (1200px archival CD/single scans)
  Stage 2 — Search Engine HD Images (2 engines, concurrent):
    - Bing Images (large-size filter, global multi-language)
    - 360 Images (Chinese / HK-TW / K-Pop / J-Pop HD artwork & promo photos)

Strict 5-tier ordering (with visual pixel deduplication, uncapped):
  Tier 1 (50) - 歌曲单曲 / 官方MV（权威音乐平台）
  Tier 2 (40) - 对应专辑（权威音乐平台原版专辑）
  Tier 3 (30) - 歌手写真 / 别版（权威音乐平台官方写真、该曲别版）
  Tier 4 (20) - 歌手其他专辑（权威音乐平台同 verified artistId）
  Tier 5 (10) - 搜索引擎高清图（Bing + 360 搜图，按相关度与权威站点排序）
"""
from __future__ import annotations

import hashlib
import html as html_mod
import json
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from io import BytesIO
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
TOOL_ROOT = SCRIPT_DIR.parent
UI_CONFIG_PATH = SCRIPT_DIR / "ui_config.json"
CONFIG_PATH = SCRIPT_DIR / "tool_config.json"
HD_CACHE_DIR = TOOL_ROOT / "cover_hd_cache"
UPSCALE_CACHE_DIR = HD_CACHE_DIR / "upscaled_4x"
PRESET_CACHE_DIR = HD_CACHE_DIR / "studio_presets"
CACHE_VERSION = 5  # Auto-invalidate older cache entries after YouTube Music integration
PRESET_VERSION = 1

# Registry of all supported search platforms: (id, display_label, category)
PLATFORMS: list[tuple[str, str, str]] = [
    ("itunes", "Apple Music / iTunes", "权威音乐平台"),
    ("ytmusic", "YouTube Music", "权威音乐平台"),
    ("vibe", "Naver VIBE (韩)", "权威音乐平台"),
    ("melon", "Melon (韩)", "权威音乐平台"),
    ("genie", "Genie (韩)", "权威音乐平台"),
    ("qq", "QQ音乐", "权威音乐平台"),
    ("netease", "网易云音乐", "权威音乐平台"),
    ("kugou", "酷狗音乐", "权威音乐平台"),
    ("kuwo", "酷我音乐", "权威音乐平台"),
    ("deezer", "Deezer (含写真)", "权威音乐平台"),
    ("genius", "Genius", "权威音乐平台"),
    ("youtube", "YouTube 官方MV", "权威音乐平台"),
    ("musicbrainz", "MusicBrainz 档案", "权威音乐平台"),
    ("bing", "Bing 图片搜索", "搜索引擎"),
    ("so360", "360 图片搜索", "搜索引擎"),
]
ALL_PLATFORM_IDS: list[str] = [pid for pid, _, _ in PLATFORMS]
MUSIC_PLATFORM_IDS: set[str] = {pid for pid, _, cat in PLATFORMS if cat == "权威音乐平台"}
WEB_PLATFORM_IDS: set[str] = {pid for pid, _, cat in PLATFORMS if cat == "搜索引擎"}
PLATFORM_LABELS: dict[str, str] = {pid: lbl for pid, lbl, _ in PLATFORMS}
PLATFORM_LABELS_EN: dict[str, str] = {
    "itunes": "Apple Music / iTunes",
    "ytmusic": "YouTube Music",
    "vibe": "Naver VIBE (KR)",
    "melon": "Melon (KR)",
    "genie": "Genie (KR)",
    "qq": "QQ Music",
    "netease": "NetEase Cloud Music",
    "kugou": "KuGou Music",
    "kuwo": "KuWo Music",
    "deezer": "Deezer (w/ Portraits)",
    "genius": "Genius",
    "youtube": "YouTube Official MV",
    "musicbrainz": "MusicBrainz Archive",
    "bing": "Bing Images",
    "so360": "360 Images",
}
PLATFORM_CATEGORY_KEYS: dict[str, str] = {
    pid: ("web" if cat == "搜索引擎" else "music")
    for pid, _, cat in PLATFORMS
}


def localize_platform_source(platform_id: str, raw_source: str, lang: str = "zh") -> str:
    """Return a clean localized platform/source display name without mutating stored Chinese metadata."""
    if lang != "en":
        return raw_source
    pid = (platform_id or "").strip().lower()
    if pid in PLATFORM_LABELS_EN:
        return PLATFORM_LABELS_EN[pid]
    if raw_source == "剪贴板粘贴":
        return "Clipboard"
    if raw_source == "本地选图":
        return "Local Image"
    return raw_source


def load_enabled_platforms() -> set[str]:
    """Load user's enabled platform IDs from ui_config.json (fallback: tool_config.json)."""
    for path in (UI_CONFIG_PATH, CONFIG_PATH):
        if path.is_file():
            try:
                cfg = json.loads(path.read_text(encoding="utf-8"))
                raw = cfg.get("enabled_platforms")
                if isinstance(raw, list):
                    return {str(x) for x in raw if str(x) in PLATFORM_LABELS}
            except Exception:
                pass
    return set(ALL_PLATFORM_IDS)


def save_enabled_platforms(enabled: set[str] | list[str]) -> None:
    """Persist user's enabled platform IDs into ui_config.json (and sync tool_config.json)."""
    ordered = [pid for pid in ALL_PLATFORM_IDS if pid in enabled]
    for path in (UI_CONFIG_PATH, CONFIG_PATH):
        if path is CONFIG_PATH and not path.is_file():
            continue
        cfg: dict = {}
        if path.is_file():
            try:
                cfg = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                cfg = {}
        cfg["enabled_platforms"] = ordered
        path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

# Per-host gentle rate limiting
_ITUNES_LOCK = threading.Lock()
_ITUNES_LAST_TS = 0.0
_ITUNES_MIN_INTERVAL = 0.28

_MB_LOCK = threading.Lock()
_MB_LAST_TS = 0.0
_MB_MIN_INTERVAL = 1.05  # MusicBrainz policy: <= 1 req/s

# 5-tier priority constants (higher = shown first)
TIER_SONG_SINGLE = 50    # Authoritative platform: exact song single / official MV
TIER_SONG_ALBUM = 40     # Authoritative platform: original studio album/EP for exact song
TIER_ARTIST_OR_ALT = 30  # Authoritative platform: verified artist portrait / live or alt ver
TIER_ARTIST_OTHER = 20   # Authoritative platform: other albums by SAME verified artistId
TIER_WEB_SEARCH = 10     # Search engine HD artwork / MV stills / promotional photos

TIER_LABELS = {
    TIER_SONG_SINGLE: "单曲/MV",
    TIER_SONG_ALBUM: "对应专辑",
    TIER_ARTIST_OR_ALT: "歌手/别版",
    TIER_ARTIST_OTHER: "歌手其他专辑",
    TIER_WEB_SEARCH: "全网搜图",
}

TIER_LABELS_EN: dict[str, str] = {
    "单曲/MV": "Single / MV",
    "对应专辑": "Album",
    "歌手/别版": "Artist / Alt",
    "歌手其他专辑": "Other Album",
    "全网搜图": "Web Search",
    "官方MV": "Official MV",
    "歌手写真": "Artist Photo",
    "手动选图": "Manual",
}


def localize_tier_label(label: str, lang: str = "zh") -> str:
    if lang != "en":
        return label
    return TIER_LABELS_EN.get(label, label)

# Exact metadata typos in TopStar1 info.csv that should be replaced outright
_EXACT_TYPO_ARTISTS = {"sister"}
_EXACT_TYPO_TITLES = {"hertbeat"}

# Multi-language artist canonical aliases (KR / CN / JP / EN)
_ARTIST_ALIASES: dict[str, list[str]] = {
    "sister": ["SISTAR", "씨스타"],
    "sistar": ["SISTAR", "씨스타"],
    "stellar": ["Stellar", "스텔라"],
    "miss a": ["miss A", "미쓰에이"],
    "a pink": ["Apink", "에이핑크", "A Pink"],
    "apink": ["Apink", "에이핑크"],
    "seung ri": ["SEUNGRI", "승리", "胜利"],
    "se7en": ["SE7EN", "세븐"],
    "t-ara": ["T-ara", "티아라", "T-ARA"],
    "t-ara qbs": ["QBS", "T-ara", "티아라"],
    "jiyeon (t-ara)": ["JIYEON", "지연", "Park Jiyeon"],
    "t-ara & chopsticks brothers": ["T-ara", "티아라", "筷子兄弟"],
    "orange caramel": ["Orange Caramel", "오렌지캬라멜"],
    "wonder girls": ["Wonder Girls", "원더걸스"],
    "bigbang": ["BIGBANG", "빅뱅"],
    "g-dragon": ["G-DRAGON", "지드래곤"],
    "2ne1": ["2NE1", "투애니원"],
    "2pm": ["2PM", "투피엠"],
    "aoa": ["AOA", "에이오에이"],
    "kara": ["KARA", "카라"],
    "henry": ["HENRY", "헨리", "劉憲華", "刘宪华"],
    "boa": ["BoA", "보아"],
    "da mouth": ["大嘴巴", "Da Mouth"],
    "s.h.e": ["S.H.E", "SHE"],
    "sigma": ["SIGMA"],
    "lady gaga": ["Lady Gaga"],
    "生物股长": ["いきものがかり", "Ikimonogakari", "生物股长"],
    "樱桃帮": ["樱桃帮", "櫻桃幫", "Cherry Boom"],
    "櫻桃幫": ["櫻桃幫", "樱桃帮", "Cherry Boom"],
    "飞轮海": ["飞轮海", "飛輪海", "Fahrenheit"],
    "飛輪海": ["飛輪海", "飞轮海", "Fahrenheit"],
    "张韶涵": ["张韶涵", "張韶涵", "Angela Chang"],
    "張韶涵": ["張韶涵", "张韶涵", "Angela Chang"],
    "潘玮柏": ["潘玮柏", "潘瑋柏", "Wilber Pan"],
    "潘瑋柏": ["潘瑋柏", "潘玮柏", "Wilber Pan"],
    "郭采洁": ["郭采洁", "郭采潔", "Amber Kuo"],
    "郭采潔": ["郭采潔", "郭采洁", "Amber Kuo"],
    "郭书瑶": ["郭书瑶", "郭書瑤", "Yao Yao"],
    "郭書瑤": ["郭書瑤", "郭书瑶", "Yao Yao"],
    "吴克群": ["吴克群", "吳克群", "Kenji Wu"],
    "吳克群": ["吳克群", "吴克群", "Kenji Wu"],
    "温岚": ["温岚", "溫嵐", "Landy Wen"],
    "溫嵐": ["溫嵐", "温岚", "Landy Wen"],
    "五月天": ["五月天", "Mayday"],
    "丁当": ["丁当", "丁噹", "Della"],
    "丁噹": ["丁噹", "丁当", "Della"],
}

_KPOP_ARTISTS = {
    "sistar", "stellar", "missa", "apink", "seungri", "se7en", "tara", "qbs",
    "jiyeon", "orangecaramel", "wondergirls", "bigbang", "gdragon", "2ne1",
    "2pm", "aoa", "kara", "henry", "boa",
}

_NON_KPOP_GENRES = {
    "house", "metal", "heavy metal", "death metal", "techno", "trance",
    "dubstep", "drum & bass", "country", "classical", "classical crossover",
    "古典跨界", "浩室", "金屬樂", "金属", "乡村", "jazz", "blues", "reggae",
}

# Song-specific bilingual aliases: (clean_title_lower, artist_lower) or (clean_title_lower, "")
_SONG_ALIASES: dict[tuple[str, str], list[str]] = {
    ("mask", "stellar"): ["마스크", "Mask"],
    ("marionette", "stellar"): ["마리오네트", "Marionette"],
    ("how can i do", "seung ri"): ["What Can I Do", "어쩌라고"],
    ("hertbeat", "2pm"): ["Heartbeat"],
    ("hertbeat", ""): ["Heartbeat"],
    ("我最走红", "2ne1"): ["I Am The Best", "내가 제일 잘 나가"],
    ("我最走红", ""): ["I Am The Best", "내가 제일 잘 나가"],
    ("就算不能唱歌", "se7en"): ["When I Can't Sing", "내가 노래를 못해도"],
    ("就算不能唱歌", ""): ["When I Can't Sing", "내가 노래를 못해도"],
    ("一分一秒", "jiyeon (t-ara)"): ["Never Ever", "1분 1초", "1MIN 1SEC"],
    ("一分一秒", ""): ["Never Ever", "1분 1초", "1MIN 1SEC"],
    ("小苹果", "t-ara & chopsticks brothers"): ["Little Apple", "小苹果"],
    ("number 9", "t-ara"): ["Number Nine", "No.9", "넘버나인", "Number 9"],
    ("follow me", "2ne1"): ["Try to Follow Me", "날 따라 해봐요", "Follow Me"],
    ("it hurts", "2ne1"): ["It Hurts", "아파"],
    ("miniskirt", "aoa"): ["Miniskirt", "짧은 치마"],
    ("catallena", "orange caramel"): ["Catallena", "까탈레나"],
    ("lipstick", "orange caramel"): ["Lipstick", "립스틱"],
    ("abing abing", "orange caramel"): ["Abing Abing", "아빙아빙"],
    ("aing", "orange caramel"): ["Aing", "A-ing", "아잉"],
    ("alone", "sister"): ["Alone", "나혼자"],
    ("alone", "sistar"): ["Alone", "나혼자"],
    ("lovey dovey", "t-ara"): ["Lovey-Dovey", "Lovey Dovey"],
    ("ブルーバード", ""): ["ブルーバード", "Blue Bird"],
    ("風のように", ""): ["風のように", "Kaze no You ni"],
    ("u u u", ""): ["U U U", "UUU"],
    ("d.i.s.c.o", ""): ["D.I.S.C.O", "DISCO"],
}

# Compilation / DJ mix / spam album keywords -> hard reject
_REJECT_ALBUM_KEYWORDS = (
    "dj central", "dj mix", "various artists", "karaoke", "tribute", "lullaby", "8-bit",
    "ringtone", "0.8x", "sped up", "slowed", "dj版", "翻唱", "k-pop hits",
    "kpop hits", "top 100", "non-stop", "workout mix", "club mix", "club hits",
    "compilation", "soundtrack hits", "party hits", "summer hits",
    "인기댄스가요", "배경음악", "모음집", "베스트 가요",
    "vol. 1", "vol. 2", "vol. 3", "vol. 4", "vol. 5", "vol. 6", "vol. 7",
    "vol. 8", "vol. 9", "vol. 10", "vol. 11", "vol. 12",
)

# Live / tour / remix / best-of regex patterns (word-bounded so "Alive" != "live")
_ALT_VERSION_PATTERNS = tuple(
    re.compile(pat, re.I)
    for pat in (
        r"\blive\b", r"\btour\b", r"\bconcert\b", r"\bdome\b",
        r"\bin seoul\b", r"\bin japan\b", r"\bkyocera\b",
        r"\bjp version\b", r"\bjapanese ver", r"\bchinese ver", r"\benglish ver",
        r"\bremix(?:es)?\b", r"\bradio mix\b", r"\bclub version\b", r"\bacoustic\b",
        r"\binstrumental\b", r"\binst\.", r"\bmr\b", r"\bver\.",
        r"\bspecial event\b", r"\bfinal in\b", r"\bfrom the first take\b",
        r"\bbest of\b", r"\bthe best\b", r"\bgreatest hits\b",
        r"\bbest selection\b", r"\bcollection\b", r"bestセレクション",
        r"演唱会", r"現場", r"现场", r"伴奏", r"钢琴版", r"演奏版", r"精選", r"精选",
    )
)

# Web image search: domains/terms to reject (stock watermarks, sheet music, spam)
_WEB_REJECT_DOMAINS = (
    "shutterstock.com", "gettyimages.com", "alamy.com", "istockphoto.com",
    "dreamstime.com", "123rf.com", "depositphotos.com", "vecteezy.com",
    "stock.adobe.com", "pinterest.com", "pinimg.com", "tiktok.com",
    "sheetmusicplus.com", "musescore.com", "musicnotes.com",
)
_WEB_REJECT_TITLE_WORDS = (
    "karaoke", "covered by", "cover by", "piano cover", "guitar tab",
    "sheet music", "chords", "reaction", "dance practice mirror",
    "8-bit", "ringtone", "翻唱", "吉他谱", "钢琴谱", "简谱", "伴奏", "歌词图",
)
_WEB_TRUSTED_MUSIC_DOMAINS = (
    "mzstatic.com", "images.genius.com", "i.discogs.com", "coverartarchive.org",
    "y.gtimg.cn", "music.126.net", "kugou.com", "dzcdn.net", "i.scdn.co",
    "m.media-amazon.com", "i.ytimg.com", "lastfm.freetls.fastly.net",
    "upload.wikimedia.org", "cdnimg.melon.co.kr", "image.bugsm.co.kr",
)

# Simplified -> Traditional mapping covering CJK songs/artists
_S2T = str.maketrans(
    "爱帮宝车当动风国红欢话节洁兰岚乐丽莲恋龙轮玛梦魔鸟苹气强蔷热伤韶声书双甜头玮温吴现樱鱼瑶张专",
    "愛幫寶車噹動風國紅歡話節潔蘭嵐樂麗蓮戀龍輪瑪夢魔鳥蘋氣強薔熱傷韶聲書雙甜頭瑋溫吳現櫻魚瑤張專",
)


def _norm_text(s: str) -> str:
    s = (s or "").strip().lower().translate(_S2T)
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]|【[^】]*】|《|》|「|」|『|』", " ", s)
    s = re.sub(r"[^\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+", "", s)
    return s


def _clean_title(title: str) -> str:
    t = (title or "").strip()
    t = re.sub(r"\s*\((?:ver\.?\s*\d+|master|kr|cn|jp|remix|edit)\)\s*", " ", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip()
    return t or title.strip()


def _has_cjk(text: str) -> bool:
    return bool(re.search(r"[\u3040-\u30ff\u3400-\u9fff]", text))


def _has_hangul(text: str) -> bool:
    return bool(re.search(r"[\uac00-\ud7af]", text))


def _has_kana(text: str) -> bool:
    return bool(re.search(r"[\u3040-\u30ff]", text))


def _is_kpop_artist(singer: str, want_singers: list[str]) -> bool:
    for s in [singer] + list(want_singers):
        if _has_hangul(s):
            return True
        if _norm_text(s) in _KPOP_ARTISTS:
            return True
    return False


def _strict_sim(a: str, b: str) -> float:
    na, nb = _norm_text(a), _norm_text(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    shorter, longer = min(len(na), len(nb)), max(len(na), len(nb))
    ratio = shorter / longer
    if (na in nb or nb in na) and ratio >= 0.65:
        return 0.80 + 0.18 * ratio
    return SequenceMatcher(None, na, nb).ratio()


def _artist_match_score(cand_artist: str, want_singers: list[str]) -> float:
    if not cand_artist or not want_singers:
        return 0.0
    parts = re.split(r"\s*(?:,|&|/|·|、|\bfeat\.?\b|\bft\.?\b|\bwith\b|\bx\b)\s*", cand_artist, flags=re.I)
    cand_tokens: list[str] = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        cand_tokens.append(p)
        # Also extract bilingual parenthesized artist aliases like "스텔라(Stellar)" or "빅뱅(BIGBANG)"
        for inner in re.findall(r"\(([^()]+)\)", p):
            inner = inner.strip()
            if inner and inner not in cand_tokens:
                cand_tokens.append(inner)
    if cand_artist.strip() not in cand_tokens:
        cand_tokens.append(cand_artist.strip())

    best = 0.0
    for ws in want_singers:
        nws = _norm_text(ws)
        if not nws:
            continue
        for idx, tok in enumerate(cand_tokens):
            ntok = _norm_text(tok)
            if not ntok:
                continue
            if ntok == nws:
                # Primary / solo artist ranks slightly above 3rd/4th featured/writer credit
                exact_score = 1.0 if idx == 0 else (0.96 if idx == 1 else 0.88)
                if exact_score > best:
                    best = exact_score
                continue
            shorter, longer = min(len(ntok), len(nws)), max(len(ntok), len(nws))
            if shorter <= 4:
                sim = SequenceMatcher(None, ntok, nws).ratio()
                if sim < 0.88:
                    sim *= 0.45
            else:
                sim = SequenceMatcher(None, ntok, nws).ratio()
                if shorter / longer < 0.72:
                    sim *= 0.65
            if sim > best:
                best = sim
    return best


def _title_match_score(cand_title: str, want_titles: list[str]) -> float:
    if not cand_title or not want_titles:
        return 0.0
    base_cand = re.split(r"\s+[-–—]\s+", cand_title, maxsplit=1)[0].strip()
    cand_forms = [cand_title]
    if base_cand and base_cand != cand_title:
        cand_forms.append(base_cand)
    # Also inspect bilingual parenthesized titles like "아빙아빙(ABING ABING)" or "나혼자 (Alone)"
    for inner in re.findall(r"\(([^()]+)\)", cand_title):
        inner = inner.strip()
        if inner and inner not in cand_forms and not _is_alt_version(inner, "", want_titles):
            cand_forms.append(inner)
    best = 0.0
    for wt in want_titles:
        if not wt:
            continue
        for cf in cand_forms:
            sim = _strict_sim(cf, wt)
            if sim > best:
                best = sim
    return best


def _is_rejected_meta(track: str, artist: str, album: str, want_titles: list[str]) -> bool:
    low = f"{track} {artist} {album}".lower()
    want_low = " ".join(want_titles).lower()
    for bad in _REJECT_ALBUM_KEYWORDS:
        if bad in low and bad not in want_low:
            return True
    parts = re.split(r"\s*(?:,|&|/|·|、)\s*", artist or "")
    for tok in parts:
        if _norm_text(tok) in ("variousartists", "various", "va", "群星", "合辑"):
            return True
    return False


def _is_alt_version(track: str, album: str, want_titles: list[str]) -> bool:
    text = f"{track} {album}"
    want_text = " ".join(want_titles)
    for pat in _ALT_VERSION_PATTERNS:
        if pat.search(text) and not pat.search(want_text):
            return True
    return False


def _build_query_plan(title: str, singer: str) -> tuple[list[tuple[str, str]], list[str], list[str]]:
    """Build ordered (title, singer) query plan + canonical want_titles / want_singers."""
    t_clean = _clean_title(title)
    s_clean = re.sub(r"\s+", " ", (singer or "").strip())
    t_key = t_clean.lower()
    s_key = s_clean.lower()

    t_list: list[str] = []
    for pair_key in ((t_key, s_key), (t_key, "")):
        for alias in _SONG_ALIASES.get(pair_key, []):
            if alias not in t_list:
                t_list.append(alias)
    if t_key not in _EXACT_TYPO_TITLES and t_clean not in t_list:
        if t_list and (_has_cjk(t_clean) or t_key in ("how can i do", "follow me", "mask", "marionette")):
            t_list.append(t_clean)
        else:
            t_list.insert(0, t_clean)
    if not t_list:
        t_list = [t_clean]

    s_list: list[str] = []
    for alias in _ARTIST_ALIASES.get(s_key, []):
        if alias not in s_list:
            s_list.append(alias)
    if s_clean and s_key not in _EXACT_TYPO_ARTISTS and s_clean not in s_list:
        if s_list and s_key in ("a pink", "seung ri", "jiyeon (t-ara)", "t-ara & chopsticks brothers", "t-ara qbs"):
            s_list.append(s_clean)
        else:
            s_list.insert(0, s_clean)
    if not s_list:
        s_list = [s_clean] if s_clean else [""]

    queries: list[tuple[str, str]] = []
    for tv in t_list[:3]:
        for sv in s_list[:2]:
            pair = (tv, sv)
            if pair not in queries:
                queries.append(pair)
    kr_t = next((t for t in t_list if _has_hangul(t)), None)
    kr_s = next((s for s in s_list if _has_hangul(s)), None)
    if kr_t and kr_s and (kr_t, kr_s) not in queries:
        queries.insert(0, (kr_t, kr_s))
    elif kr_t and s_list and (kr_t, s_list[0]) not in queries:
        queries.insert(0, (kr_t, s_list[0]))

    want_titles = list(dict.fromkeys(t_list))
    want_singers = list(dict.fromkeys([s for s in s_list if s]))
    return queries[:4], want_titles, want_singers


def _classify_and_score(
    *,
    track: str,
    artist: str,
    album: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
    genre: str = "",
    release_year: int = 0,
    is_mv: bool = False,
) -> tuple[int, float] | None:
    if _is_rejected_meta(track, artist, album, want_titles):
        return None

    g_low = (genre or "").strip().lower()
    if kpop_expected and g_low in _NON_KPOP_GENRES:
        return None

    t_score = _title_match_score(track, want_titles)
    alb_t_score = _title_match_score(album, want_titles)
    best_t = max(t_score, alb_t_score * 0.94)

    if want_singers:
        s_score = _artist_match_score(artist, want_singers)
        if s_score < 0.78:
            return None
        if best_t < 0.68:
            return None
    else:
        s_score = 0.85
        if best_t < 0.75:
            return None

    if kpop_expected and release_year >= 2020:
        if g_low and not any(k in g_low for k in ("k-pop", "韓", "韩", "dance", "asia", "j-pop", "c-pop")):
            if not _has_hangul(track) and not _has_hangul(album):
                return None

    alt_ver = _is_alt_version(track, album, want_titles)
    kpop_bonus = 0.05 if (kpop_expected and (any(k in g_low for k in ("k-pop", "韓", "韩")) or _has_hangul(track) or _has_hangul(album))) else 0.0
    base_score = 0.56 * best_t + 0.44 * s_score + kpop_bonus

    if alt_ver:
        return TIER_ARTIST_OR_ALT, base_score - 0.12

    if is_mv:
        return TIER_SONG_SINGLE, base_score - 0.02

    if alb_t_score >= 0.76 or "single" in album.lower():
        return TIER_SONG_SINGLE, base_score + (0.04 if alb_t_score >= 0.76 else 0.0)

    return TIER_SONG_ALBUM, base_score


def _http_get_text(url: str, headers: dict[str, str] | None = None, timeout: float = 8.0) -> str:
    global _ITUNES_LAST_TS, _MB_LAST_TS
    hdrs = {"User-Agent": USER_AGENT}
    if headers:
        hdrs.update(headers)
    is_itunes = "itunes.apple.com" in url
    is_mb = "musicbrainz.org" in url

    for attempt in range(2):
        if is_itunes:
            with _ITUNES_LOCK:
                now = time.monotonic()
                wait = _ITUNES_MIN_INTERVAL - (now - _ITUNES_LAST_TS)
                if wait > 0:
                    time.sleep(wait)
                _ITUNES_LAST_TS = time.monotonic()
        elif is_mb:
            with _MB_LOCK:
                now = time.monotonic()
                wait = _MB_MIN_INTERVAL - (now - _MB_LAST_TS)
                if wait > 0:
                    time.sleep(wait)
                _MB_LAST_TS = time.monotonic()

        req = urllib.request.Request(url, headers=hdrs)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt == 0:
                time.sleep(1.5)
                continue
            raise
    return ""


def _http_get_json(url: str, headers: dict[str, str] | None = None, timeout: float = 8.0) -> dict:
    txt = _http_get_text(url, headers=headers, timeout=timeout)
    return json.loads(txt) if txt else {}


def _parse_year(date_str: str | None) -> int:
    if not date_str or len(date_str) < 4:
        return 0
    try:
        return int(date_str[:4])
    except ValueError:
        return 0


# ---- Stage 1: Authoritative Music Platforms --------------------------------

def _search_itunes_songs(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    countries: tuple[str, ...],
    kpop_expected: bool,
) -> tuple[list[dict], list[tuple[int, str]]]:
    out: list[dict] = []
    verified_artists: list[tuple[int, str]] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out, verified_artists

    for country in countries:
        url = (
            "https://itunes.apple.com/search?"
            + urllib.parse.urlencode({
                "term": q,
                "entity": "song",
                "limit": "12",
                "country": country,
            })
        )
        try:
            data = _http_get_json(url, timeout=8.0)
        except Exception:
            continue
        for item in data.get("results", []):
            art100 = item.get("artworkUrl100") or ""
            if not art100:
                continue
            track = item.get("trackName") or ""
            artist = item.get("artistName") or ""
            album = item.get("collectionName") or ""
            genre = item.get("primaryGenreName") or ""
            year = _parse_year(item.get("releaseDate"))
            res = _classify_and_score(
                track=track,
                artist=artist,
                album=album,
                want_titles=want_titles,
                want_singers=want_singers,
                kpop_expected=kpop_expected,
                genre=genre,
                release_year=year,
                is_mv=False,
            )
            if res is None:
                continue
            tier, score = res
            art_hd = re.sub(r"/\d+x\d+bb\.", "/1200x1200bb.", art100)
            aid = int(item.get("artistId") or 0)
            if aid > 0 and (aid, country) not in verified_artists:
                verified_artists.append((aid, country))
            out.append({
                "url": art_hd,
                "source": f"iTunes({country})",
                "tier": tier,
                "tier_label": TIER_LABELS[tier],
                "track": track,
                "artist": artist,
                "album": album,
                "score": score,
                "artist_id": aid,
            })
        if any(c["tier"] >= TIER_SONG_ALBUM and c["score"] >= 0.88 for c in out):
            break
    return out, verified_artists


def _search_itunes_mv(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    countries: tuple[str, ...],
    kpop_expected: bool,
) -> list[dict]:
    out: list[dict] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out
    for country in countries[:1]:
        url = (
            "https://itunes.apple.com/search?"
            + urllib.parse.urlencode({
                "term": q,
                "entity": "musicVideo",
                "limit": "6",
                "country": country,
            })
        )
        try:
            data = _http_get_json(url, timeout=8.0)
        except Exception:
            continue
        for item in data.get("results", []):
            art100 = item.get("artworkUrl100") or ""
            if not art100:
                continue
            track = item.get("trackName") or ""
            artist = item.get("artistName") or ""
            genre = item.get("primaryGenreName") or ""
            year = _parse_year(item.get("releaseDate"))
            res = _classify_and_score(
                track=track,
                artist=artist,
                album=track,
                want_titles=want_titles,
                want_singers=want_singers,
                kpop_expected=kpop_expected,
                genre=genre,
                release_year=year,
                is_mv=True,
            )
            if res is None:
                continue
            tier, score = res
            art_hd = re.sub(r"/\d+x\d+bb\.", "/1200x1200bb.", art100)
            out.append({
                "url": art_hd,
                "source": f"iTunes MV({country})",
                "tier": tier,
                "tier_label": "官方MV",
                "track": track,
                "artist": artist,
                "album": f"{track} (MV)",
                "score": score,
            })
    return out


def _lookup_itunes_verified_artist_albums(
    verified_artists: list[tuple[int, str]],
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
) -> list[dict]:
    """Tier 4: Official studio albums strictly by verified numeric iTunes artistId."""
    out: list[dict] = []
    for aid, country in verified_artists[:1]:
        url = (
            "https://itunes.apple.com/lookup?"
            + urllib.parse.urlencode({
                "id": str(aid),
                "entity": "album",
                "limit": "15",
                "country": country,
            })
        )
        try:
            data = _http_get_json(url, timeout=8.0)
        except Exception:
            continue
        for item in data.get("results", []):
            if item.get("wrapperType") != "collection":
                continue
            art100 = item.get("artworkUrl100") or ""
            if not art100:
                continue
            album = item.get("collectionName") or ""
            artist = item.get("artistName") or ""
            genre = item.get("primaryGenreName") or ""
            if _is_rejected_meta(album, artist, album, want_titles):
                continue
            if kpop_expected and genre.lower() in _NON_KPOP_GENRES:
                continue
            if want_singers and _artist_match_score(artist, want_singers) < 0.78:
                continue
            alt_penalty = 0.15 if _is_alt_version(album, album, want_titles) else 0.0
            art_hd = re.sub(r"/\d+x\d+bb\.", "/1200x1200bb.", art100)
            alb_sim = _title_match_score(album, want_titles)
            tier = TIER_SONG_ALBUM if alb_sim >= 0.78 else TIER_ARTIST_OTHER
            out.append({
                "url": art_hd,
                "source": f"iTunes专辑({country})",
                "tier": tier,
                "tier_label": TIER_LABELS[tier],
                "track": album,
                "artist": artist,
                "album": album,
                "score": (0.85 if tier == TIER_SONG_ALBUM else 0.72) - alt_penalty,
            })
    return out


def _search_qqmusic(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
) -> list[dict]:
    """QQ Music (huge catalog for Chinese, HK/TW, K-Pop, J-Pop, and Western music)."""
    out: list[dict] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out
    url = (
        "https://c.y.qq.com/soso/fcgi-bin/client_search_cp?"
        + urllib.parse.urlencode({"w": q, "p": "1", "n": "10", "format": "json"})
    )
    try:
        data = _http_get_json(url, headers={"Referer": "https://y.qq.com/"}, timeout=7.0)
    except Exception:
        return out

    seen_mid: set[str] = set()
    for s in (data.get("data") or {}).get("song", {}).get("list") or []:
        mid = (s.get("albummid") or "").strip()
        if not mid or mid in seen_mid:
            continue
        track = s.get("songname") or ""
        artists = ", ".join(a.get("name") or "" for a in (s.get("singer") or []) if a.get("name"))
        album_name = s.get("albumname") or ""
        res = _classify_and_score(
            track=track,
            artist=artists,
            album=album_name,
            want_titles=want_titles,
            want_singers=want_singers,
            kpop_expected=kpop_expected,
        )
        if res is None:
            continue
        tier, score = res
        seen_mid.add(mid)
        pic = f"https://y.gtimg.cn/music/photo_new/T002R800x800M000{mid}.jpg"
        out.append({
            "url": pic,
            "source": "QQ音乐",
            "tier": tier,
            "tier_label": TIER_LABELS[tier],
            "track": track,
            "artist": artists,
            "album": album_name,
            "score": score,
        })
    return out


def _search_netease(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
) -> list[dict]:
    out: list[dict] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out
    url = (
        "https://music.163.com/api/search/get/web?"
        + urllib.parse.urlencode({"s": q, "type": "1", "limit": "10"})
    )
    headers = {"Referer": "https://music.163.com/"}
    try:
        data = _http_get_json(url, headers=headers, timeout=7.0)
    except Exception:
        return out

    songs = (data.get("result") or {}).get("songs") or []
    scored_albums: list[tuple[int, float, int, str, str, str]] = []
    seen_aid: set[int] = set()
    for s in songs:
        alb = s.get("album") or {}
        aid = int(alb.get("id") or 0)
        if aid <= 0 or aid in seen_aid:
            continue
        track = s.get("name") or ""
        artists = ", ".join(a.get("name") or "" for a in (s.get("artists") or []) if a.get("name"))
        album_name = alb.get("name") or ""
        res = _classify_and_score(
            track=track,
            artist=artists,
            album=album_name,
            want_titles=want_titles,
            want_singers=want_singers,
            kpop_expected=kpop_expected,
        )
        if res is None:
            continue
        tier, score = res
        seen_aid.add(aid)
        scored_albums.append((tier, score, aid, track, artists, album_name))

    scored_albums.sort(key=lambda x: (x[0], x[1]), reverse=True)
    for tier, score, aid, track, artists, album_name in scored_albums[:5]:
        try:
            detail = _http_get_json(f"https://music.163.com/api/v1/album/{aid}", headers=headers, timeout=6.0)
            pic = (detail.get("album") or {}).get("picUrl") or ""
            if pic:
                if pic.startswith("http://"):
                    pic = "https://" + pic[len("http://"):]
                out.append({
                    "url": pic,
                    "source": "网易云音乐",
                    "tier": tier,
                    "tier_label": TIER_LABELS[tier],
                    "track": track,
                    "artist": artists,
                    "album": album_name,
                    "score": score,
                })
        except Exception:
            continue
    return out


def _search_kugou(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
) -> list[dict]:
    """KuGou Music (1000x1000 studio covers, great for Chinese/Taiwanese/Korean/Japanese)."""
    out: list[dict] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out
    url = (
        "http://mobilecdn.kugou.com/api/v3/search/song?"
        + urllib.parse.urlencode({"format": "json", "keyword": q, "page": "1", "pagesize": "8"})
    )
    try:
        data = _http_get_json(url, timeout=7.0)
    except Exception:
        return out

    seen_aid: set[str] = set()
    matched: list[tuple[int, float, str, str, str, str]] = []
    for s in (data.get("data") or {}).get("info") or []:
        aid = str(s.get("album_id") or "").strip()
        if not aid or aid == "0" or aid in seen_aid:
            continue
        track = s.get("songname") or ""
        artist = s.get("singername") or ""
        album_name = s.get("album_name") or ""
        res = _classify_and_score(
            track=track,
            artist=artist,
            album=album_name,
            want_titles=want_titles,
            want_singers=want_singers,
            kpop_expected=kpop_expected,
        )
        if res is None:
            continue
        tier, score = res
        seen_aid.add(aid)
        matched.append((tier, score, aid, track, artist, album_name))

    matched.sort(key=lambda x: (x[0], x[1]), reverse=True)
    for tier, score, aid, track, artist, album_name in matched[:4]:
        try:
            info = _http_get_json(
                f"http://mobilecdn.kugou.com/api/v3/album/info?albumid={urllib.parse.quote(aid)}",
                timeout=6.0,
            )
            raw_img = (info.get("data") or {}).get("imgurl") or ""
            if raw_img:
                pic = raw_img.replace("{size}", "1000")
                out.append({
                    "url": pic,
                    "source": "酷狗音乐",
                    "tier": tier,
                    "tier_label": TIER_LABELS[tier],
                    "track": track,
                    "artist": artist,
                    "album": album_name,
                    "score": score,
                })
        except Exception:
            continue
    return out


def _search_deezer(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
    *,
    include_artist_portrait: bool = True,
) -> list[dict]:
    out: list[dict] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out
    url = "https://api.deezer.com/search?" + urllib.parse.urlencode({"q": q, "limit": "12"})
    try:
        data = _http_get_json(url, timeout=7.0)
    except Exception:
        return out

    seen_artist_pics: set[str] = set()
    for item in data.get("data") or []:
        alb = item.get("album") or {}
        art_obj = item.get("artist") or {}
        track = item.get("title") or ""
        artist = art_obj.get("name") or ""
        album_name = alb.get("title") or ""
        res = _classify_and_score(
            track=track,
            artist=artist,
            album=album_name,
            want_titles=want_titles,
            want_singers=want_singers,
            kpop_expected=kpop_expected,
        )
        if res is None:
            continue
        tier, score = res

        pic = alb.get("cover_xl") or alb.get("cover_big") or ""
        if pic:
            out.append({
                "url": pic,
                "source": "Deezer",
                "tier": tier,
                "tier_label": TIER_LABELS[tier],
                "track": track,
                "artist": artist,
                "album": album_name,
                "score": score,
            })

        if include_artist_portrait and want_singers:
            art_sim = _artist_match_score(artist, want_singers)
            art_pic = art_obj.get("picture_xl") or art_obj.get("picture_big") or ""
            if art_sim >= 0.90 and art_pic and art_pic not in seen_artist_pics:
                seen_artist_pics.add(art_pic)
                out.append({
                    "url": art_pic,
                    "source": "Deezer歌手写真",
                    "tier": TIER_ARTIST_OR_ALT,
                    "tier_label": "歌手写真",
                    "track": track,
                    "artist": artist,
                    "album": f"{artist} 官方写真",
                    "score": 0.92,
                })
    return out


def _search_melon(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
) -> list[dict]:
    """Melon (Korea's largest music platform: 1000x1000 official album & artist covers)."""
    out: list[dict] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out
    url = "https://www.melon.com/search/keyword/index.json?" + urllib.parse.urlencode({"query": q})
    try:
        data = _http_get_json(url, headers={"Referer": "https://www.melon.com/"}, timeout=7.0)
    except Exception:
        return out

    seen_urls: set[str] = set()
    for s in data.get("SONGCONTENTS") or []:
        raw_img = (s.get("ALBUMIMG") or "").strip()
        if not raw_img:
            continue
        track = s.get("SONGNAME") or ""
        artist = s.get("ARTISTNAME") or ""
        album = s.get("ALBUMNAME") or ""
        res = _classify_and_score(
            track=track,
            artist=artist,
            album=album,
            want_titles=want_titles,
            want_singers=want_singers,
            kpop_expected=kpop_expected,
        )
        if res is None:
            continue
        tier, score = res
        base = re.sub(r"/melon/resize/\d+.*$", "", raw_img)
        hd_url = f"{base}/melon/resize/1000"
        if hd_url in seen_urls:
            continue
        seen_urls.add(hd_url)
        out.append({
            "url": hd_url,
            "source": "Melon",
            "tier": tier,
            "tier_label": TIER_LABELS[tier],
            "track": track,
            "artist": artist,
            "album": album,
            "score": score + 0.02,
        })

    for a in data.get("ALBUMCONTENTS") or []:
        raw_img = (a.get("ALBUMIMG") or "").strip()
        if not raw_img:
            continue
        album = a.get("ALBUMNAME") or ""
        artist = a.get("ARTISTNAME") or ""
        res = _classify_and_score(
            track=album,
            artist=artist,
            album=album,
            want_titles=want_titles,
            want_singers=want_singers,
            kpop_expected=kpop_expected,
        )
        if res is None:
            continue
        tier, score = res
        base = re.sub(r"/melon/resize/\d+.*$", "", raw_img)
        hd_url = f"{base}/melon/resize/1000"
        if hd_url in seen_urls:
            continue
        seen_urls.add(hd_url)
        out.append({
            "url": hd_url,
            "source": "Melon",
            "tier": tier,
            "tier_label": TIER_LABELS[tier],
            "track": album,
            "artist": artist,
            "album": album,
            "score": score + 0.01,
        })

    for art in data.get("ARTISTCONTENTS") or []:
        raw_img = (art.get("ARATISTIMG") or art.get("ARTISTIMG") or "").strip()
        artist = art.get("ARTISTNAME") or ""
        if not raw_img or not want_singers:
            continue
        if _artist_match_score(artist, want_singers) < 0.90:
            continue
        base = re.sub(r"/melon/resize/\d+.*$", "", raw_img)
        hd_url = f"{base}/melon/resize/1000"
        if hd_url in seen_urls:
            continue
        seen_urls.add(hd_url)
        out.append({
            "url": hd_url,
            "source": "Melon歌手写真",
            "tier": TIER_ARTIST_OR_ALT,
            "tier_label": "歌手写真",
            "track": title,
            "artist": artist,
            "album": f"{artist} 官方写真",
            "score": 0.93,
        })
    return out


def _search_naver_vibe(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
) -> list[dict]:
    """Naver VIBE (Korea: uncompressed 1000px-3400px master studio covers & portraits)."""
    out: list[dict] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out
    url = "https://apis.naver.com/vibeWeb/musicapiweb/v4/searchall?" + urllib.parse.urlencode({"query": q})
    try:
        data = _http_get_json(
            url,
            headers={"Accept": "application/json", "Referer": "https://vibe.naver.com/"},
            timeout=7.0,
        )
    except Exception:
        return out

    result = (data.get("response") or {}).get("result") or {}
    seen_urls: set[str] = set()

    for tr in ((result.get("trackResult") or {}).get("tracks") or [])[:10]:
        alb = tr.get("album") or {}
        raw_img = (alb.get("imageUrl") or "").strip()
        if not raw_img:
            continue
        track = tr.get("trackTitle") or ""
        artists = ", ".join(a.get("artistName") or "" for a in (tr.get("artists") or []) if a.get("artistName"))
        album = alb.get("albumTitle") or ""
        res = _classify_and_score(
            track=track,
            artist=artists,
            album=album,
            want_titles=want_titles,
            want_singers=want_singers,
            kpop_expected=kpop_expected,
        )
        if res is None:
            continue
        tier, score = res
        # Strip ?type=r480Fll to obtain the full uncompressed studio master image!
        hd_url = raw_img.split("?", 1)[0]
        if hd_url in seen_urls:
            continue
        seen_urls.add(hd_url)
        out.append({
            "url": hd_url,
            "source": "Naver VIBE",
            "tier": tier,
            "tier_label": TIER_LABELS[tier],
            "track": track,
            "artist": artists,
            "album": album,
            "score": score + 0.03,
        })

    for alb in ((result.get("albumResult") or {}).get("albums") or [])[:6]:
        raw_img = (alb.get("imageUrl") or "").strip()
        if not raw_img:
            continue
        album = alb.get("albumTitle") or ""
        artists = ", ".join(a.get("artistName") or "" for a in (alb.get("artists") or []) if a.get("artistName"))
        res = _classify_and_score(
            track=album,
            artist=artists,
            album=album,
            want_titles=want_titles,
            want_singers=want_singers,
            kpop_expected=kpop_expected,
        )
        if res is None:
            continue
        tier, score = res
        hd_url = raw_img.split("?", 1)[0]
        if hd_url in seen_urls:
            continue
        seen_urls.add(hd_url)
        out.append({
            "url": hd_url,
            "source": "Naver VIBE",
            "tier": tier,
            "tier_label": TIER_LABELS[tier],
            "track": album,
            "artist": artists,
            "album": album,
            "score": score + 0.02,
        })

    for art in ((result.get("artistResult") or {}).get("artists") or [])[:3]:
        raw_img = (art.get("imageUrl") or "").strip()
        artist = art.get("artistName") or ""
        if not raw_img or not want_singers:
            continue
        if _artist_match_score(artist, want_singers) < 0.90:
            continue
        hd_url = raw_img.split("?", 1)[0]
        if hd_url in seen_urls:
            continue
        seen_urls.add(hd_url)
        out.append({
            "url": hd_url,
            "source": "VIBE歌手写真",
            "tier": TIER_ARTIST_OR_ALT,
            "tier_label": "歌手写真",
            "track": title,
            "artist": artist,
            "album": f"{artist} 官方写真",
            "score": 0.94,
        })
    return out


def _search_genie(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
) -> list[dict]:
    """Genie Music (Korea: 600x600 official Korean album covers)."""
    out: list[dict] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out
    url = "https://www.genie.co.kr/search/searchSong?" + urllib.parse.urlencode({"query": q})
    try:
        raw = _http_get_text(url, headers={"Referer": "https://www.genie.co.kr/"}, timeout=7.0)
    except Exception:
        return out

    seen_urls: set[str] = set()
    for row in re.findall(r'<tr class="list"[^>]*>.*?</tr>', raw, flags=re.S)[:10]:
        img_m = re.search(r'(//image\.genie\.co\.kr/Y/IMAGE/IMG_ALBUM/[^"\'\s<>]+?\.(?:JPG|jpg|png))', row)
        t_m = re.search(r'class="title ellipsis"[^>]*title="([^"]+)"', row)
        a_m = re.search(r'class="artist ellipsis"[^>]*>([^<]+)<', row)
        alb_m = re.search(r'class="albumtitle ellipsis"[^>]*>([^<]+)<', row)
        if not (img_m and t_m and a_m):
            continue
        track = html_mod.unescape(t_m.group(1)).strip()
        artist = html_mod.unescape(a_m.group(1)).strip()
        album = html_mod.unescape(alb_m.group(1)).strip() if alb_m else track
        res = _classify_and_score(
            track=track,
            artist=artist,
            album=album,
            want_titles=want_titles,
            want_singers=want_singers,
            kpop_expected=kpop_expected,
        )
        if res is None:
            continue
        tier, score = res
        hd_url = "https:" + re.sub(r"_\d+x\d+\.", "_600x600.", img_m.group(1))
        if hd_url in seen_urls:
            continue
        seen_urls.add(hd_url)
        out.append({
            "url": hd_url,
            "source": "Genie",
            "tier": tier,
            "tier_label": TIER_LABELS[tier],
            "track": track,
            "artist": artist,
            "album": album,
            "score": score,
        })
    return out


def _search_kuwo(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
) -> list[dict]:
    """KuWo Music (China: 500x500 official studio covers)."""
    out: list[dict] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out
    url = "http://search.kuwo.cn/r.s?" + urllib.parse.urlencode({
        "all": q, "ft": "music", "itemset": "web_2013", "client": "kt",
        "pn": "0", "rn": "8", "rformat": "json", "encoding": "utf8",
    })
    try:
        txt = _http_get_text(url, timeout=7.0)
        # KuWo occasionally returns single-quoted JSON keys/values
        data = json.loads(txt) if txt.lstrip().startswith('{"') else json.loads(txt.replace("'", '"'))
    except Exception:
        return out

    matched: list[tuple[int, float, str, str, str, str]] = []
    seen_rid: set[str] = set()
    for s in data.get("abslist") or []:
        rid = str(s.get("MUSICRID") or "").replace("MUSIC_", "").strip()
        if not rid or rid in seen_rid:
            continue
        track = html_mod.unescape(s.get("NAME") or "").strip()
        artist = html_mod.unescape(s.get("ARTIST") or "").strip()
        album = html_mod.unescape(s.get("ALBUM") or "").strip()
        res = _classify_and_score(
            track=track,
            artist=artist,
            album=album,
            want_titles=want_titles,
            want_singers=want_singers,
            kpop_expected=kpop_expected,
        )
        if res is None:
            continue
        tier, score = res
        seen_rid.add(rid)
        matched.append((tier, score, rid, track, artist, album))

    matched.sort(key=lambda x: (x[0], x[1]), reverse=True)
    for tier, score, rid, track, artist, album in matched[:3]:
        try:
            pic = _http_get_text(
                f"http://artistpicserver.kuwo.cn/pic.web?corp=kuwo&type=rid_pic&pictype=url&size=500&rid={rid}",
                timeout=6.0,
            ).strip()
            if pic.startswith(("http://", "https://")) and "nopic" not in pic.lower():
                out.append({
                    "url": pic,
                    "source": "酷我音乐",
                    "tier": tier,
                    "tier_label": TIER_LABELS[tier],
                    "track": track,
                    "artist": artist,
                    "album": album or track,
                    "score": score - 0.02,
                })
        except Exception:
            continue
    return out


def _search_genius(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
) -> list[dict]:
    """Genius (Global: 1000x1000 official song & album covers)."""
    out: list[dict] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out
    url = "https://genius.com/api/search/multi?" + urllib.parse.urlencode({"q": q, "per_page": "6"})
    try:
        data = _http_get_json(url, timeout=7.0)
    except Exception:
        return out

    seen_urls: set[str] = set()
    for sec in (data.get("response") or {}).get("sections") or []:
        if sec.get("type") not in ("song", "top_hit"):
            continue
        for h in sec.get("hits") or []:
            r = h.get("result") or {}
            track = r.get("title") or ""
            artist = r.get("artist_names") or (r.get("primary_artist") or {}).get("name") or ""
            res = _classify_and_score(
                track=track,
                artist=artist,
                album=track,
                want_titles=want_titles,
                want_singers=want_singers,
                kpop_expected=kpop_expected,
            )
            if res is None:
                continue
            tier, score = res
            for key_u in ("song_art_image_url", "header_image_url"):
                pic = (r.get(key_u) or "").strip()
                if not pic or not pic.startswith("http") or "default_cover" in pic.lower() or pic in seen_urls:
                    continue
                seen_urls.add(pic)
                out.append({
                    "url": pic,
                    "source": "Genius",
                    "tier": tier,
                    "tier_label": TIER_LABELS[tier],
                    "track": track,
                    "artist": artist,
                    "album": track,
                    "score": score,
                })
    return out


_YT_REJECT_WORDS = (
    "cover", "karaoke", "lyric", "lyrics", "reaction", "fancam", "mirror",
    "dance practice", "tutorial", "piano", "guitar", "slowed", "sped up",
    "8d audio", "nightcore", "remix", "instrumental", "live", "stage",
    "翻唱", "伴奏", "直拍", "练习室", "教学", "现场", "钢琴", "吉他", "歌词版",
)


def _search_ytmusic(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
) -> list[dict]:
    """YouTube Music (1200x1200 official studio songs/albums/artist portraits & MVs)."""
    out: list[dict] = []
    q = f"{title} {singer}".strip()
    if not q:
        return out
    payload = {
        "context": {
            "client": {
                "clientName": "WEB_REMIX",
                "clientVersion": "1.20240501.01.00",
                "hl": "en",
                "gl": "US",
            }
        },
        "query": q,
    }
    req = urllib.request.Request(
        "https://music.youtube.com/youtubei/v1/search?prettyPrint=false",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
            "Origin": "https://music.youtube.com",
            "Referer": "https://music.youtube.com/",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception:
        return out

    raw_items: list[tuple[str, list[str], str]] = []

    def _walk(obj):
        if isinstance(obj, dict):
            if "musicResponsiveListItemRenderer" in obj:
                r = obj["musicResponsiveListItemRenderer"]
                thumbs = (
                    ((r.get("thumbnail") or {}).get("musicThumbnailRenderer") or {})
                    .get("thumbnail", {})
                    .get("thumbnails")
                    or []
                )
                cols = []
                for fc in r.get("flexColumns") or []:
                    runs = (
                        ((fc.get("musicResponsiveListItemFlexColumnRenderer") or {}).get("text") or {})
                        .get("runs")
                        or []
                    )
                    cols.append("".join(x.get("text", "") for x in runs))
                if thumbs and cols:
                    raw_items.append(("item", cols, thumbs[-1].get("url") or ""))
            elif "musicCardShelfRenderer" in obj:
                r = obj["musicCardShelfRenderer"]
                thumbs = (
                    ((r.get("thumbnail") or {}).get("musicThumbnailRenderer") or {})
                    .get("thumbnail", {})
                    .get("thumbnails")
                    or []
                )
                t1 = "".join(x.get("text", "") for x in ((r.get("title") or {}).get("runs") or []))
                t2 = "".join(x.get("text", "") for x in ((r.get("subtitle") or {}).get("runs") or []))
                if thumbs and t1:
                    raw_items.append(("top", [t1, t2], thumbs[-1].get("url") or ""))
            for v in obj.values():
                _walk(v)
        elif isinstance(obj, list):
            for v in obj:
                _walk(v)

    _walk(data)

    seen_urls: set[str] = set()
    for _kind, cols, thumb_url in raw_items:
        if not thumb_url:
            continue
        col0 = (cols[0] if len(cols) > 0 else "").strip()
        col1 = (cols[1] if len(cols) > 1 else "").strip()
        parts = [p.strip() for p in col1.split("•") if p.strip()]
        kind_tag = parts[0].lower() if parts else ""

        # Upgrade thumbnail URL to 1200x1200 (googleusercontent) or 1280x720 (ytimg MV)
        if "googleusercontent.com" in thumb_url:
            hd_url = re.sub(r"=w\d+-h\d+[^\"']*$", "=w1200-h1200-l90-rj", thumb_url)
        elif "i.ytimg.com/vi/" in thumb_url:
            vid_m = re.search(r"i\.ytimg\.com/vi/([A-Za-z0-9_-]{11})/", thumb_url)
            if not vid_m:
                continue
            hd_url = f"https://i.ytimg.com/vi/{vid_m.group(1)}/maxresdefault.jpg"
        else:
            continue

        if hd_url in seen_urls:
            continue

        # Official Artist portrait
        if kind_tag == "artist":
            if want_singers and _artist_match_score(col0, want_singers) >= 0.90:
                seen_urls.add(hd_url)
                out.append({
                    "url": hd_url,
                    "source": "YouTube Music写真",
                    "tier": TIER_ARTIST_OR_ALT,
                    "tier_label": "歌手写真",
                    "track": title,
                    "artist": col0,
                    "album": f"{col0} 官方写真",
                    "score": 0.94,
                })
            continue

        # Official Songs / Albums / Singles / EPs / Videos
        if kind_tag in ("song", "album", "single", "ep", "video"):
            artist_str = parts[1] if len(parts) > 1 else ""
            # Skip fan video uploads (dance practice, sub español, audio reuploads)
            if kind_tag == "video":
                low_c = f"{col0} {artist_str}".lower()
                if any(bad in low_c for bad in _YT_REJECT_WORDS) or "sub " in low_c or "[audio]" in low_c:
                    continue
            album_str = parts[2] if (kind_tag == "song" and len(parts) > 2 and "play" not in parts[2].lower() and ":" not in parts[2]) else col0
            res = _classify_and_score(
                track=col0,
                artist=artist_str,
                album=album_str,
                want_titles=want_titles,
                want_singers=want_singers,
                kpop_expected=kpop_expected,
                is_mv=(kind_tag == "video"),
            )
            if res is None:
                continue
            tier, score = res
            seen_urls.add(hd_url)
            out.append({
                "url": hd_url,
                "source": "YouTube Music",
                "tier": tier,
                "tier_label": "官方MV" if kind_tag == "video" else TIER_LABELS[tier],
                "track": col0,
                "artist": artist_str,
                "album": album_str,
                "score": score + 0.02,
            })
    return out


def _search_youtube_mv(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
) -> list[dict]:
    """YouTube Official MV HD stills (1280x720 16:9 widescreen — fits TopStar2 hexagon!)."""
    out: list[dict] = []
    q = f"{title} {singer} official MV".strip()
    if not q:
        return out
    url = "https://www.youtube.com/results?" + urllib.parse.urlencode({"search_query": q})
    try:
        raw = _http_get_text(url, headers={"Accept-Language": "en-US,en;q=0.9"}, timeout=7.0)
    except Exception:
        return out

    norm_titles = [_norm_text(w) for w in want_titles if len(_norm_text(w)) >= 2]
    norm_singers = [_norm_text(w) for w in want_singers if len(_norm_text(w)) >= 2]
    seen_vid: set[str] = set()

    for vid, vtitle in re.findall(r'"videoId":"([A-Za-z0-9_-]{11})".{0,420}?"title":\{"runs":\[\{"text":"([^"]+)"', raw):
        if vid in seen_vid:
            continue
        seen_vid.add(vid)
        try:
            vt = json.loads(f'"{vtitle}"')
        except Exception:
            vt = vtitle
        low_vt = vt.lower()
        if any(bad in low_vt for bad in _YT_REJECT_WORDS):
            continue
        norm_vt = _norm_text(vt)
        has_t = any(nt in norm_vt for nt in norm_titles) if norm_titles else True
        has_s = any(ns in norm_vt for ns in norm_singers) if norm_singers else True
        if not (has_t and has_s):
            continue
        is_mv = bool(re.search(r"\b(?:m/v|mv|official\s+(?:music\s+)?video|music\s+video)\b|官方", low_vt))
        if not is_mv:
            continue
        out.append({
            "url": f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg",
            "source": "YouTube MV",
            "tier": TIER_SONG_SINGLE,
            "tier_label": "官方MV",
            "track": want_titles[0] if want_titles else title,
            "artist": want_singers[0] if want_singers else singer,
            "album": vt[:42],
            "score": 0.99,
        })
        if len(out) >= 3:
            break
    return out


def _search_musicbrainz(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
) -> list[dict]:
    """MusicBrainz + Cover Art Archive (1200px archival CD/single cover scans)."""
    out: list[dict] = []
    if not title.strip():
        return out
    t_esc = title.replace('"', "").strip()
    s_esc = singer.replace('"', "").strip()
    q = f'recording:"{t_esc}" AND artist:"{s_esc}"' if s_esc else f'recording:"{t_esc}"'
    url = "https://musicbrainz.org/ws/2/recording?" + urllib.parse.urlencode({
        "query": q, "fmt": "json", "limit": "6",
    })
    try:
        data = _http_get_json(
            url,
            headers={"User-Agent": "TopStarCoverTool/2.0 (https://localhost)"},
            timeout=7.0,
        )
    except Exception:
        return out

    seen_rel: set[str] = set()
    for rec in data.get("recordings") or []:
        track = rec.get("title") or ""
        ac = rec.get("artist-credit") or []
        artist = ", ".join((a.get("name") or (a.get("artist") or {}).get("name") or "") for a in ac if isinstance(a, dict))
        for rel in (rec.get("releases") or [])[:4]:
            rid = (rel.get("id") or "").strip()
            if not rid or rid in seen_rel:
                continue
            alb = rel.get("title") or ""
            res = _classify_and_score(
                track=track,
                artist=artist,
                album=alb,
                want_titles=want_titles,
                want_singers=want_singers,
                kpop_expected=kpop_expected,
            )
            if res is None:
                continue
            tier, score = res
            seen_rel.add(rid)
            out.append({
                "url": f"https://coverartarchive.org/release/{rid}/front-1200",
                "source": "MusicBrainz",
                "tier": tier,
                "tier_label": TIER_LABELS[tier],
                "track": track,
                "artist": artist,
                "album": alb,
                "score": score - 0.01,
            })
            if len(out) >= 4:
                return out
    return out


# ---- Stage 2: Search Engine HD Images (Bing Images) ------------------------

def _search_bing_images(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
    *,
    max_results: int = 24,
) -> list[dict]:
    """Search Bing Images (large filter) with language-aware album/MV queries."""
    t_main = _clean_title(title)
    s_main = (singer or "").strip()
    cjk = _has_cjk(t_main) or _has_cjk(s_main)
    kana = _has_kana(t_main) or _has_kana(s_main)

    # Pick language-appropriate search keywords (song + artist prioritized!)
    best_t = want_titles[0] if want_titles else t_main
    best_s = want_singers[0] if want_singers else s_main

    queries: list[str] = []
    if kana:
        queries.append(f"{best_t} {best_s} ジャケット".strip())
        queries.append(f"{best_t} {best_s} album cover".strip())
    elif kpop_expected:
        kr_t = next((t for t in want_titles if _has_hangul(t)), "")
        en_t = next((t for t in want_titles if not _has_hangul(t) and not _has_cjk(t)), best_t)
        if kr_t:
            queries.append(f"{kr_t} {best_s} 앨범 커버".strip())
        if en_t:
            queries.append(f"{en_t} {best_s} album cover mv".strip())
    elif cjk:
        queries.append(f"{best_t} {best_s} 专辑封面".strip())
        if best_s:
            queries.append(f"{best_t} {best_s} 封面 MV".strip())
    else:
        queries.append(f"{best_t} {best_s} album cover".strip())
        if best_s:
            queries.append(f"{best_t} {best_s} single cover official".strip())

    norm_titles = [_norm_text(w) for w in want_titles if len(_norm_text(w)) >= 2]
    norm_singers = [_norm_text(w) for w in want_singers if len(_norm_text(w)) >= 2]

    out: list[dict] = []
    seen_urls: set[str] = set()

    for q in queries[:2]:
        url = "https://www.bing.com/images/async?" + urllib.parse.urlencode({
            "q": q,
            "first": "1",
            "count": "25",
            "qft": "+filterui:imagesize-large",
        })
        try:
            raw = _http_get_text(
                url,
                headers={"Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,ja;q=0.7,ko;q=0.7"},
                timeout=8.0,
            )
        except Exception:
            continue

        for m in re.findall(r'm="(\{[^"]+?\})"', raw):
            try:
                obj = json.loads(html_mod.unescape(m))
            except Exception:
                continue
            murl = (obj.get("murl") or "").strip()
            if not murl or not murl.startswith(("http://", "https://")) or murl in seen_urls:
                continue
            low_url = murl.lower()
            if any(dom in low_url for dom in _WEB_REJECT_DOMAINS):
                continue
            if low_url.endswith((".gif", ".svg", ".ico")):
                continue

            page_title = (obj.get("t") or "").strip()
            low_pt = page_title.lower()
            if any(bad in low_pt for bad in _WEB_REJECT_TITLE_WORDS):
                continue

            norm_pt = _norm_text(page_title)
            has_t = any(nt in norm_pt for nt in norm_titles) if norm_titles else True
            has_s = any(ns in norm_pt for ns in norm_singers) if norm_singers else True
            # Require artist OR song relevance in page title (prefer both!)
            if norm_singers and not has_s and not has_t:
                continue
            if norm_singers and not has_s:
                # If artist isn't mentioned in title at all, only keep if trusted music CDN & title matches
                if not (has_t and any(d in low_url for d in _WEB_TRUSTED_MUSIC_DOMAINS)):
                    continue

            trusted = any(d in low_url for d in _WEB_TRUSTED_MUSIC_DOMAINS)
            score = 0.55
            if has_t:
                score += 0.18
            if has_s:
                score += 0.18
            if trusted:
                score += 0.08
            if any(k in low_pt for k in ("cover", "album", "single", "封面", "专辑", "ジャケット", "mv", "official")):
                score += 0.04

            seen_urls.add(murl)
            short_title = page_title[:42] if page_title else (best_t or title)
            out.append({
                "url": murl,
                "source": "Bing搜图",
                "tier": TIER_WEB_SEARCH,
                "tier_label": TIER_LABELS[TIER_WEB_SEARCH],
                "track": best_t or title,
                "artist": best_s or singer,
                "album": short_title,
                "score": score,
                "_trusted_web": trusted and has_t and has_s,
            })
            if len(out) >= max_results:
                break
        if len(out) >= max_results:
            break

    out.sort(key=lambda x: x["score"], reverse=True)
    return out


def _search_360_images(
    title: str,
    singer: str,
    want_titles: list[str],
    want_singers: list[str],
    kpop_expected: bool,
    *,
    max_results: int = 18,
) -> list[dict]:
    """360 Images (Chinese / HK-TW / K-Pop / J-Pop HD album art & promo photos)."""
    best_t = want_titles[0] if want_titles else _clean_title(title)
    best_s = want_singers[0] if want_singers else (singer or "").strip()
    orig_t = _clean_title(title)
    orig_s = (singer or "").strip()

    queries: list[str] = []
    if _has_cjk(orig_t) or _has_cjk(orig_s):
        queries.append(f"{orig_t} {orig_s} 专辑封面".strip())
    else:
        queries.append(f"{best_t} {best_s} 专辑封面".strip())
        if best_s:
            queries.append(f"{best_t} {best_s} 封面 MV".strip())

    norm_titles = [_norm_text(w) for w in want_titles if len(_norm_text(w)) >= 2]
    norm_singers = [_norm_text(w) for w in want_singers if len(_norm_text(w)) >= 2]

    out: list[dict] = []
    seen_urls: set[str] = set()
    for q in queries[:2]:
        url = "https://image.so.com/j?" + urllib.parse.urlencode({"q": q, "sn": "0", "pn": "24"})
        try:
            data = _http_get_json(url, headers={"Referer": "https://image.so.com/"}, timeout=7.0)
        except Exception:
            continue
        for item in data.get("list") or []:
            img_url = (item.get("img") or "").strip()
            if not img_url or not img_url.startswith(("http://", "https://")) or img_url in seen_urls:
                continue
            low_u = img_url.lower()
            if any(dom in low_u for dom in _WEB_REJECT_DOMAINS) or low_u.endswith((".gif", ".svg", ".ico")):
                continue
            try:
                w = int(item.get("width") or 0)
                h = int(item.get("height") or 0)
            except ValueError:
                w, h = 0, 0
            if w and h and min(w, h) < 420 and max(w, h) < 700:
                continue

            pt = html_mod.unescape(item.get("title") or "").strip()
            low_pt = pt.lower()
            if any(bad in low_pt for bad in _WEB_REJECT_TITLE_WORDS):
                continue
            norm_pt = _norm_text(pt)
            has_t = any(nt in norm_pt for nt in norm_titles) if norm_titles else True
            has_s = any(ns in norm_pt for ns in norm_singers) if norm_singers else True
            if norm_singers and not has_s:
                continue

            trusted = any(d in low_u for d in _WEB_TRUSTED_MUSIC_DOMAINS)
            score = 0.52 + (0.18 if has_t else 0.0) + (0.18 if has_s else 0.0) + (0.08 if trusted else 0.0)
            seen_urls.add(img_url)
            out.append({
                "url": img_url,
                "source": "360搜图",
                "tier": TIER_WEB_SEARCH,
                "tier_label": TIER_LABELS[TIER_WEB_SEARCH],
                "track": best_t or title,
                "artist": best_s or singer,
                "album": pt[:42] if pt else (best_t or title),
                "score": score,
                "_trusted_web": trusted and has_t and has_s,
            })
            if len(out) >= max_results:
                break
        if len(out) >= max_results:
            break

    out.sort(key=lambda x: x["score"], reverse=True)
    return out


# ---- Unified Orchestration -------------------------------------------------

def search_online_hd_covers(
    title: str,
    singer: str = "",
    *,
    limit: int | None = None,
    diverse: bool = False,
    include_web: bool = False,
    enabled_platforms: set[str] | None = None,
) -> list[dict]:
    """Search authoritative music platforms first, then web search engines.

    Priority strictly follows:
      1. 歌曲单曲 / 官方MV (权威音乐平台)
      2. 对应专辑 (权威音乐平台)
      3. 歌手写真 / 别版 (权威音乐平台)
      4. 歌手其他专辑 (同 verified artistId, diverse=True)
      5. 搜索引擎高清图 (Bing / 360 Images, include_web=True)
    Respects `enabled_platforms` (defaults to load_enabled_platforms() if None).
    When `limit=None`, returns ALL matched candidates (no cap).
    """
    active = load_enabled_platforms() if enabled_platforms is None else set(enabled_platforms)
    if not active:
        return []

    queries, want_titles, want_singers = _build_query_plan(title, singer)
    kpop_expected = _is_kpop_artist(singer, want_singers)

    cjk = _has_cjk(title) or _has_cjk(singer)
    kana = _has_kana(title) or _has_kana(singer)
    if kana:
        countries = ("JP", "US")
    elif cjk and not kpop_expected:
        countries = ("TW", "CN", "US")
    else:
        countries = ("US", "TW")

    q0_t, q0_s = queries[0]
    q1 = queries[1] if len(queries) > 1 else None

    candidates: list[dict] = []
    verified_artists: list[tuple[int, str]] = []

    def _tag(pid: str, items: list[dict]) -> list[dict]:
        for it in items:
            it["platform"] = pid
        return items

    def _run_itunes():
        res_all: list[dict] = []
        v_all: list[tuple[int, str]] = []
        for tv, sv in queries[:2]:
            got, va = _search_itunes_songs(tv, sv, want_titles, want_singers, countries, kpop_expected)
            res_all.extend(got)
            for pair in va:
                if pair not in v_all:
                    v_all.append(pair)
            if not diverse and any(c["tier"] >= TIER_SONG_SINGLE and c["score"] >= 0.88 for c in res_all):
                break
        if diverse:
            res_all.extend(_search_itunes_mv(q0_t, q0_s, want_titles, want_singers, countries, kpop_expected))
            if v_all:
                res_all.extend(_lookup_itunes_verified_artist_albums(v_all, want_titles, want_singers, kpop_expected))
        return _tag("itunes", res_all), v_all

    def _run_qq():
        res = _search_qqmusic(q0_t, q0_s, want_titles, want_singers, kpop_expected)
        if q1 and (diverse or not res):
            res.extend(_search_qqmusic(q1[0], q1[1], want_titles, want_singers, kpop_expected))
        return _tag("qq", res)

    def _run_netease():
        res = _search_netease(q0_t, q0_s, want_titles, want_singers, kpop_expected)
        if q1 and (diverse or not res):
            res.extend(_search_netease(q1[0], q1[1], want_titles, want_singers, kpop_expected))
        return _tag("netease", res)

    def _run_kugou():
        res = _search_kugou(q0_t, q0_s, want_titles, want_singers, kpop_expected)
        if q1 and (diverse or not res):
            res.extend(_search_kugou(q1[0], q1[1], want_titles, want_singers, kpop_expected))
        return _tag("kugou", res)

    def _run_deezer():
        res = _search_deezer(q0_t, q0_s, want_titles, want_singers, kpop_expected, include_artist_portrait=True)
        if q1 and diverse and not res:
            res.extend(_search_deezer(q1[0], q1[1], want_titles, want_singers, kpop_expected, include_artist_portrait=True))
        return _tag("deezer", res)

    def _run_melon():
        res = _search_melon(q0_t, q0_s, want_titles, want_singers, kpop_expected)
        if q1 and (diverse or not res):
            res.extend(_search_melon(q1[0], q1[1], want_titles, want_singers, kpop_expected))
        return _tag("melon", res)

    def _run_vibe():
        res = _search_naver_vibe(q0_t, q0_s, want_titles, want_singers, kpop_expected)
        if q1 and (diverse or not res):
            res.extend(_search_naver_vibe(q1[0], q1[1], want_titles, want_singers, kpop_expected))
        return _tag("vibe", res)

    def _run_genie():
        return _tag("genie", _search_genie(q0_t, q0_s, want_titles, want_singers, kpop_expected))

    def _run_kuwo():
        return _tag("kuwo", _search_kuwo(q0_t, q0_s, want_titles, want_singers, kpop_expected))

    def _run_genius():
        return _tag("genius", _search_genius(q0_t, q0_s, want_titles, want_singers, kpop_expected))

    def _run_ytmusic():
        res = _search_ytmusic(q0_t, q0_s, want_titles, want_singers, kpop_expected)
        if q1 and (diverse or not res):
            res.extend(_search_ytmusic(q1[0], q1[1], want_titles, want_singers, kpop_expected))
        return _tag("ytmusic", res)

    def _run_youtube():
        return _tag("youtube", _search_youtube_mv(q0_t, q0_s, want_titles, want_singers))

    def _run_mb():
        return _tag("musicbrainz", _search_musicbrainz(q0_t, q0_s, want_titles, want_singers, kpop_expected))

    def _run_bing():
        return _tag("bing", _search_bing_images(title, singer, want_titles, want_singers, kpop_expected, max_results=28))

    def _run_360():
        return _tag("so360", _search_360_images(title, singer, want_titles, want_singers, kpop_expected, max_results=18))

    # Run all enabled authoritative music platforms + search engines concurrently!
    with ThreadPoolExecutor(max_workers=14) as pool:
        f_it = pool.submit(_run_itunes) if "itunes" in active else None
        f_ytm = pool.submit(_run_ytmusic) if "ytmusic" in active else None
        f_qq = pool.submit(_run_qq) if "qq" in active else None
        f_ne = pool.submit(_run_netease) if "netease" in active else None
        f_kg = pool.submit(_run_kugou) if "kugou" in active else None
        f_dz = pool.submit(_run_deezer) if "deezer" in active else None
        f_ml = pool.submit(_run_melon) if ("melon" in active and (diverse or kpop_expected)) else None
        f_vb = pool.submit(_run_vibe) if ("vibe" in active and (diverse or kpop_expected)) else None
        f_gn = pool.submit(_run_genie) if ("genie" in active and (diverse or kpop_expected)) else None
        f_kw = pool.submit(_run_kuwo) if ("kuwo" in active and (diverse or cjk)) else None
        f_gs = pool.submit(_run_genius) if ("genius" in active and (diverse or not cjk)) else None
        f_yt = pool.submit(_run_youtube) if ("youtube" in active and diverse) else None
        f_mb = pool.submit(_run_mb) if ("musicbrainz" in active and diverse) else None
        f_bg = pool.submit(_run_bing) if ("bing" in active and include_web) else None
        f_360 = pool.submit(_run_360) if ("so360" in active and include_web) else None

        if f_it is not None:
            try:
                it_res, v_arts = f_it.result()
                candidates.extend(it_res)
                verified_artists.extend(v_arts)
            except Exception:
                pass
        for fut in (f_ytm, f_qq, f_ne, f_kg, f_dz, f_ml, f_vb, f_gn, f_kw, f_gs, f_yt, f_mb, f_bg, f_360):
            if fut is None:
                continue
            try:
                candidates.extend(fut.result())
            except Exception:
                pass

    # If auto-mode found zero authoritative music-platform hits, try enabled fallback platforms
    if not diverse and not include_web and not candidates:
        if "musicbrainz" in active:
            try:
                candidates.extend(_run_mb())
            except Exception:
                pass
        if not candidates and "youtube" in active:
            try:
                candidates.extend(_run_youtube())
            except Exception:
                pass
        if not candidates and "bing" in active:
            try:
                web_hits = _tag("bing", _search_bing_images(title, singer, want_titles, want_singers, kpop_expected, max_results=8))
                candidates.extend([w for w in web_hits if w.get("_trusted_web")])
            except Exception:
                pass
        if not candidates and "so360" in active:
            try:
                web_hits = _tag("so360", _search_360_images(title, singer, want_titles, want_singers, kpop_expected, max_results=8))
                candidates.extend([w for w in web_hits if w.get("_trusted_web")])
            except Exception:
                pass

    by_url: dict[str, dict] = {}
    for c in candidates:
        url = c["url"]
        prev = by_url.get(url)
        if prev is None or (c["tier"], c["score"]) > (prev["tier"], prev["score"]):
            by_url[url] = c

    ranked = sorted(by_url.values(), key=lambda x: (x["tier"], x["score"]), reverse=True)
    return ranked if limit is None else ranked[:limit]


def image_visual_signature(img_path: Path):
    """Return a compact 16x16 RGB visual signature array for duplicate detection."""
    import numpy as np
    from PIL import Image

    with Image.open(img_path) as im:
        thumb = im.convert("RGB").resize((16, 16), Image.BILINEAR)
        return np.asarray(thumb, dtype=np.float32)


def is_visually_similar(sig_a, sig_b) -> bool:
    """True when two downloaded covers are visually the same artwork."""
    import numpy as np

    if sig_a is None or sig_b is None:
        return False
    mad = float(np.abs(sig_a - sig_b).mean())
    if mad < 13.0:
        return True
    va = sig_a.reshape(-1) - float(sig_a.mean())
    vb = sig_b.reshape(-1) - float(sig_b.mean())
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom < 1e-5:
        return mad < 20.0
    corr = float(np.dot(va, vb) / denom)
    return corr > 0.965 and mad < 28.0


def _safe_cache_stem(key: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", key.strip())[:64].strip("_") or "cover"
    digest = hashlib.sha1(key.encode("utf-8", errors="ignore")).hexdigest()[:10]
    return f"{clean}_{digest}"


def download_hd_cover(
    url: str,
    cache_key: str,
    *,
    min_dim: int = 450,
    timeout: float = 8.0,
) -> tuple[Path, tuple[int, int]] | None:
    """Download an artwork URL into cover_hd_cache and validate resolution."""
    from PIL import Image

    HD_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    stem = _safe_cache_stem(f"{cache_key}|{url}")
    for ext in (".jpg", ".png", ".webp"):
        existing = HD_CACHE_DIR / f"{stem}{ext}"
        if existing.is_file() and existing.stat().st_size > 4096:
            try:
                with Image.open(existing) as im:
                    sz = im.size
                if min(sz) >= min_dim or max(sz) >= 750:
                    return existing, sz
            except Exception:
                pass

    headers = {"User-Agent": USER_AGENT}
    if "126.net" in url or "163.com" in url:
        headers["Referer"] = "https://music.163.com/"
    elif "gtimg.cn" in url or "qq.com" in url:
        headers["Referer"] = "https://y.qq.com/"
    elif "kugou.com" in url:
        headers["Referer"] = "https://www.kugou.com/"
    elif "melon.co.kr" in url:
        headers["Referer"] = "https://www.melon.com/"
    elif "genie.co.kr" in url:
        headers["Referer"] = "https://www.genie.co.kr/"
    elif "pstatic.net" in url:
        headers["Referer"] = "https://vibe.naver.com/"
    elif "kuwo.cn" in url:
        headers["Referer"] = "http://www.kuwo.cn/"

    urls_to_try = [url]
    if url.endswith("/maxresdefault.jpg") and "i.ytimg.com/vi/" in url:
        urls_to_try.append(url[:-len("/maxresdefault.jpg")] + "/sddefault.jpg")

    raw = None
    sz = (0, 0)
    fmt = "JPEG"
    for try_url in urls_to_try:
        req = urllib.request.Request(try_url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
            with Image.open(BytesIO(raw)) as im:
                im.load()
                sz = im.size
                fmt = (im.format or "JPEG").upper()
            break
        except Exception:
            raw = None
            continue
    if raw is None:
        return None

    w, h = sz
    if min(w, h) < min_dim and max(w, h) < 750:
        return None
    # Skip extreme skinny banner ads / weird strips from web search
    aspect = max(w, h) / max(min(w, h), 1)
    if aspect > 4.8:
        return None

    ext = ".png" if fmt == "PNG" else ".webp" if fmt == "WEBP" else ".jpg"
    out = HD_CACHE_DIR / f"{stem}{ext}"
    out.write_bytes(raw)
    return out, sz


def fetch_unique_online_covers(
    sid: str,
    title: str,
    singer: str = "",
    *,
    max_unique: int | None = None,
    min_dim: int = 450,
    include_web: bool = True,
    enabled_platforms: set[str] | None = None,
) -> list[dict]:
    """Search enabled music platforms + search engines, download in parallel, and deduplicate.

    When `max_unique=None`, returns EVERY unique valid HD cover found (no cap).
    """
    raw_cands = search_online_hd_covers(
        title,
        singer,
        limit=None,
        diverse=True,
        include_web=include_web,
        enabled_platforms=enabled_platforms,
    )
    if not raw_cands:
        return []

    def _dl(cand: dict):
        got = download_hd_cover(cand["url"], f"{sid}_{cand['source']}", min_dim=min_dim, timeout=7.0)
        if got is None:
            return None
        img_path, (w, h) = got
        try:
            sig = image_visual_signature(img_path)
        except Exception:
            return None
        enriched = dict(cand)
        enriched["_path"] = img_path
        enriched["_size"] = (w, h)
        enriched["_sig"] = sig
        return enriched

    with ThreadPoolExecutor(max_workers=14) as pool:
        results = list(pool.map(_dl, raw_cands))

    unique_items: list[dict] = []
    seen_sigs: list = []
    for item in results:
        if item is None:
            continue
        dup_idx = -1
        for i_prev, prev_sig in enumerate(seen_sigs):
            if is_visually_similar(item["_sig"], prev_sig):
                dup_idx = i_prev
                break
        if dup_idx >= 0:
            # If a duplicate has the same (or better) tier and clearly higher resolution
            # (e.g. iTunes 1200x1200 vs Naver VIBE 480x480), upgrade the stored entry in-place!
            prev = unique_items[dup_idx]
            pw, ph = prev["_size"]
            nw, nh = item["_size"]
            if item["tier"] >= prev["tier"] and min(nw, nh) > min(pw, ph) * 1.15:
                upgraded = dict(prev)
                upgraded["_path"] = item["_path"]
                upgraded["_size"] = item["_size"]
                upgraded["_sig"] = item["_sig"]
                upgraded["url"] = item["url"]
                upgraded["source"] = item["source"]
                upgraded["platform"] = item.get("platform", prev.get("platform", ""))
                unique_items[dup_idx] = upgraded
                seen_sigs[dup_idx] = item["_sig"]
            continue
        seen_sigs.append(item["_sig"])
        unique_items.append(item)
        if max_unique is not None and len(unique_items) >= max_unique:
            break
    return unique_items


def cached_online_cover_path(sid: str) -> tuple[Path, dict] | None:
    """Return previously selected/fetched HD cover for song ID if valid & current version."""
    meta_path = HD_CACHE_DIR / f"song_{_safe_cache_stem(sid.lower())}.json"
    if not meta_path.is_file():
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if int(meta.get("v", 1)) < CACHE_VERSION:
            return None
        img_path = Path(meta["path"])
        if img_path.is_file():
            return img_path, meta
    except Exception:
        pass
    return None


def save_online_cover_choice(sid: str, img_path: Path, meta: dict) -> None:
    HD_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    meta_path = HD_CACHE_DIR / f"song_{_safe_cache_stem(sid.lower())}.json"
    payload = dict(meta)
    payload["v"] = CACHE_VERSION
    payload["path"] = str(img_path.resolve())
    meta_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def save_cover_preset(
    sid: str,
    *,
    title: str,
    singer: str,
    offset_x: float,
    offset_y: float,
    zoom: float,
    ambient_fill: bool,
    eyecatch_path: Path | None,
    png_bytes: bytes | None = None,
) -> Path | None:
    """Persist user's Cover Studio tweaks & rendered cover PNG for reuse/conversion."""
    PRESET_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    stem = _safe_cache_stem(sid.lower())
    png_path: Path | None = None
    if png_bytes:
        png_path = PRESET_CACHE_DIR / f"{stem}_cover.png"
        png_path.write_bytes(png_bytes)

    eye_str = ""
    if eyecatch_path is not None:
        eye_p = Path(eyecatch_path)
        if eye_p.is_file():
            eye_str = str(eye_p.resolve())

    payload = {
        "v": PRESET_VERSION,
        "sid": sid,
        "title": str(title or ""),
        "singer": str(singer or ""),
        "offset_x": float(offset_x),
        "offset_y": float(offset_y),
        "zoom": float(zoom),
        "ambient_fill": bool(ambient_fill),
        "eyecatch_path": eye_str,
        "cover_png": str(png_path.resolve()) if png_path is not None else "",
    }
    meta_path = PRESET_CACHE_DIR / f"{stem}.json"
    meta_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return png_path


def load_cover_preset(sid: str) -> dict | None:
    """Load saved Cover Studio preset for song ID if present."""
    meta_path = PRESET_CACHE_DIR / f"{_safe_cache_stem(sid.lower())}.json"
    if not meta_path.is_file():
        return None
    try:
        raw = json.loads(meta_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or int(raw.get("v", 0)) < PRESET_VERSION:
            return None
        eye_raw = str(raw.get("eyecatch_path") or "").strip()
        eye_p = Path(eye_raw) if eye_raw else None
        if eye_p is not None and not eye_p.is_file():
            eye_p = None

        png_raw = str(raw.get("cover_png") or "").strip()
        png_p = Path(png_raw) if png_raw else None
        if png_p is not None and not png_p.is_file():
            png_p = None

        if eye_p is None and png_p is None:
            return None
        return {
            "sid": str(raw.get("sid") or sid),
            "title": str(raw.get("title") or ""),
            "singer": str(raw.get("singer") or ""),
            "offset_x": float(raw.get("offset_x", 0.0)),
            "offset_y": float(raw.get("offset_y", 0.0)),
            "zoom": float(raw.get("zoom", 1.0)),
            "ambient_fill": bool(raw.get("ambient_fill", True)),
            "eyecatch_path": eye_p,
            "cover_png_path": png_p,
        }
    except Exception:
        return None


# ---- 4x Upscaling ----------------------------------------------------------

def _find_realesrgan_exe() -> Path | None:
    candidates = [
        TOOL_ROOT / "程序" / "realesrgan" / "realesrgan-ncnn-vulkan.exe",
        TOOL_ROOT / "程序" / "realesrgan-ncnn-vulkan.exe",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    found = shutil.which("realesrgan-ncnn-vulkan")
    return Path(found) if found else None


def upscale_engine_name(lang: str = "zh") -> str:
    if _find_realesrgan_exe() is not None:
        return "Real-ESRGAN AI 4x"
    return "4x Built-in Upscaler" if lang == "en" else "4倍高清超分(内置)"


def _upscale_4x_realesrgan(src_path: Path, dst_path: Path, exe: Path) -> bool:
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(exe),
        "-i", str(src_path),
        "-o", str(dst_path),
        "-s", "4",
        "-n", "realesrgan-x4plus",
        "-f", "png",
    ]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(exe.parent),
            capture_output=True,
            timeout=60,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return proc.returncode == 0 and dst_path.is_file() and dst_path.stat().st_size > 1024
    except Exception:
        return False


def upscale_4x_image(pil_img, *, scale: int = 4, max_side: int = 5120):
    """Upscale a PIL Image by 4x with denoise, progressive Lanczos4, and clarity polish."""
    import numpy as np
    from PIL import Image, ImageFilter

    rgb_img = pil_img.convert("RGB")
    w, h = rgb_img.size
    target_w = min(max_side, max(w, int(round(w * scale))))
    target_h = min(max_side, max(h, int(round(h * scale))))
    eff_scale = min(target_w / max(w, 1), target_h / max(h, 1))
    target_w = max(1, int(round(w * eff_scale)))
    target_h = max(1, int(round(h * eff_scale)))

    try:
        import cv2
    except Exception:
        cv2 = None

    if cv2 is not None:
        bgr = cv2.cvtColor(np.array(rgb_img), cv2.COLOR_RGB2BGR)
        bgr = cv2.bilateralFilter(bgr, d=5, sigmaColor=20, sigmaSpace=20)

        if eff_scale > 2.2:
            mid_w = max(1, int(round(w * (eff_scale ** 0.5))))
            mid_h = max(1, int(round(h * (eff_scale ** 0.5))))
            mid = cv2.resize(bgr, (mid_w, mid_h), interpolation=cv2.INTER_LANCZOS4)
            blur_m = cv2.GaussianBlur(mid, (0, 0), sigmaX=1.0)
            mid = cv2.addWeighted(mid, 1.28, blur_m, -0.28, 0)
            up = cv2.resize(mid, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)
        else:
            up = cv2.resize(bgr, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)

        lab = cv2.cvtColor(up, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        l_std = float(l_ch.std())
        blend = 0.28 if l_std < 52.0 else 0.14
        clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
        l_eq = clahe.apply(l_ch)
        l_out = cv2.addWeighted(l_ch, 1.0 - blend, l_eq, blend, 0)
        up = cv2.cvtColor(cv2.merge([l_out, a_ch, b_ch]), cv2.COLOR_LAB2BGR)

        blur_f = cv2.GaussianBlur(up, (0, 0), sigmaX=1.35)
        up = cv2.addWeighted(up, 1.38, blur_f, -0.38, 0)

        out_rgb = cv2.cvtColor(up, cv2.COLOR_BGR2RGB)
        return Image.fromarray(out_rgb, "RGB")

    mid_w, mid_h = max(1, round(w * (eff_scale ** 0.5))), max(1, round(h * (eff_scale ** 0.5)))
    im = rgb_img.resize((mid_w, mid_h), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=110, threshold=2))
    im = im.resize((target_w, target_h), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.3, percent=125, threshold=2))
    return im


def upscale_4x_file(src_path: Path, *, force: bool = False) -> tuple[Path, str]:
    """Upscale a local image file 4x and cache it under cover_hd_cache/upscaled_4x."""
    from PIL import Image

    src_path = Path(src_path).resolve()
    stat = src_path.stat()
    exe = _find_realesrgan_exe()
    engine_tag = "realesrgan4x" if exe is not None else "cv4x"
    key = f"{src_path}|{stat.st_size}|{stat.st_mtime_ns}|{engine_tag}"
    out_path = UPSCALE_CACHE_DIR / f"{_safe_cache_stem(key)}.png"

    if not force and out_path.is_file() and out_path.stat().st_size > 4096:
        return out_path, ("Real-ESRGAN AI 4x" if exe is not None else "4x超清放大")

    UPSCALE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if exe is not None:
        with tempfile.TemporaryDirectory() as td:
            tmp_in = Path(td) / "in.png"
            tmp_out = Path(td) / "out.png"
            with Image.open(src_path) as im:
                im.convert("RGB").save(tmp_in, format="PNG")
            if _upscale_4x_realesrgan(tmp_in, tmp_out, exe):
                shutil.copy2(tmp_out, out_path)
                return out_path, "Real-ESRGAN AI 4x"

    with Image.open(src_path) as im:
        up = upscale_4x_image(im, scale=4)
    up.save(out_path, format="PNG")
    return out_path, "4x超清放大"


def resolve_hd_cover(
    sid: str,
    title: str,
    singer: str,
    local_eyecatch: Path | None,
    *,
    use_online: bool = True,
    upscale_fallback: bool = True,
    enabled_platforms: set[str] | None = None,
) -> tuple[Path | None, str]:
    """Resolve the highest-quality verified artwork for batch cover generation.

    Queries enabled authoritative music platforms first, then trusted search-engine
    music covers, and falls back to 4x-upscaled local eyecatch when none is found.
    """
    from PIL import Image

    if use_online:
        active = load_enabled_platforms() if enabled_platforms is None else set(enabled_platforms)
        cached = cached_online_cover_path(sid)
        if cached is not None:
            path, meta = cached
            cached_pid = meta.get("platform")
            if not cached_pid or cached_pid in active:
                sz_txt = meta.get("size", "")
                src_txt = meta.get("source", "在线高清")
                t_lbl = meta.get("tier_label", "")
                tag = f"[{t_lbl}] " if t_lbl else ""
                return path, f"{tag}{src_txt} {sz_txt}".strip()

        cands = search_online_hd_covers(
            title,
            singer,
            limit=12,
            diverse=False,
            include_web=False,
            enabled_platforms=active,
        )
        for cand in cands:
            if cand["tier"] < TIER_ARTIST_OR_ALT and not cand.get("_trusted_web"):
                continue
            got = download_hd_cover(cand["url"], f"{sid}_{cand['source']}", min_dim=450)
            if got is not None:
                img_path, (w, h) = got
                meta = {
                    "platform": cand.get("platform", ""),
                    "source": cand["source"],
                    "tier_label": cand.get("tier_label", ""),
                    "track": cand["track"],
                    "artist": cand["artist"],
                    "album": cand["album"],
                    "url": cand["url"],
                    "size": f"{w}x{h}",
                }
                save_online_cover_choice(sid, img_path, meta)
                t_lbl = cand.get("tier_label", "")
                tag = f"[{t_lbl}] " if t_lbl else ""
                return img_path, f"{tag}{cand['source']} {w}x{h}"

    if local_eyecatch is not None and local_eyecatch.is_file():
        if upscale_fallback:
            up_path, engine = upscale_4x_file(local_eyecatch)
            try:
                with Image.open(up_path) as im:
                    w, h = im.size
                return up_path, f"本地底图 {engine} {w}x{h}"
            except Exception:
                return up_path, f"本地底图 {engine}"
        return local_eyecatch, "本地原底图"

    return None, "无底图"
