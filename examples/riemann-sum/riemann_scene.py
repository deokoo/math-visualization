#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""黎曼和：用越来越窄的矩形条把曲边梯形的面积夹到定积分。

f(x)=x^2+2 在 [0,2] 上，∫ f = 20/3 ≈ 6.6667（说明见 precheck.py）。
左端点黎曼和 S_n = 20/3 - 4/n + 4/(3n^2) → 20/3。

1080x1350 竖屏 / 30fps / 22.0s；公式链全程固定（mathtext PNG），
只动青色矩形条、镜头缩放与纯内存数字；暗色底 #101113，无打字机竖线。

运行：python precheck.py → manim -pql preview_scene.py Riemann
      python check_frames.py → manim -pqh riemann_scene.py Riemann
      python add_bgm.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
from PIL import Image, ImageChops, ImageDraw, ImageFont

from manim import *

HERE = Path(__file__).resolve().parent
FORMULA_DIR = HERE / "formulas"
FORMULA_DIR.mkdir(exist_ok=True)

config.pixel_width = 1080
config.pixel_height = 1350
config.frame_width = 8
config.frame_height = 10
config.background_color = "#101113"
config.frame_rate = 30

DURATION = 22.0

C_TEXT = (236, 232, 220)
C_FORMULA = (236, 232, 220)
C_GRID = (104, 110, 114)
C_GRID_DIM = (66, 70, 74)
C_CYAN = (74, 214, 200)
C_RED = (232, 96, 82)
C_ORANGE = (238, 148, 72)
M_TEXT = "#ECE8DC"
M_CYAN = "#4AD6C8"
M_RED = "#E86052"
M_ORANGE = "#EE9448"

_SERIF = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSerif.ttf")
_SANS = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf")

_MATH_CACHE: dict[tuple, Image.Image] = {}


def _math_img(expr: str, size: int, color) -> Image.Image:
    if isinstance(color, str):
        color = tuple(int(c) for c in ManimColor(color).to_rgb() * 255)
    key = (expr, size, color)
    if key in _MATH_CACHE:
        return _MATH_CACHE[key]
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig = Figure(figsize=(16.0, 2.4), dpi=200)
    fig.patch.set_alpha(0.0)
    canvas = FigureCanvasAgg(fig)
    fig.text(0.01, 0.5, expr, fontsize=size,
             color="#%02x%02x%02x" % color, ha="left", va="center")
    canvas.draw()
    arr = np.asarray(canvas.buffer_rgba()).copy()
    im = Image.fromarray(arr, mode="RGBA")
    bbox = im.getchannel("A").getbbox()
    im = im.crop(bbox) if bbox else Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    _MATH_CACHE[key] = im
    return im


def mi(expr: str, name: str, color=C_FORMULA, height=0.30, size=27) -> ImageMobject:
    path = FORMULA_DIR / f"rs_{name}.png"
    if not path.exists():
        _math_img(expr, size, color).save(path)
    m = ImageMobject(str(path))
    if m.height > 0:
        m.scale(height / m.height)
    return m


def text_img(text: str, px: int, color=C_TEXT, height=0.3) -> ImageMobject:
    img = Image.new("RGBA", (1600, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((20, 20), text, font=ImageFont.truetype(_SERIF, px), fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


def cn_text(text: str, px: int, color=C_TEXT, height=0.3) -> ImageMobject:
    img = Image.new("RGBA", (2000, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((20, 16), text, font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", px),
           fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


class PixelNumber(ImageMobject):
    _FONT = _SANS

    def __init__(self, value=0.0, places: int = 3, color=M_TEXT, px: int = 40,
                 nchars: int | None = None, **kwargs):
        self.places = places
        self.value = value
        self._color = tuple(int(c) for c in ManimColor(color).to_rgb() * 255) \
            if not isinstance(color, tuple) else color
        self._font = ImageFont.truetype(self._FONT, px)
        n = nchars if nchars is not None else (1 + 1 + places + (1 if places else 0))
        self._cw, self._ch = int(px * (n * 0.62 + 0.4)), int(px * 1.6)
        super().__init__(np.zeros((self._ch, self._cw, 4), dtype=np.uint8), **kwargs)
        self.set_value(value)

    def set_value(self, value):
        self.value = value
        txt = value if isinstance(value, str) else f"{value:.{self.places}f}"
        img = Image.new("RGBA", (self._cw, self._ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        box = d.textbbox((0, 0), txt, font=self._font)
        tw, th = box[2] - box[0], box[3] - box[1]
        d.text(((self._cw - tw) / 2 - box[0], (self._ch - th) / 2 - box[1]),
               txt, font=self._font, fill=(*self._color, 255))
        self.pixel_array[:] = np.asarray(img)

# ---------------------------------------------------------------------------
# 数学：f(x)=x^2+2, x∈[0,2]，真值 ∫=20/3。
# 左端点：S_n=(2/n)Σ_{i=0}^{n-1} f(2i/n)=20/3-4/n+4/(3n^2)
# n=4: 5.7500 / n=8: 6.1875 / n=16: 6.421875 / n=32: 6.542969 / n=64: 6.604980
# ---------------------------------------------------------------------------
RES_W, RES_H = 1000, 720
BG_RGB = (16, 17, 19)
PIX_FONT = ImageFont.truetype(_SANS, 17)
PIX_FONT_B = ImageFont.truetype(_SANS, 22)

PX0, PX1, PY0, PY1 = 90.0, 910.0, 40.0, 680.0
PCX, PCY = (PX0 + PX1) / 2, (PY0 + PY1) / 2
BASE_SX = (PX1 - PX0) / 2.0        # 410 px/unit，x∈[0,2]
BASE_SY = (PY1 - PY0) / 6.5        # y∈[0,6.5]
XCENTER, YCENTER = 1.0, 3.2        # 镜头推进的中心
ZOOM_MAX = 1.25
TRUE_VALUE = 20.0 / 3.0

PHASES = [
    ("intro",  0.00,  2.00),
    ("bars4",  2.00,  5.60),
    ("bars8",  5.60,  9.20),
    ("refine", 9.20, 13.20),
    ("zoom",  13.20, 17.60),
    ("final", 17.60, DURATION),
]

NARR = [
    ("intro",  "把曲边梯形的面积切成窄条：先用矩形近似，再让窄条越来越密", C_TEXT),
    ("bars4",  "取 n=4，左端点定高：宽度 0.5，四个青色矩形的面积和就是 S4", C_CYAN),
    ("bars8",  "n=8：宽度减半，矩形更贴曲线，红色斜纹是丢掉的那一小块误差", C_RED),
    ("refine", "n=16 再到 n=32：条数翻倍，误差几乎减半，面积和一路向上爬", C_ORANGE),
    ("zoom",   "把镜头推近看：每条矩形的顶端都贴着曲线，斜纹缝隙迅速收窄", C_CYAN),
    ("final",  "极限把缝隙压到零：Sn 收敛到 20/3，也就是 6.6667", C_TEXT),
]


def phase_info(t: float):
    for name, t0, t1 in PHASES:
        if t < t1:
            return name, (0.0 if name == "intro"
                          else float(np.clip((t - t0) / (t1 - t0), 0.0, 1.0)))
    return "final", 1.0


def smooth(x: float) -> float:
    x = float(np.clip(x, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


def f_val(x):
    return np.asarray(x, dtype=float) ** 2 + 2.0


def riemann_sum(n):
    """左端点黎曼和；n 可为小数（用于终段的连续读数）。"""
    return TRUE_VALUE - 4.0 / n + 4.0 / (3.0 * n * n)


def state_at(t: float):
    """返回 (phase, [(n, alpha), ...], 显示 n, S_n, 误差, zoom)。"""
    phase, prog = phase_info(t)
    if phase == "intro":
        layers, nd, zoom = [(4, 0.0)], "—", 1.0
    elif phase == "bars4":
        layers, nd, zoom = [(4, smooth(prog))], "4", 1.0
    elif phase == "bars8":
        m = smooth(prog)
        layers = [(4, 1.0 - m), (8, m)]
        nd = "4" if m < 0.5 else "8"
        zoom = 1.0
    elif phase == "refine":
        if prog < 0.5:
            m = smooth(prog * 2.0)
            layers, nd = [(8, 1.0 - m), (16, m)], ("8" if m < 0.5 else "16")
        else:
            m = smooth((prog - 0.5) * 2.0)
            layers, nd = [(16, 1.0 - m), (32, m)], ("16" if m < 0.5 else "32")
        zoom = 1.0
    elif phase == "zoom":
        layers, nd = [(32, 1.0)], "32"
        zoom = 1.0 + (ZOOM_MAX - 1.0) * smooth(prog)
    else:
        m = smooth(min(1.0, prog / 0.35))
        layers, nd = [(32, 1.0 - m), (64, m)], ("32" if m < 0.5 else "64")
        zoom = ZOOM_MAX
    if phase == "intro":
        s = err = None
    elif phase == "final":
        neff = 32.0 + 4000.0 * smooth(prog)
        s = riemann_sum(neff)
        err = abs(TRUE_VALUE - s)
        if prog >= 0.78:
            s, err = TRUE_VALUE, 0.0
    else:
        s = riemann_sum(float(nd))
        err = abs(TRUE_VALUE - s)
    return phase, layers, nd, s, err, zoom


def plot_px(x: float, y: float, zoom: float):
    return (PCX + (x - XCENTER) * BASE_SX * zoom,
            PCY - (y - YCENTER) * BASE_SY * zoom)


def draw_bar_layer(img: Image.Image, n: int, alpha: float, zoom: float):
    """半透明青色矩形 + 亮青顶边；误差区红色斜纹。

    每层单独画在透明画布上再 alpha_composite，避免交叉淡化时低透明度层
    直接覆盖高透明度层的像素。
    """
    if alpha <= 0.005:
        return
    layer = Image.new("RGBA", (RES_W, RES_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    mask = Image.new("L", (RES_W, RES_H), 0)
    md = ImageDraw.Draw(mask)
    dx = 2.0 / n
    for i in range(n):
        x0, x1 = i * dx, (i + 1) * dx
        h = float(f_val(x0))
        tl, tr = plot_px(x0, h, zoom), plot_px(x1, h, zoom)
        bl, br = plot_px(x0, 0.0, zoom), plot_px(x1, 0.0, zoom)
        d.polygon([tl, tr, br, bl], fill=(*C_CYAN, int(66 * alpha)))
        d.line([tl, tr], fill=(*C_CYAN, int(245 * alpha)), width=2)
        # 曲线与矩形顶边之间的缝隙（本函数递增，左端点恒在曲线下方）
        xs = np.linspace(x0, x1, 24)
        curve = [plot_px(float(xv), float(f_val(xv)), zoom) for xv in xs]
        md.polygon(curve + [tr, tl], fill=int(255 * alpha))
    hatch = Image.new("RGBA", (RES_W, RES_H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hatch)
    for x in range(int(PX0) - 60, int(PX1) + 60, 8):
        hd.line([(x, PY1 + 40), (x + 30, PY0 - 40)], fill=(*C_RED, 72), width=1)
    hatch.putalpha(ImageChops.multiply(hatch.getchannel("A"), mask))
    layer.alpha_composite(hatch)
    img.alpha_composite(layer)


class RiemannPlane(ImageMobject):
    def __init__(self, disp_height=4.45, **kwargs):
        super().__init__(np.zeros((RES_H, RES_W, 4), dtype=np.uint8), **kwargs)
        self.scale(disp_height / (RES_H / 100.0))

    def redraw(self, t: float):
        phase, layers, nd, s, err, zoom = state_at(t)
        img = Image.new("RGBA", (RES_W, RES_H), (*BG_RGB, 255))
        d = ImageDraw.Draw(img, "RGBA")

        x_left = XCENTER + (PX0 - PCX) / (BASE_SX * zoom)
        x_right = XCENTER + (PX1 - PCX) / (BASE_SX * zoom)
        y_bottom = YCENTER + (PCY - PY1) / (BASE_SY * zoom)
        y_top = YCENTER + (PCY - PY0) / (BASE_SY * zoom)

        # 网格
        for k in range(0, 9):
            xv = k * 0.25
            px = plot_px(xv, 0.0, zoom)[0]
            if PX0 - 1 <= px <= PX1 + 1:
                major = k % 2 == 0
                d.line([(px, PY0), (px, PY1)],
                       fill=(*C_GRID_DIM, 190 if major else 105), width=1)
        for k in range(0, 14):
            yv = k * 0.5
            py = plot_px(0.0, yv, zoom)[1]
            if PY0 - 1 <= py <= PY1 + 1:
                major = k % 2 == 0
                d.line([(PX0, py), (PX1, py)],
                       fill=(*C_GRID_DIM, 190 if major else 105), width=1)

        # 矩形层（误差斜纹在曲线之下）
        for n, a in layers:
            draw_bar_layer(img, n, a, zoom)
        d = ImageDraw.Draw(img, "RGBA")

        # 坐标轴（底边与左边界）
        py0 = plot_px(0.0, 0.0, zoom)[1]
        if PY0 <= py0 <= PY1:
            d.line([(PX0, py0), (PX1, py0)], fill=(*C_GRID, 220), width=2)
        px0 = plot_px(0.0, 0.0, zoom)[0]
        if PX0 <= px0 <= PX1:
            d.line([(px0, PY0), (px0, PY1)], fill=(*C_GRID, 220), width=2)

        # 曲线 f(x)=x^2+2：先暗光晕，再亮红线
        xs = np.linspace(x_left - 0.02, x_right + 0.02, 1000)
        ys = f_val(xs)
        margin = 0.06 * (y_top - y_bottom)
        for width, col, alpha in ((8, C_RED, 55), (3, C_RED, 255)):
            seg = []
            for xv, yv in zip(xs, ys):
                if y_bottom - margin <= yv <= y_top + margin:
                    seg.append(plot_px(float(xv), float(yv), zoom))
                else:
                    if len(seg) >= 2:
                        d.line(seg, fill=(*col, alpha), width=width)
                    seg = []
            if len(seg) >= 2:
                d.line(seg, fill=(*col, alpha), width=width)

        # 端点标记
        for xv in (0.0, 2.0):
            q = plot_px(xv, float(f_val(xv)), zoom)
            if PX0 - 10 <= q[0] <= PX1 + 10 and PY0 - 10 <= q[1] <= PY1 + 10:
                r = 5
                d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r],
                          fill=(*C_RED, 255), outline=(*BG_RGB, 255), width=1)

        # 刻度文字
        for xv, lab in ((0.0, "0"), (1.0, "1"), (2.0, "2")):
            p = plot_px(xv, 0.0, zoom)
            if PX0 - 12 <= p[0] <= PX1 + 12:
                d.text((p[0] - 5, min(PY1 - 20, p[1] + 5)), lab,
                       font=PIX_FONT, fill=(*C_GRID, 235))
        for yv, lab in ((2.0, "2"), (4.0, "4"), (6.0, "6")):
            p = plot_px(0.0, yv, zoom)
            if PY0 - 5 <= p[1] <= PY1 + 5:
                d.text((PX0 + 8, p[1] - 9), lab, font=PIX_FONT,
                       fill=(*C_GRID, 225))
        d.text((PX1 - 205, PY0 + 12), "f(x) = x^2 + 2",
               font=PIX_FONT_B, fill=(*C_RED, 240))

        self.pixel_array[:] = np.asarray(img)


class Riemann(Scene):
    def construct(self):
        # 标题：双语、整体淡入后常亮、无打字机竖线
        cn_title = cn_text("黎曼和", 50, C_TEXT, 0.30).move_to([0, 4.68, 0])
        en_title = text_img("R I E M A N N   S U M",
                            19, C_CYAN, 0.11).move_to([0, 4.37, 0])
        watermark = text_img("AIMaker-Lab", 17, C_GRID, 0.09).move_to([3.05, 4.68, 0])
        title = Group(cn_title, en_title, watermark)

        leg = Group(
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_CYAN, stroke_width=3),
                  text_img("RECT  LEFT ENDPOINT", 20, C_CYAN, 0.13)).arrange(RIGHT, buff=0.06),
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_RED, stroke_width=3),
                  text_img("CURVE  f = x^2 + 2", 20, C_RED, 0.13)).arrange(RIGHT, buff=0.06),
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_ORANGE, stroke_width=3),
                  text_img("ERROR  GAP", 20, C_ORANGE, 0.13)).arrange(RIGHT, buff=0.06),
        ).arrange(RIGHT, buff=0.10).move_to([0, 4.02, 0])

        plane = RiemannPlane(disp_height=4.45).move_to([0, 1.55, 0])

        narr_pos = [0, -1.56, 0]
        narr_lbls = {}
        for key, s, col in NARR:
            lb = cn_text(s, 26, col, 0.22).move_to(narr_pos)
            lb.move_to([9, 9, 0])
            narr_lbls[key] = lb

        lbl_n = cn_text("矩形数 n", 24, C_TEXT, 0.19).move_to([-2.45, -1.92, 0])
        lbl_s = cn_text("面积和 Sn", 24, C_CYAN, 0.19).move_to([0, -1.92, 0])
        lbl_e = cn_text("与真值误差", 24, C_ORANGE, 0.19).move_to([2.45, -1.92, 0])
        num_n = PixelNumber("—", 4, M_TEXT, 36, nchars=4).set(height=0.25).move_to([-2.45, -2.25, 0])
        num_s = PixelNumber("—", 4, M_CYAN, 36, nchars=8).set(height=0.25).move_to([0, -2.25, 0])
        num_e = PixelNumber("—", 4, M_ORANGE, 36, nchars=8).set(height=0.25).move_to([2.45, -2.25, 0])

        # 固定公式链：只改矩形条/数值，公式整体不动
        f1 = mi(r"$\int_a^b f(x)\,dx=\lim_{n\to\infty}\sum_{i=1}^{n} f(x_i^*)\,\Delta x$",
                "f1", C_FORMULA, 0.40, 28).move_to([0, -2.68, 0])
        f2 = mi(r"$\Delta x=\frac{b-a}{n}$",
                "f2", C_FORMULA, 0.46, 28).move_to([0, -3.20, 0])
        f3 = mi(r"$S_n=\sum_{i=1}^{n} f(x_i^*)\,\Delta x$",
                "f3", C_FORMULA, 0.42, 28).move_to([0, -3.72, 0])
        f4 = mi(r"$n=4:\ S_4=\ ?\qquad\to\qquad n\to\infty:\ S_n\to 20/3$",
                "f4", C_FORMULA, 0.30, 27).move_to([0, -4.28, 0])
        FORMULA_LIST = [f1, f2, f3, f4]
        phase_formula = {"intro": 0, "bars4": 1, "bars8": 2,
                         "refine": 2, "zoom": 3, "final": 3}

        self.add(leg, lbl_n, lbl_s, lbl_e)
        dynamic = Group(title, plane, num_n, num_s, num_e,
                        *narr_lbls.values(), Group(*FORMULA_LIST))
        self.add(dynamic)

        def apply(t):
            phase, layers, nd, s, err, zoom = state_at(t)
            plane.redraw(t)
            num_n.set_value(nd)
            num_s.set_value("—" if s is None else f"{s:.4f}")
            num_e.set_value("—" if err is None else f"{err:.4f}")
            for key, lb in narr_lbls.items():
                lb.move_to(narr_pos if key == phase else [9, 9, 0])
            hi = phase_formula[phase]
            for i, fm in enumerate(FORMULA_LIST):
                fm.set_opacity(1.0 if i == hi else 0.48)

        apply(0)
        self.play(FadeIn(title), run_time=0.7)
        self.play(FadeIn(Group(*FORMULA_LIST)), run_time=0.3)

        class Timeline(Animation):
            def __init__(self, mobject, **kw):
                super().__init__(mobject, run_time=DURATION, **kw)

            def interpolate_mobject(self, alpha):
                apply(alpha * DURATION)

        self.play(Timeline(dynamic), rate_func=linear)
        apply(DURATION - 1 / config.frame_rate)
        self.wait(0.08)
