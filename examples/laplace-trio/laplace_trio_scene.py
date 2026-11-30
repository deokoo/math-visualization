#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Manim 数学动画：拉普拉斯算子与三大方程（复刻参考视频）
  Laplace / heat / wave：三格并排 → 依次特写 → 回到三格。

与系列前作同风格：
  - 1080x1350 竖屏、30fps、约 22.3s
  - 公式全程固定（mathtext 预渲染 PNG），只动曲面 / 等高线 / 参数
  - 无 LaTeX；暗色底 #101113；青绿网格曲面 + 橙/灰等高线底面
  - 顶部中文主题 + 英文标题，整体淡入后常亮，无打字机竖线
  - 品牌水印 AIMaker-Lab

运行：
    python precheck.py
    manim -pql preview_scene.py LaplaceTrio
    python check_frames.py
    manim -pqh laplace_trio_scene.py LaplaceTrio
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
RES_W, RES_H = 1080, 1350
BG_RGB = (16, 17, 19)

C_TEXT = (236, 232, 220)
C_GRID = (104, 110, 114)
C_GRID_DIM = (66, 70, 74)
C_CYAN = (74, 214, 200)
C_RED = (232, 96, 82)
C_ORANGE = (238, 148, 72)

M_CYAN = "#4AD6C8"
M_TEXT = "#ECE8DC"

_SERIF = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSerif.ttf")
_SANS = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf")

PIX_LABEL = ImageFont.truetype(_SANS, 25)
PIX_LABEL_BIG = ImageFont.truetype(_SANS, 34)
PIX_FORMULA = ImageFont.truetype(_SANS, 30)
PIX_FORMULA_BIG = ImageFont.truetype(_SANS, 42)
PIX_CN = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 28)

# ---------------------------------------------------------------------------
# 无 LaTeX 公式预渲染（matplotlib mathtext → PNG）
# ---------------------------------------------------------------------------
_MATH_CACHE: dict[tuple, Image.Image] = {}


def math_png(expr: str, px: int) -> Image.Image:
    key = (expr, px)
    if key in _MATH_CACHE:
        return _MATH_CACHE[key]
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig = Figure(figsize=(7.0, 1.2), dpi=180)
    fig.patch.set_alpha(0.0)
    canvas = FigureCanvasAgg(fig)
    fig.text(0.01, 0.5, expr, fontsize=px,
             color="#ECE8DC", ha="left", va="center")
    canvas.draw()
    arr = np.asarray(canvas.buffer_rgba()).copy()
    im = Image.fromarray(arr, mode="RGBA")
    bbox = im.getchannel("A").getbbox()
    im = im.crop(bbox) if bbox else Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    _MATH_CACHE[key] = im
    return im


FORMULAS = {
    "laplace": math_png(r"$\nabla^2 u=0$", 30),
    "heat": math_png(r"$\nabla^2 u=\frac{\partial u}{\partial t}$", 30),
    "wave": math_png(r"$\nabla^2 u=\frac{\partial^2 u}{\partial t^2}$", 30),
}


def paste_formula(img: Image.Image, key: str, center_x: int, top_y: int,
                  height: int, alpha: int = 255):
    src = FORMULAS[key]
    scale = height / src.height
    w = max(1, int(src.width * scale))
    h = max(1, int(src.height * scale))
    tile = src.resize((w, h), Image.Resampling.LANCZOS)
    if alpha < 255:
        tile = tile.copy()
        a = tile.getchannel("A").point(lambda v: v * alpha // 255)
        tile.putalpha(a)
    img.alpha_composite(tile, (int(center_x - w / 2), int(top_y)))


def text_img(text: str, px: int, color=C_TEXT, height=0.3) -> ImageMobject:
    img = Image.new("RGBA", (1600, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(_SERIF, px)
    d.text((20, 20), text, font=font, fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


def cn_text(text: str, px: int, color=C_TEXT, height=0.3) -> ImageMobject:
    img = Image.new("RGBA", (1900, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", px)
    d.text((20, 16), text, font=font, fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


# ---------------------------------------------------------------------------
# 分镜时间轴（场景内时间；成片约晚 1s 因片头淡入）
# ---------------------------------------------------------------------------
PHASES = [
    ("trio",    0.00, 3.40),
    ("laplace", 3.40, 8.60),
    ("heat",    8.60, 13.80),
    ("wave",   13.80, 19.00),
    ("return", 19.00, DURATION),
]

NARR = [
    ("trio",    "同一个拉普拉斯算子写出三种命运：稳态、扩散与振动", C_TEXT),
    ("laplace", "u_xx+u_yy=0 没有时间项：曲面像绷紧的膜，处处曲率平衡", C_CYAN),
    ("heat",    "u_t=u_xx+u_yy 只有一阶时间：热量从峰值向外抹平", C_ORANGE),
    ("wave",    "u_tt=u_xx+u_yy 带二阶时间：扰动往返传播，形成驻波环", C_CYAN),
    ("return",  "三行方程只差时间导数的阶数，却决定完全不同的世界", C_TEXT),
]


def phase_info(t: float):
    for name, t0, t1 in PHASES:
        if t < t1:
            return name, float(np.clip((t - t0) / (t1 - t0), 0.0, 1.0))
    return "return", 1.0


def smooth(x: float) -> float:
    x = float(np.clip(x, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


def zoom_weight(t: float) -> float:
    """0=三格并排，1=特写单格。"""
    name, prog = phase_info(t)
    if name == "trio":
        return 0.0
    if name == "return":
        return 1.0 - smooth(prog)
    return 1.0


def active_kind(t: float):
    name, _ = phase_info(t)
    if name in ("laplace", "heat", "wave"):
        return name
    return None


def z_value(kind: str, x: float, y: float, t: float) -> float:
    r2 = x * x + y * y
    if kind == "laplace":
        return 0.36 * (x * x - y * y)
    if kind == "heat":
        # 热核：峰值随时间降低、扩散半径增大
        tau = 0.55 + 0.85 * (t % 7.0) / 7.0
        return 0.95 * math.exp(-r2 / (0.35 + 0.55 * tau)) / (1.0 + 0.9 * tau)
    # wave：径向驻波环
    r = math.sqrt(r2)
    return 0.52 * math.cos(4.6 * r - 2.8 * t) * math.exp(-0.55 * r2)


def draw_surface(img: Image.Image, kind: str, cx: float, cy: float,
                 w: float, h: float, t: float, alpha: int):
    """青绿网格曲面：斜投影 + depth 透明度；底面画等高线。"""
    d = ImageDraw.Draw(img, "RGBA")
    a = 0.62 + 0.028 * t
    ca, sa = math.cos(a), math.sin(a)
    n = 27
    span = 1.18
    xs = np.linspace(-span, span, n)
    ys = np.linspace(-span, span, n)
    sx_scale = w / 2.75
    sy_scale = h / 2.75

    def proj(x, y, z):
        X = x * ca - y * sa
        Y = x * sa + y * ca
        return (cx + X * sx_scale,
                cy + Y * sy_scale * 0.46 - z * h * 0.36)

    # 底面等高线（Laplace 双曲线 / heat & wave 同心圆）
    base_z = -0.02
    cont_color = C_ORANGE if kind == "heat" else C_GRID
    for level in (0.18, 0.34, 0.52, 0.72, 0.94):
        pts = []
        if kind == "laplace":
            for sgn in (-1, 1):
                seg = []
                for i in range(121):
                    xx = -span + 2 * span * i / 120
                    yy2 = xx * xx - level
                    if yy2 < 0:
                        continue
                    yy = sgn * math.sqrt(yy2)
                    if abs(yy) > span:
                        continue
                    seg.append(proj(xx, yy, base_z))
                if len(seg) > 1:
                    pts.append(seg)
        else:
            seg = []
            rr = level * 1.12
            for i in range(121):
                th = 2 * math.pi * i / 120
                xx, yy = rr * math.cos(th), rr * math.sin(th)
                if abs(xx) <= span and abs(yy) <= span:
                    seg.append(proj(xx, yy, base_z))
            if len(seg) > 1:
                pts.append(seg)
        for seg in pts:
            d.line(seg,
                   fill=(*cont_color, int(alpha * (0.82 if kind == "heat" else 0.55))),
                   width=2 if kind == "heat" else 1)

    # 底面边框（斜投影菱形）
    corners = [proj(-span, -span, base_z), proj(span, -span, base_z),
               proj(span, span, base_z), proj(-span, span, base_z)]
    d.line(corners + [corners[0]], fill=(*C_GRID_DIM, alpha), width=1)

    # 曲面网格：每行/每列一条折线，越靠前越亮
    Z = np.array([[z_value(kind, float(x), float(y), t) for y in ys] for x in xs])
    P = np.empty((n, n, 2), dtype=float)
    Ydepth = np.empty((n, n), dtype=float)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            X = x * ca - y * sa
            Y = x * sa + y * ca
            P[i, j] = (cx + X * sx_scale,
                       cy + Y * sy_scale * 0.46 - Z[i, j] * h * 0.36)
            Ydepth[i, j] = Y

    # 半透明青绿填充（隔格绘制，兼顾质感与性能）
    fill_a = int(alpha * 0.17)
    for i in range(0, n - 1, 2):
        for j in range(0, n - 1, 2):
            d.polygon([tuple(P[i, j]), tuple(P[i + 1, j]),
                       tuple(P[i + 1, j + 1]), tuple(P[i, j + 1])],
                      fill=(*C_CYAN, fill_a))

    for i in range(n):
        depth = float(np.mean(Ydepth[i, :]))
        a_line = int(alpha * (0.40 + 0.55 * (depth + span) / (2 * span)))
        d.line([tuple(p) for p in P[i]], fill=(*C_CYAN, a_line), width=1)
    for j in range(n):
        depth = float(np.mean(Ydepth[:, j]))
        a_line = int(alpha * (0.40 + 0.55 * (depth + span) / (2 * span)))
        d.line([tuple(p) for p in P[:, j]], fill=(*C_CYAN, a_line), width=1)


def render_frame(t: float) -> Image.Image:
    img = Image.new("RGBA", (RES_W, RES_H), (*BG_RGB, 255))
    d = ImageDraw.Draw(img, "RGBA")
    zw = zoom_weight(t)
    kind = active_kind(t)

    # 三格底稿（淡出）
    if zw < 0.995:
        a3 = int(255 * (1 - zw))
        for x in (360, 720):
            d.line([(x, 300), (x, 780)], fill=(*C_GRID_DIM, a3), width=1)
        for i, k in enumerate(("laplace", "heat", "wave")):
            cx = 180 + i * 360
            d.text((cx - 52, 286), {"laplace": "Laplace", "heat": "heat",
                                    "wave": "wave"}[k],
                   font=PIX_LABEL, fill=(*C_TEXT, a3))
            draw_surface(img, k, cx, 520, 268, 250, t, a3)
            paste_formula(img, k, cx, 700, 40, a3)

    # 单格特写（淡入）
    if zw > 0.005 and kind is not None:
        a1 = int(255 * zw)
        d.text((RES_W // 2 - 60, 300),
               {"laplace": "Laplace", "heat": "heat", "wave": "wave"}[kind],
               font=PIX_LABEL_BIG, fill=(*C_TEXT, a1))
        draw_surface(img, kind, RES_W // 2, 660, 620, 500, t, a1)
        paste_formula(img, kind, RES_W // 2, 970, 62, a1)

    # 中文讲述行（底部固定位置，按阶段切换）
    name, _ = phase_info(t)
    _, text, col = next(n for n in NARR if n[0] == name)
    d.text((RES_W // 2 - 320, 1090), text, font=PIX_CN, fill=(*col, 255))

    # 底部固定公式链（三条）
    for i, k in enumerate(("laplace", "heat", "wave")):
        y = 1170 + i * 52
        highlight = (kind == k) or (kind is None and zw < 0.5 and i == 0)
        paste_formula(img, k, RES_W // 2, y, 34,
                      255 if highlight else 110)
    return img


BASE_IMG = render_frame(0.0)


class LaplaceTrioPlane(ImageMobject):
    def __init__(self):
        super().__init__(np.asarray(BASE_IMG).copy())
        # ImageMobject 默认按 100px/unit 解释，须缩放到 8×10 的 Manim 画幅
        self.scale(config.frame_height / self.height)

    def redraw(self, t: float):
        self.pixel_array[:] = np.asarray(render_frame(t))


class LaplaceTrio(Scene):
    def construct(self):
        cn_title = cn_text("拉普拉斯算子与三大方程", 49, C_TEXT, 0.28).move_to([0, 4.68, 0])
        en_title = text_img("L A P L A C E   T R I O   /   H A R M O N I C   H E A T   W A V E",
                            17, C_CYAN, 0.10).move_to([0, 4.37, 0])
        watermark = text_img("AIMaker-Lab", 17, C_GRID, 0.09).move_to([3.05, 4.68, 0])
        title = Group(cn_title, en_title, watermark)

        plane = LaplaceTrioPlane()

        dynamic = Group(title, plane)
        self.add(plane)
        self.play(FadeIn(title), run_time=0.7)

        class Timeline(Animation):
            def __init__(self, mobject, **kw):
                super().__init__(mobject, run_time=DURATION, **kw)

            def interpolate_mobject(self, alpha):
                plane.redraw(alpha * DURATION)

        self.play(Timeline(plane), rate_func=linear)
        plane.redraw(DURATION - 1 / config.frame_rate)
        self.wait(0.08)
