#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""牛顿迭代法：用切线一步步把 x²−2=0 的根逼到 √2。

1080x1350 竖屏 / 30fps / 约 21.3s；公式全程固定（mathtext PNG），
只动切线、游标、镜头缩放与纯内存数字；暗色底 #101113，无打字机竖线。

运行：python precheck.py → manim -pql preview_scene.py Newton
      python check_frames.py → manim -pqh newton_scene.py Newton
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

DURATION = 21.33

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
    path = FORMULA_DIR / f"nt_{name}.png"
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
# 数学：f(x)=x²−2，根 √2；牛顿迭代 x_{n+1}=(x_n+2/x_n)/2
# x0=2 → x1=1.5 → x2=17/12≈1.416667 → x3=577/408≈1.414216 → √2
# 误差 0.586 → 0.0858 → 0.00245 → 2.1e-6（每步近似平方）
# ---------------------------------------------------------------------------
RES_W, RES_H = 1000, 720
BG_RGB = (16, 17, 19)
PIX_FONT = ImageFont.truetype(_SANS, 17)
PIX_FONT_B = ImageFont.truetype(_SANS, 22)

PX0, PX1, PY0, PY1 = 100.0, 900.0, 40.0, 680.0
PCX, PCY = (PX0 + PX1) / 2, (PY0 + PY1) / 2
SCALE_WIDE = 300.0
SCALE_ZOOM = 12000.0
# 根点在像素画面中的目标位置（全景 -> 特写）；由它反推 cx/cy，保证永不越界
ROOT_WIDE = (414.0, 639.0)
ROOT_ZOOM = (500.0, 480.0)

SQRT2 = math.sqrt(2.0)
XS = [2.0, 1.5, 17.0 / 12.0, 577.0 / 408.0]
FS = [x * x - 2.0 for x in XS]

PHASES = [
    ("intro",   0.00,  2.20),
    ("guess",   2.20,  5.20),
    ("tangent", 5.20,  9.60),
    ("iterate", 9.60, 14.40),
    ("zoom",   14.40, 18.60),
    ("final",  18.60, DURATION),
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
    return np.asarray(x, dtype=float) ** 2 - 2.0


def tangent_y(x, xi):
    """f(x_i) + f'(x_i)(x−x_i)，f'(x)=2x。"""
    return (xi * xi - 2.0) + 2.0 * xi * (np.asarray(x, dtype=float) - xi)


def state_at(t: float):
    """返回 (phase, level, scale, cx, cy)。level=已画出的切线条数（可为小数）。

    镜头以「根点固定在某个像素位置」的方式推进：先按 scale 插值，再把 cx/cy
    反推出来，使 √2 始终落在 ROOT_WIDE→ROOT_ZOOM 的连线上，绝不会飞出画面。
    """
    phase, prog = phase_info(t)
    if phase in ("intro", "guess"):
        level, p = 0.0, 0.0
    elif phase == "tangent":
        level, p = smooth(prog), 0.0
    elif phase == "iterate":
        level, p = 1.0 + smooth(prog) * 2.0, 0.0
    elif phase == "zoom":
        level, p = 3.0, smooth(prog)
    else:
        level, p = 3.0, 1.0 - smooth(prog)
    scale = SCALE_WIDE + (SCALE_ZOOM - SCALE_WIDE) * p
    rx = ROOT_WIDE[0] + (ROOT_ZOOM[0] - ROOT_WIDE[0]) * p
    ry = ROOT_WIDE[1] + (ROOT_ZOOM[1] - ROOT_WIDE[1]) * p
    # px = PCX+(√2−cx)*scale = rx  =>  cx = √2 − (rx−PCX)/scale
    # py = PCY−(0−cy)*scale   = ry  =>  cy = (ry−PCY)/scale
    cx = SQRT2 - (rx - PCX) / scale
    cy = (ry - PCY) / scale
    return phase, level, scale, cx, cy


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


def readout_at(t: float):
    """返回 (当前 x, f(x), 下一位置 x) 的字符串。"""
    phase, level, _, _, _ = state_at(t)
    if phase == "intro":
        return ("2.000", "2.000", "—")
    if phase == "guess":
        return ("2.000", "2.000", "—")
    if phase == "tangent":
        return ("2.000", "2.000", "%.6f" % XS[1])
    if phase == "iterate":
        i = min(2, int(math.floor(level)))
        return ("%.6f" % XS[i], "%.6f" % max(FS[i], 0.0), "%.6f" % XS[i + 1])
    return ("%.6f" % XS[3], "0.000000", "%.6f" % SQRT2)


class NewtonPlane(ImageMobject):
    def __init__(self, disp_height=4.45, **kwargs):
        super().__init__(np.zeros((RES_H, RES_W, 4), dtype=np.uint8), **kwargs)
        self.scale(disp_height / (RES_H / 100.0))

    def redraw(self, t: float):
        phase, level, scale, cx, cy = state_at(t)
        img = Image.new("RGBA", (RES_W, RES_H), (*BG_RGB, 255))
        d = ImageDraw.Draw(img, "RGBA")

        x_left = cx - (PCX - PX0) / scale
        x_right = cx + (PX1 - PCX) / scale
        y_bottom = cy - (PY1 - PCY) / scale
        y_top = cy + (PCY - PY0) / scale
        step = 0.25 if scale < 1000 else (0.002 if scale < 6000 else 0.0005)

        # 自适应网格
        k0 = int(math.floor(x_left / step)) - 1
        k1 = int(math.ceil(x_right / step)) + 1
        for k in range(k0, k1 + 1):
            xv = k * step
            px = plot_px(xv, 0.0, scale, cx, cy)[0]
            if not (PX0 - 2 <= px <= PX1 + 2):
                continue
            major = abs(xv / (step * 4) - round(xv / (step * 4))) < 1e-6
            d.line([(px, PY0), (px, PY1)],
                   fill=(*C_GRID_DIM, 190 if major else 105), width=1)
        k0 = int(math.floor(y_bottom / step)) - 1
        k1 = int(math.ceil(y_top / step)) + 1
        for k in range(k0, k1 + 1):
            yv = k * step
            py = plot_px(0.0, yv, scale, cx, cy)[1]
            if not (PY0 - 2 <= py <= PY1 + 2):
                continue
            major = abs(yv / (step * 4) - round(yv / (step * 4))) < 1e-6
            d.line([(PX0, py), (PX1, py)],
                   fill=(*C_GRID_DIM, 190 if major else 105), width=1)

        # 坐标轴
        py0 = plot_px(0.0, 0.0, scale, cx, cy)[1]
        if PY0 <= py0 <= PY1:
            d.line([(PX0, py0), (PX1, py0)], fill=(*C_GRID, 215), width=2)
        px0 = plot_px(0.0, 0.0, scale, cx, cy)[0]
        if PX0 <= px0 <= PX1:
            d.line([(px0, PY0), (px0, PY1)], fill=(*C_GRID, 215), width=2)

        # √2 竖直参考线
        p_root = plot_px(SQRT2, 0.0, scale, cx, cy)
        if PX0 - 20 <= p_root[0] <= PX1 + 20:
            draw_dashed(d, (p_root[0], PY0), (p_root[0], PY1), C_ORANGE,
                        width=2, alpha=int(150 + 70 * min(1.0, level)), dash=11, gap=8)

        # 抛物线 y=x²−2（只画视口内的区段）
        xs = np.linspace(x_left - 0.02, x_right + 0.02, 900)
        ys = f_val(xs)
        seg = []
        ymargin = 0.06 * (y_top - y_bottom)
        for xv, yv in zip(xs, ys):
            if y_bottom - ymargin <= yv <= y_top + ymargin:
                seg.append(plot_px(float(xv), float(yv), scale, cx, cy))
            else:
                if len(seg) >= 2:
                    d.line(seg, fill=(*C_CYAN, 255), width=3)
                seg = []
        if len(seg) >= 2:
            d.line(seg, fill=(*C_CYAN, 255), width=3)

        # 切线 + 竖直投影 + 轴上的落点
        tangent_cols = [C_CYAN, C_RED, C_ORANGE]
        for i in range(min(3, int(math.ceil(level)))):
            a = float(np.clip(level - i, 0.0, 1.0))
            if a <= 0.01:
                continue
            xi = XS[i]
            xn = XS[i + 1]
            col = tangent_cols[i]
            q = plot_px(xi, FS[i], scale, cx, cy)
            z = plot_px(xi, 0.0, scale, cx, cy)
            if PX0 - 60 <= q[0] <= PX1 + 60:
                draw_dashed(d, z, q, col, width=1, alpha=int(150 * a), dash=7, gap=6)
                r = 6 if i < 2 else 7
                d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r],
                          fill=(*col, int(255 * a)), outline=(*BG_RGB, 255), width=1)

            # 切线向两侧稍延长
            dx = xi - xn
            xa, xb = xn - 0.10 * dx, xi + 0.08 * dx
            ys_seg = tangent_y(np.linspace(xa, xb, 400), xi)
            seg = []
            for xv, yv in zip(np.linspace(xa, xb, 400), ys_seg):
                if y_bottom - ymargin <= yv <= y_top + ymargin:
                    seg.append(plot_px(float(xv), float(yv), scale, cx, cy))
                else:
                    if len(seg) >= 2:
                        d.line(seg, fill=(*col, int(240 * a)), width=3)
                    seg = []
            if len(seg) >= 2:
                d.line(seg, fill=(*col, int(240 * a)), width=3)

            # 轴上落点 x_{n+1}
            zn = plot_px(xn, 0.0, scale, cx, cy)
            if PX0 - 20 <= zn[0] <= PX1 + 20:
                rr = 7
                d.ellipse([zn[0] - rr, zn[1] - rr, zn[0] + rr, zn[1] + rr],
                          outline=(*C_ORANGE, int(255 * a)), width=3)

        # 起点/根处的标签
        x0p = plot_px(2.0, FS[0], scale, cx, cy)
        if PX0 - 40 <= x0p[0] <= PX1 + 40 and PY0 - 40 <= x0p[1] <= PY1 + 40:
            d.text((x0p[0] + 12, x0p[1] - 12), "x0=2", font=PIX_FONT_B,
                   fill=(*C_CYAN, 240))
        if PX0 - 40 <= p_root[0] <= PX1 + 40:
            d.text((p_root[0] + 10, PY0 + 14), "sqrt(2)", font=PIX_FONT_B,
                   fill=(*C_ORANGE, 245))

        # 斜率三角形：让「下降 2、前进 0.5」一眼看懂
        if phase == "tangent" and level > 0.35:
            a = min(1.0, (level - 0.35) / 0.4)
            p_top = plot_px(2.0, FS[0], scale, cx, cy)
            p_run = plot_px(1.5, FS[0], scale, cx, cy)
            p_end = plot_px(1.5, 0.0, scale, cx, cy)
            d.line([p_top, p_run], fill=(*C_ORANGE, int(205 * a)), width=2)
            d.line([p_run, p_end], fill=(*C_ORANGE, int(205 * a)), width=2)
            d.text(((p_top[0] + p_run[0]) / 2 - 18, p_top[1] + 6), "run 0.5",
                   font=PIX_FONT, fill=(*C_ORANGE, int(215 * a)))
            d.text((p_run[0] + 6, (p_run[1] + p_end[1]) / 2 - 8), "rise 2",
                   font=PIX_FONT, fill=(*C_ORANGE, int(215 * a)))
            d.text((PX0 + 14, PY0 + 14), "SLOPE f'(2) = 4", font=PIX_FONT_B,
                   fill=(*C_ORANGE, int(235 * a)))

        # 曲线标签
        lx = PX1 - 190
        d.text((lx, PY0 + 14), "f(x) = x^2 - 2", font=PIX_FONT,
               fill=(*C_CYAN, 235))

        self.pixel_array[:] = np.asarray(img)


class Newton(Scene):
    def construct(self):
        # 标题：双语、整体淡入后常亮、无打字机竖线
        cn_title = cn_text("牛顿迭代法", 50, C_TEXT, 0.30).move_to([0, 4.68, 0])
        en_title = text_img("N E W T O N ' S   M E T H O D",
                            19, C_CYAN, 0.10).move_to([0, 4.37, 0])
        watermark = text_img("AIMaker-Lab", 17, C_GRID, 0.09).move_to([3.05, 4.68, 0])
        title = Group(cn_title, en_title, watermark)

        leg = Group(
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_CYAN, stroke_width=3),
                  text_img("CURVE  f=x^2-2", 21, C_CYAN, 0.13)).arrange(RIGHT, buff=0.06),
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_RED, stroke_width=3),
                  text_img("TANGENT  STEP 2", 21, C_RED, 0.13)).arrange(RIGHT, buff=0.06),
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_ORANGE, stroke_width=3),
                  text_img("ROOT  sqrt(2)", 21, C_ORANGE, 0.13)).arrange(RIGHT, buff=0.06),
        ).arrange(RIGHT, buff=0.12).move_to([0, 4.02, 0])

        plane = NewtonPlane(disp_height=4.45).move_to([0, 1.55, 0])

        lbl_x = cn_text("当前 x_n", 26, C_TEXT, 0.21).move_to([-2.20, -0.94, 0])
        lbl_f = cn_text("f(x_n)", 26, C_CYAN, 0.21).move_to([0, -0.94, 0])
        lbl_n = cn_text("下一位置 x_{n+1}", 26, C_ORANGE, 0.21).move_to([2.20, -0.94, 0])
        num_x = PixelNumber("2.000", 6, M_TEXT, 38, nchars=9).set(height=0.27).move_to([-2.20, -1.24, 0])
        num_f = PixelNumber("2.000", 6, M_CYAN, 38, nchars=9).set(height=0.27).move_to([0, -1.24, 0])
        num_n = PixelNumber("—", 6, M_ORANGE, 38, nchars=9).set(height=0.27).move_to([2.20, -1.24, 0])

        NARR = [
            ("intro",   "求 x²−2=0 的正根：曲线穿过 x 轴的那一点，就是 √2，先随便猜一个起点", C_TEXT),
            ("guess",   "取 x₀=2：站到曲线上的 (2, 2)，目标是顺着曲线滑到 x 轴上的根", C_CYAN),
            ("tangent", "在 x₀ 处作切线：斜率 f'(2)=4，下降 2 只需前进 0.5，切线交轴于 x₁=1.5", C_ORANGE),
            ("iterate", "重复同一步：在 x₁ 作切线得 x₂=1.41667，再作一次得 x₃=1.414216", C_RED),
            ("zoom",    "把根附近放大：x₂ 还差 0.0025，x₃ 已经准到小数点后六位，误差被平方", C_ORANGE),
            ("final",   "牛顿迭代每次用切线替代曲线：误差从 0.586 一路平方到 10⁻⁶ 量级", C_TEXT),
        ]
        narr_pos = [0, -1.64, 0]
        narr_lbls = {}
        for key, s, col in NARR:
            lb = cn_text(s, 26, col, 0.22).move_to(narr_pos)
            lb.move_to([9, 9, 0])
            narr_lbls[key] = lb

        f1 = mi(r"$f(x)=x^2-2,\qquad f(\sqrt{2})=0$",
                "f1", C_FORMULA, 0.34, 28).move_to([0, -2.14, 0])
        f2 = mi(r"$x_{n+1}=x_n-\frac{f(x_n)}{f'(x_n)}$",
                "f2", C_FORMULA, 0.48, 28).move_to([0, -2.70, 0])
        f3 = mi(r"$f'(x)=2x\ \Rightarrow\ x_{n+1}=\frac{1}{2}\left(x_n+\frac{2}{x_n}\right)$",
                "f3", C_FORMULA, 0.46, 28).move_to([0, -3.26, 0])
        f4 = mi(r"$2\ \to\ 1.5\ \to\ 1.41667\ \to\ 1.414216$",
                "f4", C_FORMULA, 0.34, 30).move_to([0, -3.82, 0])
        f5 = mi(r"$\sqrt{2}=1.41421356\ldots\qquad |e_{n+1}|\approx C\,|e_n|^2$",
                "f5", C_FORMULA, 0.38, 27).move_to([0, -4.36, 0])
        FORMULA_LIST = [f1, f2, f3, f4, f5]
        phase_formula = {"intro": 0, "guess": 0, "tangent": 1,
                         "iterate": 2, "zoom": 3, "final": 4}

        self.add(leg, lbl_x, lbl_f, lbl_n)
        dynamic = Group(title, plane, num_x, num_f, num_n,
                        *narr_lbls.values(), Group(*FORMULA_LIST))
        self.add(dynamic)

        def apply(t):
            phase, level, scale, cx, cy = state_at(t)
            sx, fx, nx = readout_at(t)
            num_x.set_value(sx)
            num_f.set_value(fx)
            num_n.set_value(nx)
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
