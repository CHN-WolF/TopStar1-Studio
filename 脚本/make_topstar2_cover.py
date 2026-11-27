"""Compose a TopStar2 540x116 song_info cover from an HD artwork/eyecatch + text.

HD Supersampled Pipeline (4x internal 2160x464 -> Lanczos downscale to 540x116):
  - Native TopStar2 translucent dark glass left panel (RGBA [0, 0, 0, 191])
    with intact metallic double-line outer frame and crisp 2px black hexagon bevel.
  - 4x supersampled crisp pure-white (#FFFFFF) neon title & singer typography
    with tight vivid magenta-purple outer glow (matching native TopStar2 covers).
  - Right symmetric hexagonal portrait window:
      y in [10, 105], y_mid = 57.5
      x in [329 + |y - 57.5|, 526 - |y - 57.5|]
    with smooth anti-aliased edges and optional ambient blurred-background fill
    so zooming out to show all group members never leaves harsh black bars.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path

# Native TopStar2 symmetric hexagon portrait window geometry (measured from native covers)
BASE_W = 540
BASE_H = 116
HEX_Y0 = 10.0
HEX_Y1 = 105.0
HEX_YMID = 57.5
HEX_X_LEFT_TIP = 329.0
HEX_X_RIGHT_TIP = 526.0
HEX_W = HEX_X_RIGHT_TIP - HEX_X_LEFT_TIP + 1.0  # 198 px
HEX_H = HEX_Y1 - HEX_Y0 + 1.0                    # 96 px

TITLE_XY = (62, 14)
SINGER_Y = 67
GLASS_ALPHA = 191  # Exact alpha of native TopStar2 left panel [0, 0, 0, 191]


def _font_path() -> str:
    windir = Path(r"C:\Windows\Fonts")
    candidates = (
        "Noto Sans SC Bold (TrueType).otf",
        "msyhbd.ttc",
        "msjhbd.ttc",
        "Dengb.ttf",
        "msyh.ttc",
        "msjh.ttc",
        "simhei.ttf",
    )
    for name in candidates:
        path = windir / name
        if path.is_file():
            return str(path)
    raise FileNotFoundError("no Chinese font in C:\\Windows\\Fonts")


def _load_rgba(src: Path | bytes | bytearray):
    from PIL import Image

    if isinstance(src, (bytes, bytearray)):
        return Image.open(BytesIO(src)).convert("RGBA")
    return Image.open(src).convert("RGBA")


def _build_masks(ref, ss: int):
    """Build anti-aliased masks at supersample scale `ss` (1, 2, or 4)."""
    import numpy as np

    h, w = ref.shape[:2]
    alpha = ref[..., 3]
    luma = (
        0.2126 * ref[..., 0].astype(np.float32)
        + 0.7152 * ref[..., 1].astype(np.float32)
        + 0.0722 * ref[..., 2].astype(np.float32)
    )
    solid = alpha >= 165
    soft_edge = (alpha > 0) & (alpha < 165)

    # Bright metallic pixels hugging the outer silhouette = the double white/silver stroke.
    near = soft_edge | (alpha == 0)
    steps = max(4, 5 * ss)
    for _ in range(steps):
        grown = near.copy()
        for dy, dx in (
            (0, 1), (0, -1), (1, 0), (-1, 0),
            (1, 1), (1, -1), (-1, 1), (-1, -1),
        ):
            grown |= np.roll(near, (dy, dx), (0, 1))
        near = grown
    stroke = solid & near & (luma >= 26)
    frame = soft_edge | stroke
    interior = solid & ~stroke

    # Coordinates mapped cleanly back to 1x pixel space [0..540) x [0..116)
    yy = (np.arange(h, dtype=np.float32) + 0.5) / ss - 0.5
    xx = (np.arange(w, dtype=np.float32) + 0.5) / ss - 0.5
    yy = yy[:, None].repeat(w, axis=1)
    xx = xx[None, :].repeat(h, axis=0)

    # Signed distance inside the native symmetric hexagon (>0 inside, <0 outside)
    dy_mid = np.abs(yy - HEX_YMID)
    d_top = yy - HEX_Y0
    d_bot = HEX_Y1 - yy
    d_left = (xx - (HEX_X_LEFT_TIP + dy_mid)) * 0.70710678
    d_right = ((HEX_X_RIGHT_TIP - dy_mid) - xx) * 0.70710678
    signed_dist = np.minimum(np.minimum(d_top, d_bot), np.minimum(d_left, d_right))

    # Smooth 1px anti-aliased alpha strictly inside the interior
    hex_alpha = np.clip(signed_dist * ss + 0.5, 0.0, 1.0) * interior.astype(np.float32)
    portrait = hex_alpha > 0.005

    # Native 2px opaque black divider bevel hugging the hexagon's left/top/bottom edges
    bevel = interior & (signed_dist <= 0.15) & (signed_dist >= -2.1) & (xx >= HEX_X_LEFT_TIP - 4.0)

    # Text stays strictly inside the left translucent panel with 7px clearance from bevel
    left_of_hex = xx <= (HEX_X_LEFT_TIP + dy_mid - 7.0)
    text_mask = interior & (xx >= 46.0) & left_of_hex
    return solid, interior, frame, bevel, portrait, hex_alpha, text_mask


def _compute_saliency(eye_img):
    """Compute visual saliency map (faces/skin + edges + foreground contrast)."""
    import numpy as np

    ew, eh = eye_img.size
    work_h = min(eh, 140)
    work_w = max(8, round(ew * (work_h / max(eh, 1))))
    small = np.asarray(eye_img.resize((work_w, work_h)), dtype=np.float32)
    r, g, b = small[..., 0], small[..., 1], small[..., 2]

    # 1. Edge / contour energy
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    gx = np.zeros_like(luma)
    gy = np.zeros_like(luma)
    gx[:, 1:-1] = np.abs(luma[:, 2:] - luma[:, :-2])
    gy[1:-1, :] = np.abs(luma[2:, :] - luma[:-2, :])
    edge = np.hypot(gx, gy)
    edge_norm = np.clip(edge / (np.percentile(edge, 96) + 1e-5), 0.0, 1.0)

    # 2. Foreground contrast relative to cleaner side strip(s)
    strip = max(2, work_w // 20)
    left_strip = small[:, :strip, :].reshape(-1, 3)
    right_strip = small[:, -strip:, :].reshape(-1, 3)
    var_l = float(left_strip.std())
    var_r = float(right_strip.std())
    bg_l = np.median(left_strip, axis=0)
    bg_r = np.median(right_strip, axis=0)
    dist_l = np.linalg.norm(small - bg_l[None, None, :], axis=2)
    dist_r = np.linalg.norm(small - bg_r[None, None, :], axis=2)

    if var_l < 22.0 and var_r > var_l * 1.8 + 8.0:
        bg_diff = dist_l
    elif var_r < 22.0 and var_l > var_r * 1.8 + 8.0:
        bg_diff = dist_r
    else:
        bg_diff = np.minimum(dist_l, dist_r)
    bg_norm = np.clip(bg_diff / (np.percentile(bg_diff, 95) + 18.0), 0.0, 1.0)

    # 3. Natural skin / face prior
    cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b
    rg_diff = r - g
    sat_span = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    skin_gate = (
        (r > 68.0) & (g > 34.0) & (b > 18.0)
        & (rg_diff > 7.0) & (rg_diff < 88.0)
        & (r > b + 8.0)
        & (sat_span > 10.0) & (sat_span < 138.0)
        & (luma > 38.0) & (luma < 245.0)
    )
    skin = (
        np.exp(-0.5 * ((cb - 106.0) / 11.5) ** 2)
        * np.exp(-0.5 * ((cr - 148.0) / 11.5) ** 2)
        * skin_gate.astype(np.float32)
        * np.clip(1.0 - 1.2 * edge_norm, 0.0, 1.0)
    )

    ys = np.linspace(0.0, 1.0, work_h, dtype=np.float32)[:, None]
    y_prior = np.exp(-0.5 * ((ys - 0.34) / 0.30) ** 2)
    saliency = (0.32 * edge_norm + 0.38 * bg_norm + 0.90 * skin) * y_prior
    return saliency, skin, work_w, work_h


def _detect_auto_focus(eye_img) -> tuple[float, float, float, float]:
    """Return (focus_x, focus_y, base_scale, recommended_group_zoom).

    - For square / 4:3 HD album covers: fills full width so all group members fit
      horizontally, and centers vertically on the face band (upper-middle).
    - For ultra-wide TopStar1 banners (e.g. 1280x300): detects the full horizontal
      span of all people/subjects, centers accurately on the group's midpoint, and
      computes `recommended_group_zoom` (<= 1.0) when multiple members span wider
      than the hexagon window.
    """
    import numpy as np

    ew, eh = eye_img.size
    aspect = ew / max(eh, 1)
    scale_h = (HEX_H + 2.0) / max(eh, 1)
    scale_w = (HEX_W + 2.0) / max(ew, 1)
    base_scale = max(scale_h, scale_w)

    saliency, skin, work_w, work_h = _compute_saliency(eye_img)

    # Horizontal focus & group span detection
    win_w_src = HEX_W / base_scale
    win_w_small = max(4, min(work_w, int(round(win_w_src * (work_w / max(ew, 1))))))
    rec_zoom = 1.0

    if win_w_small >= work_w - 2:
        # Image fits full width (e.g. 1:1 album cover) -> keep centered horizontally
        fx = ew * 0.5
    else:
        col_scores = saliency.mean(axis=0)
        skin_cols = skin.mean(axis=0)
        # Smooth 1D profile to detect full multi-person subject span
        k_sm = max(3, work_w // 40)
        smooth_col = np.convolve(col_scores, np.ones(k_sm, dtype=np.float32) / k_sm, mode="same")
        peak = float(smooth_col.max())
        # Detect active columns containing subjects (using skin + saliency)
        skin_peak = float(skin_cols.max())
        if skin_peak > 0.025:
            active_mask = (skin_cols >= skin_peak * 0.25) | (smooth_col >= peak * 0.42)
        else:
            active_mask = smooth_col >= peak * 0.40

        active_xs = np.where(active_mask)[0]
        if len(active_xs) >= 2:
            span_l = float(active_xs[0])
            span_r = float(active_xs[-1])
            span_w = span_r - span_l + 1.0
            span_cx = (span_l + span_r) * 0.5
        else:
            span_w = float(win_w_small)
            span_cx = work_w * 0.5

        if aspect >= 2.5 and span_w > win_w_small * 1.12:
            # Multi-member wide banner (e.g. 3-5 group members across 1280x300):
            # Center on the true midpoint of ALL detected people & zoom gently to fit them.
            fx = span_cx * (ew / max(work_w, 1))
            # Hexagon tips narrow horizontally at top/bottom, so target ~86% of tip-to-tip width
            needed_zoom = (win_w_small * 0.86) / max(span_w, 1.0)
            rec_zoom = float(max(0.48, min(1.0, needed_zoom)))
        else:
            # Single/compact subject: center-peaked Gaussian sliding window
            k = np.linspace(-1.0, 1.0, win_w_small, dtype=np.float32)
            kernel = np.exp(-0.5 * (k / 0.46) ** 2)
            kernel /= kernel.sum()
            conv = np.convolve(col_scores, kernel, mode="valid")
            centers = (np.arange(len(conv), dtype=np.float32) + win_w_small * 0.5) / max(work_w, 1)
            center_prior = 0.74 + 0.26 * np.exp(-0.5 * ((centers - 0.5) / 0.28) ** 2)
            best_idx = int(np.argmax(conv * center_prior))
            fx = (best_idx + win_w_small * 0.5) * (ew / max(work_w, 1))
            half_w = win_w_src * 0.5
            fx = max(half_w, min(ew - half_w, fx))

    # Vertical focus: tall/square album covers target the upper face band (never legs/skirts!)
    win_h_src = HEX_H / base_scale
    win_h_small = max(4, min(work_h, int(round(win_h_src * (work_h / max(eh, 1))))))
    if win_h_small >= work_h - 2:
        fy = eh * 0.5
    else:
        # Faces have skin AND local detail (eyes/brows/mouth) and sit in the upper half (y < 0.55),
        # whereas bare legs / skirts / album titles sit in the lower half.
        ys_1d = np.linspace(0.0, 1.0, work_h, dtype=np.float32)
        upper_gate = np.where(
            ys_1d <= 0.50,
            1.0,
            np.exp(-0.5 * ((ys_1d - 0.50) / 0.14) ** 2),
        )
        # Local horizontal edge detail inside skin rows (faces have eyes/hair; legs are smooth)
        row_sal = saliency.mean(axis=1)
        row_skin = skin.mean(axis=1) * upper_gate
        sal_norm = row_sal / (float(row_sal.max()) + 1e-5)
        if float(row_skin.max()) > 0.015:
            skin_norm = row_skin / (float(row_skin.max()) + 1e-5)
            row_scores = (0.35 * sal_norm + 0.65 * skin_norm) * upper_gate
        else:
            row_scores = sal_norm * upper_gate

        ky = np.linspace(-1.0, 1.0, win_h_small, dtype=np.float32)
        # Slightly top-weighted kernel keeps heads/hats/foreheads inside the frame
        kernel_y = np.exp(-0.5 * ((ky + 0.12) / 0.45) ** 2)
        kernel_y /= kernel_y.sum()
        conv_y = np.convolve(row_scores, kernel_y, mode="valid")
        centers_y = (np.arange(len(conv_y), dtype=np.float32) + win_h_small * 0.5) / max(work_h, 1)
        # Strong portrait prior: tall posters peak higher (y ~ 0.20), squares around y ~ 0.30
        target_y = 0.20 if aspect < 0.85 else 0.30
        cutoff_y = 0.42 if aspect < 0.85 else 0.52
        upper_prior = np.where(
            centers_y <= cutoff_y,
            0.55 + 0.45 * np.exp(-0.5 * ((centers_y - target_y) / 0.15) ** 2),
            0.18 * np.exp(-0.5 * ((centers_y - cutoff_y) / 0.13) ** 2),
        )
        best_y = int(np.argmax(conv_y * upper_prior))
        fy = (best_y + win_h_small * 0.5) * (eh / max(work_h, 1))
        half_h = win_h_src * 0.5
        fy = max(half_h, min(eh - half_h, fy))

    return float(fx), float(fy), float(base_scale), float(rec_zoom)


class _CanvasStage:
    """Precomputed masks and base template at a given supersample scale `ss`."""

    def __init__(self, ref_1x_img, ss: int):
        import numpy as np
        from PIL import Image, ImageFilter

        self.ss = ss
        self.w = BASE_W * ss
        self.h = BASE_H * ss
        if ss == 1:
            ref_img = ref_1x_img
        else:
            ref_img = ref_1x_img.resize((self.w, self.h), Image.LANCZOS)
            # Crisp up metallic double-line border after 2x/4x upscale
            rgb_sharp = ref_img.convert("RGB").filter(
                ImageFilter.UnsharpMask(radius=max(0.7, 0.75 * ss / 2.0), percent=125, threshold=2)
            )
            a_ch = ref_img.getchannel("A")
            ref_img = Image.merge("RGBA", (*rgb_sharp.split(), a_ch))

        self.ref = np.array(ref_img)
        solid, interior, frame, bevel, portrait, hex_alpha, text_mask = _build_masks(self.ref, ss)
        self.frame = frame
        self.bevel = bevel
        self.portrait = portrait
        self.hex_alpha = hex_alpha
        self.text_mask_f = text_mask.astype(np.float32)

        # Native TopStar2 translucent dark glass panel [0, 0, 0, 191] + crisp black bevel + metallic frame
        self.blank_panel = self.ref.copy()
        self.blank_panel[..., :3][interior] = 0
        self.blank_panel[..., 3][interior] = GLASS_ALPHA
        self.blank_panel[..., :3][bevel] = 0
        self.blank_panel[..., 3][bevel] = 255
        self.blank_panel[frame] = self.ref[frame]

        ys, xs = np.where(portrait)
        self.px0, self.px1 = int(xs.min()), int(xs.max())
        self.py0, self.py1 = int(ys.min()), int(ys.max())
        self.sub_w = self.px1 - self.px0 + 1
        self.sub_h = self.py1 - self.py0 + 1
        self.bcx = ((HEX_X_LEFT_TIP + HEX_X_RIGHT_TIP) * 0.5 + 0.5) * ss - 0.5
        self.bcy = (HEX_YMID + 0.5) * ss - 0.5

        self._hex_sub_a = hex_alpha[self.py0:self.py1 + 1, self.px0:self.px1 + 1, None]
        self._hex_sub_inv_a = 1.0 - self._hex_sub_a
        self._frame_submask = frame[self.py0:self.py1 + 1, self.px0:self.px1 + 1]
        self._frame_subref = self.ref[self.py0:self.py1 + 1, self.px0:self.px1 + 1]
        self._bevel_submask = bevel[self.py0:self.py1 + 1, self.px0:self.px1 + 1]

        self.text_key: tuple[str, str] | None = None
        self.base_with_text = self.blank_panel.copy()


class CoverComposer:
    """4x-supersampled HD cover renderer for real-time preview and crisp 540x116 export."""

    def __init__(self, template_png: Path | bytes):
        ref_img = _load_rgba(template_png)
        if ref_img.size != (BASE_W, BASE_H):
            raise ValueError(f"cover template must be {BASE_W}x{BASE_H}, got {ref_img.size}")

        self._ref_1x_img = ref_img
        self._stages: dict[int, _CanvasStage] = {}
        self._font_path = _font_path()
        self._font_cache: dict[int, object] = {}

        # Current text state
        self._title = ""
        self._singer = ""

        # Eyecatch & scaled image caches
        self._eye_img = None
        self._eye_focus: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)
        self._scaled_key: tuple[int, int, float, bool] | None = None
        self._scaled_arr = None
        self._ambient_key: tuple[int, int] | None = None
        self._ambient_arr = None
        self._eye_token = 0

    def _stage(self, ss: int) -> _CanvasStage:
        st = self._stages.get(ss)
        if st is None:
            st = _CanvasStage(self._ref_1x_img, ss)
            self._stages[ss] = st
        if st.text_key != (self._title, self._singer):
            self._bake_text(st, self._title, self._singer)
        return st

    def _get_font(self, size: int):
        from PIL import ImageFont

        font = self._font_cache.get(size)
        if font is None:
            font = ImageFont.truetype(self._font_path, size)
            self._font_cache[size] = font
        return font

    def _bake_text(self, st: _CanvasStage, title: str, singer: str) -> None:
        import numpy as np
        from PIL import Image, ImageDraw, ImageFilter

        ss = st.ss
        st.text_key = (title, singer)
        measure = ImageDraw.Draw(Image.new("RGBA", (1, 1)))

        def fit_size(text: str, start_1x: int, max_w_1x: int, min_1x: int = 12) -> int:
            size_1x = start_1x
            while size_1x >= min_1x:
                bbox = measure.textbbox((0, 0), text, font=self._get_font(size_1x * ss))
                if (bbox[2] - bbox[0]) <= max_w_1x * ss:
                    return size_1x
                size_1x -= 1
            return min_1x

        premul = np.zeros((st.h, st.w, 3), dtype=np.float32)
        alpha_acc = np.zeros((st.h, st.w), dtype=np.float32)

        def add_neon(
            xy_1x: tuple[float, float],
            text: str,
            size_1x: int,
            core=(255, 255, 255),
            inner_glow=(255, 52, 255),
            outer_glow=(225, 18, 255),
        ):
            nonlocal premul, alpha_acc
            if not text:
                return
            xy = (round(xy_1x[0] * ss), round(xy_1x[1] * ss))
            font = self._get_font(size_1x * ss)

            # Vivid electric TopStar2 magenta-purple neon aura + pure razor-sharp #FFFFFF core
            glow_in_img = Image.new("RGBA", (st.w, st.h), (0, 0, 0, 0))
            ImageDraw.Draw(glow_in_img).text(xy, text, font=font, fill=inner_glow + (255,))
            blur_in = glow_in_img.filter(ImageFilter.GaussianBlur(max(1.0, 2.0 * ss)))

            glow_out_img = Image.new("RGBA", (st.w, st.h), (0, 0, 0, 0))
            ImageDraw.Draw(glow_out_img).text(xy, text, font=font, fill=outer_glow + (255,))
            blur_out = glow_out_img.filter(ImageFilter.GaussianBlur(max(1.5, 4.4 * ss)))

            core_img = Image.new("RGBA", (st.w, st.h), (0, 0, 0, 0))
            ImageDraw.Draw(core_img).text(xy, text, font=font, fill=core + (255,))

            for src_img, strength in ((blur_out, 0.90), (blur_in, 1.0), (blur_in, 0.85), (core_img, 1.0)):
                src = np.array(src_img, dtype=np.float32)
                a = np.clip((src[..., 3] / 255.0) * strength, 0.0, 1.0) * st.text_mask_f
                a3 = a[..., None]
                premul = src[..., :3] * a3 + premul * (1.0 - a3)
                alpha_acc = a + alpha_acc * (1.0 - a)

        # Title: top-left, safely clear of hexagon upper-left diagonal
        title_size = fit_size(title, 34, 260, min_1x=14)
        add_neon(TITLE_XY, title, title_size)

        # Singer: lower-right on dark glass panel, clear of hexagon lower-left diagonal
        if singer:
            singer_size = fit_size(singer, 22, 195, min_1x=12)
            bbox = measure.textbbox((0, 0), singer, font=self._get_font(singer_size * ss))
            tw_1x = (bbox[2] - bbox[0]) / ss
            sx = max(125.0, min(HEX_X_LEFT_TIP - 12.0 - tw_1x, 256.0))
            add_neon((sx, SINGER_Y), singer, singer_size)

        base = st.blank_panel.astype(np.float32)
        base_a = base[..., 3] / 255.0
        # Porter-Duff "over" compositing of premultiplied neon text onto translucent glass panel
        out_a = alpha_acc + base_a * (1.0 - alpha_acc)
        safe_out_a = np.where(out_a > 1e-5, out_a, 1.0)
        out_rgb = (premul + base[..., :3] * (base_a * (1.0 - alpha_acc))[..., None]) / safe_out_a[..., None]

        baked = np.empty_like(st.blank_panel)
        baked[..., :3] = np.clip(out_rgb, 0, 255).astype(np.uint8)
        baked[..., 3] = np.clip(out_a * 255.0, 0, 255).astype(np.uint8)
        baked[st.bevel] = [0, 0, 0, 255]
        baked[st.frame] = st.ref[st.frame]
        st.base_with_text = baked

    def set_text(self, title: str, singer: str) -> None:
        self._title = (title or "").strip()
        self._singer = (singer or "").strip()

    def set_eyecatch(self, eyecatch_png: Path | bytes | None) -> None:
        if eyecatch_png is None:
            self._eye_img = None
            self._eye_focus = (0.0, 0.0, 1.0, 1.0)
            self._scaled_key = None
            self._scaled_arr = None
            self._ambient_key = None
            self._ambient_arr = None
            return
        eye = _load_rgba(eyecatch_png).convert("RGB")
        self._eye_img = eye
        self._eye_focus = _detect_auto_focus(eye)
        self._eye_token += 1
        self._scaled_key = None
        self._scaled_arr = None
        self._ambient_key = None
        self._ambient_arr = None

    @property
    def recommended_zoom(self) -> float:
        """Recommended initial zoom (<= 1.0 for wide multi-member banners)."""
        return float(self._eye_focus[3])

    def _get_ambient_bg(self, st: _CanvasStage):
        """Blurred, softly dimmed cover-fill backdrop for zoomed-out group photos."""
        import numpy as np
        from PIL import Image, ImageFilter

        key = (self._eye_token, st.ss)
        if self._ambient_key == key and self._ambient_arr is not None:
            return self._ambient_arr
        assert self._eye_img is not None
        ew, eh = self._eye_img.size
        sw, sh = st.sub_w, st.sub_h
        # Center-crop to hexagon bounding box aspect and heavily blur
        scale = max(sw / max(ew, 1), sh / max(eh, 1))
        rw, rh = max(sw, round(ew * scale)), max(sh, round(eh * scale))
        small_w = max(16, rw // max(1, st.ss * 2))
        small_h = max(8, rh // max(1, st.ss * 2))
        bg = self._eye_img.resize((small_w, small_h), Image.BILINEAR)
        bg = bg.filter(ImageFilter.GaussianBlur(radius=6.0))
        bg = bg.resize((rw, rh), Image.BILINEAR)
        x0 = (rw - sw) // 2
        y0 = (rh - sh) // 2
        cropped = bg.crop((x0, y0, x0 + sw, y0 + sh))
        arr = (np.array(cropped, dtype=np.float32) * 0.58).astype(np.uint8)
        self._ambient_key = key
        self._ambient_arr = arr
        return arr

    def _get_scaled_eyecatch(self, st: _CanvasStage, zoom: float, fast: bool):
        import numpy as np
        from PIL import Image

        zoom = max(0.2, min(5.0, float(zoom)))
        key = (self._eye_token, st.ss, round(zoom, 4), fast)
        if self._scaled_key == key and self._scaled_arr is not None:
            return self._scaled_arr, zoom
        assert self._eye_img is not None
        ew, eh = self._eye_img.size
        _, _, base_scale, _ = self._eye_focus
        scale = base_scale * zoom * st.ss
        rw = max(1, round(ew * scale))
        rh = max(1, round(eh * scale))
        resample = Image.BILINEAR if fast else Image.LANCZOS
        res = self._eye_img.resize((rw, rh), resample)
        arr = np.array(res)
        self._scaled_key = key
        self._scaled_arr = arr
        return arr, zoom

    def _render_at_stage(
        self,
        ss: int,
        offset_x: float = 0.0,
        offset_y: float = 0.0,
        zoom: float = 1.0,
        fast: bool = False,
        ambient_fill: bool = True,
    ):
        import numpy as np
        from PIL import Image

        st = self._stage(ss)
        out = st.base_with_text.copy()
        if self._eye_img is not None:
            res_arr, zoom = self._get_scaled_eyecatch(st, zoom, fast=fast)
            rh, rw = res_arr.shape[:2]
            ew, eh = self._eye_img.size
            fx, fy, _, _ = self._eye_focus
            ax = (fx / max(ew, 1)) * rw
            ay = (fy / max(eh, 1)) * rh
            px = round(st.bcx - ax + offset_x * ss)
            py = round(st.bcy - ay + offset_y * ss)

            sub = out[st.py0:st.py1 + 1, st.px0:st.px1 + 1]
            sub_h, sub_w = sub.shape[:2]
            rx = px - st.px0
            ry = py - st.py0
            sx0, sy0 = max(0, -rx), max(0, -ry)
            dx0, dy0 = max(0, rx), max(0, ry)
            cw = min(rw - sx0, sub_w - dx0)
            ch = min(rh - sy0, sub_h - dy0)

            covers_all = (dx0 == 0 and dy0 == 0 and cw >= sub_w and ch >= sub_h)
            if ambient_fill and not covers_all:
                layer = self._get_ambient_bg(st).copy()
            else:
                layer = np.zeros((sub_h, sub_w, 3), dtype=np.uint8)

            if cw > 0 and ch > 0:
                patch = res_arr[sy0:sy0 + ch, sx0:sx0 + cw]
                if ambient_fill and not covers_all and ch > 6 * ss and cw > 6 * ss:
                    # Softly feather top/bottom/left/right exposed edges into the ambient backdrop
                    feather = max(2, 3 * ss)
                    m = np.ones((ch, cw), dtype=np.float32)
                    ramp = np.linspace(0.0, 1.0, feather, dtype=np.float32)
                    if dy0 > 0:
                        m[:feather, :] *= ramp[:, None]
                    if dy0 + ch < sub_h:
                        m[-feather:, :] *= ramp[::-1, None]
                    if dx0 > 0:
                        m[:, :feather] *= ramp[None, :]
                    if dx0 + cw < sub_w:
                        m[:, -feather:] *= ramp[None, ::-1]
                    m3 = m[..., None]
                    bg_slice = layer[dy0:dy0 + ch, dx0:dx0 + cw].astype(np.float32)
                    layer[dy0:dy0 + ch, dx0:dx0 + cw] = np.clip(
                        patch.astype(np.float32) * m3 + bg_slice * (1.0 - m3), 0, 255
                    ).astype(np.uint8)
                else:
                    layer[dy0:dy0 + ch, dx0:dx0 + cw] = patch

            # Anti-aliased blend inside the symmetric hexagon, making portrait fully opaque
            hex_a = st._hex_sub_a
            inv_a = st._hex_sub_inv_a
            blended_rgb = sub[..., :3].astype(np.float32) * inv_a + layer.astype(np.float32) * hex_a
            blended_a = sub[..., 3:4].astype(np.float32) * inv_a + 255.0 * hex_a
            sub[..., :3] = np.clip(blended_rgb, 0, 255).astype(np.uint8)
            sub[..., 3:4] = np.clip(blended_a, 0, 255).astype(np.uint8)
            sub[st._bevel_submask] = [0, 0, 0, 255]
            sub[st._frame_submask] = st._frame_subref[st._frame_submask]

        return Image.fromarray(out, "RGBA")

    def render_image(
        self,
        offset_x: float = 0.0,
        offset_y: float = 0.0,
        zoom: float = 1.0,
        fast: bool = False,
        ambient_fill: bool = True,
        supersample: int | None = None,
    ):
        """Render final 540x116 RGBA cover (4x supersampled when fast=False)."""
        import numpy as np
        from PIL import Image, ImageFilter

        ss = supersample if supersample is not None else (2 if fast else 4)
        hi = self._render_at_stage(
            ss=ss,
            offset_x=offset_x,
            offset_y=offset_y,
            zoom=zoom,
            fast=fast,
            ambient_fill=ambient_fill,
        )
        if ss == 1:
            return hi

        # Premultiplied-alpha Lanczos downscale avoids dark fringing on transparent borders
        arr = np.array(hi, dtype=np.float32)
        a_norm = arr[..., 3:4] / 255.0
        arr[..., :3] *= a_norm
        hi_premul = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        down = hi_premul.resize((BASE_W, BASE_H), Image.BILINEAR if fast else Image.LANCZOS)

        d_arr = np.array(down, dtype=np.float32)
        da = d_arr[..., 3:4] / 255.0
        safe_da = np.where(da > 1e-4, da, 1.0)
        d_arr[..., :3] = np.where(da > 1e-4, d_arr[..., :3] / safe_da, 0.0)
        out_u8 = np.clip(d_arr, 0, 255).astype(np.uint8)

        if not fast:
            # Subtle micro-sharpen ONLY on the portrait interior so faces stay crisp at 540x116
            st1 = self._stage(1)
            rgb_img = Image.fromarray(out_u8[..., :3], "RGB")
            sharp = np.array(rgb_img.filter(ImageFilter.UnsharpMask(radius=0.75, percent=65, threshold=2)))
            pm = st1.portrait & ~st1.frame & ~st1.bevel
            out_u8[..., :3][pm] = sharp[pm]

        return Image.fromarray(out_u8, "RGBA")

    def render_preview_image(
        self,
        scale_factor: int = 2,
        offset_x: float = 0.0,
        offset_y: float = 0.0,
        zoom: float = 1.0,
        fast: bool = False,
        ambient_fill: bool = True,
        output_scale: int | None = None,
    ):
        """Render crisp preview directly from the HD supersampled stage.

        - 1x mode (`out_scale == 1`): renders exact 540x116 final export (4x supersampled).
        - 2x / HiDPI mode (`out_scale >= 2`): renders directly from 4x (`2160x464`) or 2x (`fast=True`)
          without crushing to 540x116 and re-upscaling, eliminating 2x preview blur.
        """
        import numpy as np
        from PIL import Image, ImageFilter

        factor = max(1, int(scale_factor))
        out_scale = max(1, min(4, int(output_scale if output_scale is not None else factor)))
        if out_scale == 1:
            return self.render_image(
                offset_x=offset_x,
                offset_y=offset_y,
                zoom=zoom,
                fast=fast,
                ambient_fill=ambient_fill,
            )

        if fast:
            ss = 2 if out_scale >= 2 else 1
            hi = self._render_at_stage(
                ss=ss,
                offset_x=offset_x,
                offset_y=offset_y,
                zoom=zoom,
                fast=True,
                ambient_fill=ambient_fill,
            )
            target_size = (BASE_W * out_scale, BASE_H * out_scale)
            return hi if hi.size == target_size else hi.resize(target_size, Image.BILINEAR)

        # Crisp settled HD preview: always render at native 4x (2160x464) first
        hi = self._render_at_stage(
            ss=4,
            offset_x=offset_x,
            offset_y=offset_y,
            zoom=zoom,
            fast=False,
            ambient_fill=ambient_fill,
        )
        if out_scale == 4:
            out_u8 = np.array(hi)
            st4 = self._stage(4)
            rgb_img = Image.fromarray(out_u8[..., :3], "RGB")
            sharp = np.array(rgb_img.filter(ImageFilter.UnsharpMask(radius=1.1, percent=55, threshold=2)))
            pm = st4.portrait & ~st4.frame & ~st4.bevel
            out_u8[..., :3][pm] = sharp[pm]
            return Image.fromarray(out_u8, "RGBA")

        # Premultiplied-alpha Lanczos downscale directly from 4x -> target preview scale (2x or 3x)
        arr = np.array(hi, dtype=np.float32)
        a_norm = arr[..., 3:4] / 255.0
        arr[..., :3] *= a_norm
        hi_premul = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        down = hi_premul.resize((BASE_W * out_scale, BASE_H * out_scale), Image.LANCZOS)

        d_arr = np.array(down, dtype=np.float32)
        da = d_arr[..., 3:4] / 255.0
        safe_da = np.where(da > 1e-4, da, 1.0)
        d_arr[..., :3] = np.where(da > 1e-4, d_arr[..., :3] / safe_da, 0.0)
        out_u8 = np.clip(d_arr, 0, 255).astype(np.uint8)

        if out_scale == 2:
            st2 = self._stage(2)
            rgb_img = Image.fromarray(out_u8[..., :3], "RGB")
            sharp = np.array(rgb_img.filter(ImageFilter.UnsharpMask(radius=0.85, percent=60, threshold=2)))
            pm = st2.portrait & ~st2.frame & ~st2.bevel
            out_u8[..., :3][pm] = sharp[pm]
        return Image.fromarray(out_u8, "RGBA")

    def render_png(
        self,
        offset_x: float = 0.0,
        offset_y: float = 0.0,
        zoom: float = 1.0,
        fast: bool = False,
        ambient_fill: bool = True,
    ) -> bytes:
        img = self.render_image(
            offset_x=offset_x,
            offset_y=offset_y,
            zoom=zoom,
            fast=fast,
            ambient_fill=ambient_fill,
        )
        buf = BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()


def compose_cover(
    template_png: Path | bytes,
    eyecatch_png: Path | bytes,
    title: str,
    singer: str,
    offset_x: float = 0.0,
    offset_y: float = 0.0,
    zoom: float | None = None,
    ambient_fill: bool = True,
) -> bytes:
    """Return a 540x116 RGBA PNG suitable for Song.replace_cover."""
    composer = CoverComposer(template_png)
    composer.set_text(title, singer)
    composer.set_eyecatch(eyecatch_png)
    use_zoom = composer.recommended_zoom if zoom is None else zoom
    return composer.render_png(
        offset_x=offset_x,
        offset_y=offset_y,
        zoom=use_zoom,
        fast=False,
        ambient_fill=ambient_fill,
    )
