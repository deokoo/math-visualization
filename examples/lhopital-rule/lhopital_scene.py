#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""洛必达法则：0/0 型极限 = 两条曲线在交点处切线斜率之比。

1080x1350 竖屏 / 30fps / 约 21.3s；公式全程固定（mathtext PNG），
只动游标、局部放大、切线与纯内存数字；暗色底 #101113，无打字机竖线。

运行：python precheck.py → manim -pql preview_scene.py Lhopital
      python check_frames.py → manim -pqh lhopital_scene.py Lhopital
      python add_bgm.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
from PIL import Image, ImageDraw, ImageFont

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

DURATION = 21.26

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
    path = FORMULA_DIR / f"lh_{name}.png"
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
    img = Image.new("RGBA", (1900, 220), (0, 0, 0, 0))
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
# 数学：f(x)=sqrt(x)-1，g(x)=x-1，a=1，f(1)=g(1)=0
# f'(x)=1/(2 sqrt x)，g'(x)=1，f'(1)/g'(1)=1/2
# 交叉验证：(sqrt x - 1)/(x - 1) = 1/(sqrt x + 1) -> 1/2
# ---------------------------------------------------------------------------
RES_W, RES_H = 1000, 720
BG_RGB = (16, 17, 19)
PIX_FONT = ImageFont.truetype(_SANS, 17)
PIX_FONT_B = ImageFont.truetype(_SANS, 22)

PX0, PX1, PY0, PY1 = 120.0, 880.0, 30.0, 690.0
PCX, PCY = (PX0 + PX1) / 2, (PY0 + PY1) / 2
SCALE_WIDE = 230.0
SCALE_ZOOM = 620.0
CENTER_WIDE = (1.25, 0.25)
CENTER_ZOOM = (1.00, 0.00)

PHASES = [
    ("intro",    0.00,  1.80),
    ("approach", 1.80,  6.40),
    ("zoom",     6.40, 10.60),
    ("tangent", 10.60, 14.60),
    ("equation",14.60, 18.80),
    ("final",   18.80, DURATION),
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
    return np.sqrt(np.maximum(np.asarray(x, dtype=float), 1e-12)) - 1.0


def g_val(x):
    return np.asarray(x, dtype=float) - 1.0


def fp_val(x):
    return 1.0 / (2.0 * np.sqrt(np.maximum(np.asarray(x, dtype=float), 1e-12)))


def fg_ratio(x: float) -> float:
    return 0.5 if abs(x - 1.0) < 1e-9 else 1.0 / (math.sqrt(max(float(x), 1e-12)) + 1.0)


def state_at(t: float):
    """返回 (phase, x_cur, scale, cx, cy, tan_alpha, fg, fp)。"""
    phase, prog = phase_info(t)
    if phase == "intro":
        x_cur, scale, tan_a = 2.60, SCALE_WIDE, 0.0
        cx, cy = CENTER_WIDE
    elif phase == "approach":
        x_cur = 2.60 - 1.57 * smooth(prog)
        scale, tan_a = SCALE_WIDE, 0.0
        cx, cy = CENTER_WIDE
    elif phase == "zoom":
        p = smooth(prog)
        x_cur = 1.03 - 0.03 * p
        scale = SCALE_WIDE + (SCALE_ZOOM - SCALE_WIDE) * p
        cx = CENTER_WIDE[0] + (CENTER_ZOOM[0] - CENTER_WIDE[0]) * p
        cy = CENTER_WIDE[1] + (CENTER_ZOOM[1] - CENTER_WIDE[1]) * p
        tan_a = p
    elif phase == "tangent":
        x_cur, scale, tan_a = 1.0, SCALE_ZOOM, 1.0
        cx, cy = CENTER_ZOOM
    elif phase == "equation":
        p = smooth(prog)
        x_cur = 1.28 - 0.25 * p
        scale = SCALE_ZOOM - (SCALE_ZOOM - SCALE_WIDE) * p
        cx = CENTER_ZOOM[0] + (CENTER_WIDE[0] - CENTER_ZOOM[0]) * p
        cy = CENTER_ZOOM[1] + (CENTER_WIDE[1] - CENTER_ZOOM[1]) * p
        tan_a = 1.0 - p
    else:
        x_cur, scale, tan_a = 1.02, SCALE_WIDE, 0.0
        cx, cy = CENTER_WIDE
    return phase, x_cur, scale, cx, cy, tan_a, fg_ratio(x_cur), fp_val(x_cur)


def plot_px(x: float, y: float, scale: float, cx: float, cy: float):
    return (PCX + (x - cx) * scale, PCY - (y - cy) * scale)


def draw_dashed(d, p0, p1, color, width=1, alpha=190, dash=9, gap=7):
    x0, y0 = p0
    x1, y1 = p1
    length = math.hypot(x1 - x0, y1 - y0)
    if length < 1e-6:
        return
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    s = 0.0
    while s < length:
        e = min(s + dash, length)
        d.line([(x0 + ux * s, y0 + uy * s), (x0 + ux * e, y0 + uy * e)],
               fill=(*color, alpha), width=width)
        s += dash + gap


class LhopitalPlane(ImageMobject):
    def __init__(self, disp_height=4.45, **kwargs):
        super().__init__(np.zeros((RES_H, RES_W, 4), dtype=np.uint8), **kwargs)
        self.scale(disp_height / (RES_H / 100.0))

    def redraw(self, t: float):
        phase, x_cur, scale, cx, cy, tan_a, fg, fp = state_at(t)
        img = Image.new("RGBA", (RES_W, RES_H), (*BG_RGB, 255))
        d = ImageDraw.Draw(img, "RGBA")

        # 自适应网格：放大时每 0.1 一格，全景时每 0.25 一格
        step = 0.1 if scale > 420 else 0.25
        x_left = cx - (PCX - PX0) / scale
        x_right = cx + (PX1 - PCX) / scale
        y_bottom = cy - (PY1 - PCY) / scale
        y_top = cy + (PCY - PY0) / scale
        k0 = int(math.floor(x_left / step)) - 1
        k1 = int(math.ceil(x_right / step)) + 1
        for k in range(k0, k1 + 1):
            xv = k * step
            px = plot_px(xv, 0.0, scale, cx, cy)[0]
            major = abs(xv / (step * 4) - round(xv / (step * 4))) < 1e-6
            d.line([(px, PY0), (px, PY1)],
                   fill=(*C_GRID_DIM, 190 if major else 105), width=1)
        k0 = int(math.floor(y_bottom / step)) - 1
        k1 = int(math.ceil(y_top / step)) + 1
        for k in range(k0, k1 + 1):
            yv = k * step
            py = plot_px(0.0, yv, scale, cx, cy)[1]
            major = abs(yv / (step * 4) - round(yv / (step * 4))) < 1e-6
            d.line([(PX0, py), (PX1, py)],
                   fill=(*C_GRID_DIM, 190 if major else 105), width=1)

        # 坐标轴
        y_zero = plot_px(0.0, 0.0, scale, cx, cy)[1]
        d.line([(PX0, y_zero), (PX1, y_zero)], fill=(*C_GRID, 215), width=2)
        x_zero = plot_px(0.0, 0.0, scale, cx, cy)[0]
        if PX0 < x_zero < PX1:
            d.line([(x_zero, PY0), (x_zero, PY1)], fill=(*C_GRID, 215), width=2)

        # x=1 处竖直标记（0/0 发生处）
        px1 = plot_px(1.0, 0.0, scale, cx, cy)[0]
        draw_dashed(d, (px1, PY0), (px1, PY1), C_ORANGE, width=2,
                    alpha=int(160 + 60 * tan_a), dash=11, gap=8)

        # 两条曲线
        xs = np.linspace(max(0.001, x_left - 0.02), x_right + 0.02, 700)
        for vals, col in ((f_val(xs), C_CYAN), (g_val(xs), C_RED)):
            pts = [plot_px(float(x), float(y), scale, cx, cy)
                   for x, y in zip(xs, vals)]
            d.line(pts, fill=(*col, 255), width=3)

        # 局部放大阶段的切线：y=0.5(x-1) 与 y=1(x-1)
        if tan_a > 0.01:
            a = int(235 * tan_a)
            for slope, col in ((0.5, C_CYAN), (1.0, C_RED)):
                xa, xb = 1.0 - 1.2, 1.0 + 1.2
                p0 = plot_px(xa, slope * (xa - 1.0), scale, cx, cy)
                p1 = plot_px(xb, slope * (xb - 1.0), scale, cx, cy)
                draw_dashed(d, p0, p1, col, width=2, alpha=a, dash=16, gap=9)
            d.text((PX0 + 14, PY0 + 14), "TANGENT SLOPES   f'=0.500   g'=1.000",
                   font=PIX_FONT_B, fill=(*C_ORANGE, int(255 * tan_a)))

            # 斜率三角形：水平 run 与竖直 rise 让「斜率=升/跑」一眼看懂
            if tan_a > 0.72:
                for slope, yoff in ((0.5, 0.0), (1.0, -0.055)):
                    xa, xb = 1.03, 1.31
                    ya = slope * (xa - 1.0) + yoff
                    yb = slope * (xb - 1.0) + yoff
                    p0 = plot_px(xa, ya, scale, cx, cy)
                    p1 = plot_px(xb, ya, scale, cx, cy)
                    p2 = plot_px(xb, yb, scale, cx, cy)
                    d.line([p0, p1], fill=(*C_ORANGE, 205), width=2)
                    d.line([p1, p2], fill=(*C_ORANGE, 205), width=2)
                    d.text(((p0[0] + p1[0]) / 2 - 14, p0[1] + 5), "run",
                           font=PIX_FONT, fill=(*C_ORANGE, 215))
                    d.text((p1[0] + 6, (p1[1] + p2[1]) / 2 - 8), "rise",
                           font=PIX_FONT, fill=(*C_ORANGE, 215))

        # (1,0) 交点高亮
        q = plot_px(1.0, 0.0, scale, cx, cy)
        d.ellipse([q[0] - 8, q[1] - 8, q[0] + 8, q[1] + 8],
                  outline=(*C_ORANGE, 245), width=3)
        d.text((q[0] + 12, q[1] - 26), "(1,0)", font=PIX_FONT,
               fill=(*C_ORANGE, 235))

        # 游标与曲线上的点
        if phase != "tangent":
            cursor_x = plot_px(x_cur, 0.0, scale, cx, cy)[0]
            draw_dashed(d, (cursor_x, PY0), (cursor_x, PY1),
                        C_TEXT, width=1, alpha=150, dash=7, gap=7)
            for val, col in ((f_val(x_cur), C_CYAN), (g_val(x_cur), C_RED)):
                p = plot_px(x_cur, val, scale, cx, cy)
                d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6],
                          fill=(*col, 255), outline=(*BG_RGB, 255), width=1)
            d.text((PX0 + 14, PY0 + 12), "x = %.3f" % x_cur,
                   font=PIX_FONT_B, fill=(*C_TEXT, 235))
            if phase in ("approach", "zoom"):
                d.text((PX0 + 14, PY0 + 44), "SUBSTITUTE  ->  0/0",
                       font=PIX_FONT, fill=(*C_ORANGE, 225))

        # 曲线标签固定在右侧可见处
        lx = PX1 - 186
        d.text((lx, PY0 + 14), "f(x) = sqrt(x) - 1", font=PIX_FONT,
               fill=(*C_CYAN, 235))
        d.text((lx, PY0 + 40), "g(x) = x - 1", font=PIX_FONT,
               fill=(*C_RED, 235))

        self.pixel_array[:] = np.asarray(img)


class Lhopital(Scene):
    def construct(self):
        # 标题：双语、整体淡入后常亮、无打字机竖线
        cn_title = cn_text("洛必达法则", 50, C_TEXT, 0.30).move_to([0, 4.68, 0])
        en_title = text_img("L ' H O P I T A L   R U L E",
                            18, C_CYAN, 0.10).move_to([0, 4.37, 0])
        watermark = text_img("AIMaker-Lab", 17, C_GRID, 0.09).move_to([3.05, 4.68, 0])
        title = Group(cn_title, en_title, watermark)

        leg = Group(
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_CYAN, stroke_width=3),
                  text_img("NUMERATOR  f", 21, C_CYAN, 0.13)).arrange(RIGHT, buff=0.06),
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_RED, stroke_width=3),
                  text_img("DENOMINATOR  g", 21, C_RED, 0.13)).arrange(RIGHT, buff=0.06),
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_ORANGE, stroke_width=3),
                  text_img("X = 1  WHERE  0/0", 21, C_ORANGE, 0.13)).arrange(RIGHT, buff=0.06),
        ).arrange(RIGHT, buff=0.12).move_to([0, 4.02, 0])

        plane = LhopitalPlane(disp_height=4.45).move_to([0, 1.55, 0])

        lbl_x = cn_text("当前 x", 26, C_TEXT, 0.21).move_to([-2.10, -0.94, 0])
        lbl_fg = cn_text("f/g 比值", 26, C_CYAN, 0.21).move_to([0, -0.94, 0])
        lbl_fp = cn_text("f'/g' 比值", 26, C_RED, 0.21).move_to([2.10, -0.94, 0])
        num_x = PixelNumber("—", 3, M_TEXT, 40, nchars=8).set(height=0.28).move_to([-2.10, -1.24, 0])
        num_fg = PixelNumber("—", 3, M_CYAN, 40, nchars=8).set(height=0.28).move_to([0, -1.24, 0])
        num_fp = PixelNumber("—", 3, M_RED, 40, nchars=8).set(height=0.28).move_to([2.10, -1.24, 0])

        NARR = [
            ("intro",    "两条曲线都经过 x=1 处的同一点：直接代入得到 0/0，一个未定式", C_TEXT),
            ("approach", "让 x 从右侧逼近 1：分子分母同时趋零，比值却悄悄走向 0.500", C_CYAN),
            ("zoom",     "把交点放大：在这么小的尺度上，曲线几乎就是各自的切线", C_ORANGE),
            ("tangent",  "切线斜率 f'(1)=0.500、g'(1)=1.000，斜率之比正好是 0.500", C_ORANGE),
            ("equation", "洛必达法则：0/0 型极限，改看导数之比的极限", C_TEXT),
            ("final",    "极限是 1/2；有理化得到的 1/(根号x+1) 也给出同一个答案", C_TEXT),
        ]
        narr_pos = [0, -1.64, 0]
        narr_lbls = {}
        for key, s, col in NARR:
            lb = cn_text(s, 26, col, 0.22).move_to(narr_pos)
            lb.move_to([9, 9, 0])
            narr_lbls[key] = lb

        f1 = mi(r"$\lim_{x\to 1}\frac{\sqrt{x}-1}{x-1}=\frac{0}{0}$",
                "f1", C_FORMULA, 0.44, 28).move_to([0, -2.14, 0])
        f2 = mi(r"$f'(x)=\frac{1}{2\sqrt{x}},\qquad g'(x)=1$",
                "f2", C_FORMULA, 0.42, 28).move_to([0, -2.68, 0])
        f3 = mi(r"$\lim_{x\to 1}\frac{f(x)}{g(x)}=\lim_{x\to 1}\frac{f'(x)}{g'(x)}$",
                "f3", C_FORMULA, 0.46, 28).move_to([0, -3.24, 0])
        f4 = mi(r"$\lim_{x\to 1}\frac{1}{2\sqrt{x}}=\frac{1}{2}$",
                "f4", C_FORMULA, 0.44, 28).move_to([0, -3.80, 0])
        f5 = mi(r"$\frac{\sqrt{x}-1}{x-1}=\frac{1}{\sqrt{x}+1}\ \ (x\neq 1)$",
                "f5", C_FORMULA, 0.44, 27).move_to([0, -4.34, 0])
        FORMULA_LIST = [f1, f2, f3, f4, f5]
        phase_formula = {"intro": 0, "approach": 0, "zoom": 1,
                         "tangent": 1, "equation": 2, "final": 3}

        self.add(leg, lbl_x, lbl_fg, lbl_fp)
        dynamic = Group(title, plane, num_x, num_fg, num_fp,
                        *narr_lbls.values(), Group(*FORMULA_LIST))
        self.add(dynamic)

        def apply(t):
            phase, x_cur, scale, cx, cy, tan_a, fg, fp = state_at(t)
            num_x.set_value("%.3f" % x_cur)
            num_fg.set_value("%.3f" % fg)
            num_fp.set_value("%.3f" % fp)
            plane.redraw(t)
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
