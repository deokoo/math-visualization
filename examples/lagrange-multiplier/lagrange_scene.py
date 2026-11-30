#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Manim 数学动画：拉格朗日乘数法 —— 约束极值发生在等高线与约束曲线相切处。

与系列前作同风格：
  - 1080x1350 竖屏、30fps、约 22.3s
  - 公式全程固定，只动参数 / 点 / 梯度箭头 / 数值
  - 无 LaTeX：公式用 matplotlib mathtext 预渲染为透明 PNG
  - 暗色底 #101113、中灰清晰线条、青/红边缘曲线、纯内存动态数字
  - 顶部中文主题 + 英文标题，整体淡入后常亮，无打字机竖线

画面：
  主面板 = 单位圆约束 x²+y²=1（红）与一族双曲线等高线 xy=c（青）；
  动点 P 沿圆滑动，∇f 与 ∇g 两支箭头从 P 出发，夹角读数同步变化；
  相切瞬间高亮四个极值点，底部五行固定公式链给出 ∇f=λ∇g 的求解。

运行：
    python precheck.py
    manim -pql preview_scene.py LagrangeMultiplier
    python check_frames.py
    manim -pqh lagrange_scene.py LagrangeMultiplier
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

# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------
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

# ---------------------------------------------------------------------------
# 无 LaTeX 公式预渲染 + 纯内存动态数字
# ---------------------------------------------------------------------------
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
    path = FORMULA_DIR / f"lm_{name}.png"
    if not path.exists():
        _math_img(expr, size, color).save(path)
    m = ImageMobject(str(path))
    if m.height > 0:
        m.scale(height / m.height)
    return m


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
# 数学设置
#   f(x,y)=xy, g(x,y)=x²+y²=1
#   P=(cosθ, sinθ), c=xy=0.5 sin2θ
#   cos φ = (∇f·∇g)/(|∇f||∇g|) = 2xy = sin2θ
#   θ=45° → φ=0, c=1/2, λ=+1/2；θ=-45° → φ=180°, c=-1/2, λ=-1/2
# ---------------------------------------------------------------------------
RES_W, RES_H = 1000, 720
BG_RGB = (16, 17, 19)
PIX_FONT = ImageFont.truetype(_SANS, 17)
PIX_FONT_B = ImageFont.truetype(_SANS, 21)

PX0, PX1, PY0, PY1 = 170.0, 830.0, 30.0, 690.0
PCX, PCY = (PX0 + PX1) / 2, (PY0 + PY1) / 2
SPAN = 1.32
SCALE_PX = (PX1 - PX0) / (2 * SPAN)  # 250 px per unit

PHASES = [
    ("intro",    0.00,  1.80),
    ("explore",  1.80,  6.60),
    ("tangent",  6.60, 10.60),
    ("equation",10.60, 15.40),
    ("extend",  15.40, 19.40),
    ("final",   19.40, DURATION),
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


def theta_deg(t: float) -> float:
    phase, prog = phase_info(t)
    if phase in ("intro", "explore"):
        p = 0.0 if phase == "intro" else smooth(prog)
        return 16.0 + 24.0 * p
    if phase == "tangent":
        return 40.0 + 5.0 * smooth(prog)
    if phase == "equation":
        return 45.0
    if phase == "extend":
        return 45.0 - 90.0 * smooth(prog)
    return -45.0


def state_at(t: float):
    """返回 (theta_deg, x, y, c, phi_deg, lam, alignment)。"""
    th = theta_deg(t)
    r = math.radians(th)
    x, y = math.cos(r), math.sin(r)
    c = x * y
    cos_phi = float(np.clip(2.0 * c, -1.0, 1.0))
    phi = math.degrees(math.acos(cos_phi))
    alignment = abs(cos_phi)
    lam = None
    if abs(alignment - 1.0) < 0.004:
        lam = 0.5 if c > 0 else -0.5
    return th, x, y, c, phi, lam, alignment


def plot_px(x: float, y: float):
    return (PCX + x * SCALE_PX, PCY - y * SCALE_PX)


def make_base() -> Image.Image:
    img = Image.new("RGBA", (RES_W, RES_H), (*BG_RGB, 255))
    d = ImageDraw.Draw(img, "RGBA")
    # 坐标网格：单位圆半径 250px，格距 0.25
    for i in range(-5, 6):
        v = i * 0.25
        col = (*C_GRID_DIM, 190 if i % 2 == 0 else 120)
        d.line([plot_px(v, -SPAN), plot_px(v, SPAN)], fill=col, width=1)
        d.line([plot_px(-SPAN, v), plot_px(SPAN, v)], fill=col, width=1)
    d.line([plot_px(-SPAN, 0), plot_px(SPAN, 0)], fill=(*C_GRID, 255), width=2)
    d.line([plot_px(0, -SPAN), plot_px(0, SPAN)], fill=(*C_GRID, 255), width=2)
    d.text((PCX + 298, PCY - 20), "x", font=PIX_FONT_B, fill=(*C_GRID, 240))
    d.text((PCX + 8, PY0 + 6), "y", font=PIX_FONT_B, fill=(*C_GRID, 240))
    # 固定约束圆：单位圆（红）
    r = SCALE_PX
    d.ellipse([PCX - r, PCY - r, PCX + r, PCY + r],
              outline=(*C_RED, 245), width=3)
    d.text((PX0 + 8, PY1 - 24), "CONSTRAINT  x^2 + y^2 = 1",
           font=PIX_FONT, fill=(*C_RED, 235))
    d.text((PX0 + 8, PY0 + 6), "LEVEL SETS  xy = c",
           font=PIX_FONT, fill=(*C_CYAN, 235))
    # 固定淡等高线族（作为背景参照）
    for cv in (-0.32, -0.18, 0.18, 0.32):
        draw_hyperbola(d, cv, (*C_GRID_DIM, 150), width=1)
    return img


def draw_hyperbola(d, c: float, color, width=2, alpha=255):
    """画 xy=c 在绘图方框内的部分；跨渐近线处断开。"""
    if abs(c) < 0.004:
        return
    prev = None
    for i in range(0, 1401):
        xx = -SPAN + (2 * SPAN) * i / 1400
        if abs(xx) < 0.018:
            prev = None
            continue
        yy = c / xx
        if abs(yy) > SPAN:
            prev = None
            continue
        p = plot_px(xx, yy)
        if prev is not None:
            if abs(p[0] - prev[0]) + abs(p[1] - prev[1]) < 40:
                d.line([prev, p], fill=(*color[:3], alpha), width=width)
        prev = p


def draw_arrow(d, p0, p1, color, alpha=255, width=3, head=11):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    ux, uy = dx / L, dy / L
    d.line([p0, p1], fill=(*color, alpha), width=width)
    bx, by = p1[0] - head * ux, p1[1] - head * uy
    nx, ny = -uy * head * 0.48, ux * head * 0.48
    d.polygon([p1, (bx + nx, by + ny), (bx - nx, by - ny)],
              fill=(*color, alpha))


def draw_dashed(d, p0, p1, color, width=1, dash=7.0, gap=5.0, alpha=255):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    ux, uy = dx / L, dy / L
    dist = 0.0
    while dist < L:
        e = min(L, dist + dash)
        d.line([(p0[0] + dist * ux, p0[1] + dist * uy),
                (p0[0] + e * ux, p0[1] + e * uy)],
               fill=(*color, alpha), width=width)
        dist = e + gap


BASE_IMG = make_base()


class LagrangePlane(ImageMobject):
    def __init__(self, disp_height=4.45):
        super().__init__(np.asarray(BASE_IMG).copy())
        self.scale(disp_height / self.height)

    def redraw(self, t: float):
        arr = self.pixel_array
        arr[:] = np.asarray(BASE_IMG)
        img = Image.fromarray(arr, mode="RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        th, x, y, c, phi, lam, alignment = state_at(t)
        phase, prog = phase_info(t)

        # 当前等高线 xy=c（青）
        line_alpha = int(255 * (0.55 if phase == "intro" else 1.0))
        if abs(c) < 0.004:
            d.line([plot_px(-SPAN, 0), plot_px(SPAN, 0)],
                   fill=(*C_CYAN, 220), width=3)
            d.line([plot_px(0, -SPAN), plot_px(0, SPAN)],
                   fill=(*C_CYAN, 220), width=3)
        else:
            draw_hyperbola(d, c, C_CYAN, width=3, alpha=line_alpha)

        # 动点 P：约束圆上滑动
        pp = plot_px(x, y)
        arrows_alpha = 1.0 if phase != "intro" else smooth((t - 0.4) / 1.0)
        if arrows_alpha > 0.01:
            a = int(255 * arrows_alpha)
            d.ellipse([pp[0] - 7, pp[1] - 7, pp[0] + 7, pp[1] + 7],
                      fill=(*C_ORANGE, a), outline=(*C_TEXT, a), width=2)
            # 两支梯度：∇f=(y,x) 青、∇g=(2x,2y) 红；长度不同以便平行时仍可分辨
            gf = np.array([y, x], dtype=float)
            gg = np.array([2.0 * x, 2.0 * y], dtype=float)
            gf_px = np.array([gf[0] * SCALE_PX, -gf[1] * SCALE_PX])
            gg_px = np.array([gg[0] * SCALE_PX, -gg[1] * SCALE_PX])
            pf = (pp[0] + 92.0 * gf_px[0] / np.linalg.norm(gf_px),
                  pp[1] + 92.0 * gf_px[1] / np.linalg.norm(gf_px))
            pg = (pp[0] + 62.0 * gg_px[0] / np.linalg.norm(gg_px),
                  pp[1] + 62.0 * gg_px[1] / np.linalg.norm(gg_px))
            draw_arrow(d, pp, pf, C_CYAN, a, width=4, head=12)
            draw_arrow(d, pp, pg, C_RED, a, width=4, head=12)
            d.text((pf[0] + 4, pf[1] - 12), "grad f", font=PIX_FONT,
                   fill=(*C_CYAN, a))
            d.text((pg[0] + 4, pg[1] + 4), "grad g", font=PIX_FONT,
                   fill=(*C_RED, a))
            # 梯度夹角弧
            af = math.degrees(math.atan2(pf[1] - pp[1], pf[0] - pp[0]))
            ag = math.degrees(math.atan2(pg[1] - pp[1], pg[0] - pp[0]))
            lo, hi = sorted((af, ag))
            d.arc([pp[0] - 28, pp[1] - 28, pp[0] + 28, pp[1] + 28],
                  start=lo, end=hi, fill=(*C_ORANGE, int(220 * arrows_alpha)), width=2)

        # 相切高亮：对齐度接近 1 时，P 与其对径点同时亮起
        glow = smooth((alignment - 0.94) / 0.06)
        if glow > 0.01 and arrows_alpha > 0.01:
            for qx, qy in ((x, y), (-x, -y)):
                q = plot_px(qx, qy)
                rr = int(12 + 7 * glow)
                d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr],
                          outline=(*C_ORANGE, int(240 * glow)), width=3)
            if glow > 0.75:
                d.text((PX0 + 8, PY1 - 52), "LEVEL SET TANGENT TO CONSTRAINT",
                       font=PIX_FONT, fill=(*C_ORANGE, int(245 * glow)))
                # 平行/反平行提示虚线
                draw_dashed(d, pp,
                            (pp[0] + 128 * (pf[0] - pp[0]) / 92,
                             pp[1] + 128 * (pf[1] - pp[1]) / 92),
                            C_ORANGE, width=1, alpha=int(190 * glow))

        # 动点坐标（画布内跟随）
        if arrows_alpha > 0.01:
            label = "P(%+.3f, %+.3f)" % (x, y)
            lx = pp[0] - 150 if x > 0.45 else pp[0] + 12
            ly = pp[1] + 12 if y > 0 else pp[1] - 30
            d.text((lx, ly), label, font=PIX_FONT,
                   fill=(*C_TEXT, int(235 * arrows_alpha)))

        self.pixel_array[:] = np.asarray(img)


class LagrangeMultiplier(Scene):
    def construct(self):
        # 标题：双语、整体淡入后常亮、无打字机竖线
        cn_title = cn_text("拉格朗日乘数法", 50, C_TEXT, 0.30).move_to([0, 4.68, 0])
        en_title = text_img("L A G R A N G E   M U L T I P L I E R S",
                            18, C_CYAN, 0.10).move_to([0, 4.37, 0])
        watermark = text_img("AIMaker-Lab", 17, C_GRID, 0.09).move_to([3.05, 4.68, 0])
        title = Group(cn_title, en_title, watermark)

        leg = Group(
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_RED, stroke_width=3),
                  text_img("CONSTRAINT  CIRCLE", 21, C_RED, 0.13)).arrange(RIGHT, buff=0.06),
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_CYAN, stroke_width=3),
                  text_img("LEVEL  xy = c", 21, C_CYAN, 0.13)).arrange(RIGHT, buff=0.06),
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_ORANGE, stroke_width=3),
                  text_img("GRADIENTS", 21, C_ORANGE, 0.13)).arrange(RIGHT, buff=0.06),
        ).arrange(RIGHT, buff=0.12).move_to([0, 4.02, 0])

        plane = LagrangePlane(disp_height=4.45).move_to([0, 1.55, 0])

        lbl_c = cn_text("当前等值 c", 26, C_CYAN, 0.21).move_to([-2.10, -0.94, 0])
        lbl_phi = cn_text("梯度夹角 φ (°)", 26, C_RED, 0.21).move_to([0, -0.94, 0])
        lbl_lam = cn_text("乘子 λ", 26, C_ORANGE, 0.21).move_to([2.10, -0.94, 0])
        num_c = PixelNumber("—", 3, M_CYAN, 40, nchars=8).set(height=0.28).move_to([-2.10, -1.24, 0])
        num_phi = PixelNumber("—", 3, M_RED, 40, nchars=8).set(height=0.28).move_to([0, -1.24, 0])
        num_lam = PixelNumber("—", 3, M_ORANGE, 40, nchars=8).set(height=0.28).move_to([2.10, -1.24, 0])

        NARR = [
            ("intro",    "把 xy 的等高线与单位圆放在一起：约束把答案限制在圆上", C_TEXT),
            ("explore",  "沿圆移动 P：双曲线 xy=c 穿过圆，两支梯度并未对齐", C_CYAN),
            ("tangent",  "继续推进，等高线在 P 点与圆相切，两支梯度终于平行", C_ORANGE),
            ("equation", "相切条件 ∇f=λ∇g 给出 y=2λx、x=2λy，于是 x=±y", C_TEXT),
            ("extend",   "圆的另一侧给出最小值：梯度反向平行，λ 随之变号", C_RED),
            ("final",    "最大值 1/2 与最小值 -1/2，都发生在梯度垂直于约束圆的时刻", C_TEXT),
        ]
        narr_pos = [0, -1.64, 0]
        narr_lbls = {}
        for key, s, col in NARR:
            lb = cn_text(s, 26, col, 0.22).move_to(narr_pos)
            lb.move_to([9, 9, 0])
            narr_lbls[key] = lb

        f1 = mi(r"$g(x,y)=x^2+y^2=1$", "f1", C_FORMULA, 0.30, 27).move_to([0, -2.12, 0])
        f2 = mi(r"$f(x,y)=xy=c$", "f2", C_FORMULA, 0.30, 27).move_to([0, -2.60, 0])
        f3 = mi(r"$\nabla f=(y,x),\qquad \nabla g=(2x,2y)$", "f3",
                C_FORMULA, 0.35, 27).move_to([0, -3.08, 0])
        f4 = mi(r"$\nabla f=\lambda\nabla g\ \Longrightarrow\ "
                r"y=2\lambda x,\ \ x=2\lambda y$", "f4",
                C_FORMULA, 0.40, 27).move_to([0, -3.60, 0])
        f5 = mi(r"$x^2=y^2\ \Longrightarrow\ (xy)_{\mathrm{max}}="
                r"\frac{1}{2},\ (xy)_{\mathrm{min}}=-\frac{1}{2}$", "f5",
                C_FORMULA, 0.42, 27).move_to([0, -4.14, 0])
        FORMULA_LIST = [f1, f2, f3, f4, f5]
        phase_formula = {"intro": 0, "explore": 1, "tangent": 2,
                         "equation": 3, "extend": 4, "final": 4}

        self.add(leg, lbl_c, lbl_phi, lbl_lam)
        dynamic = Group(title, plane, num_c, num_phi, num_lam,
                        *narr_lbls.values(), Group(*FORMULA_LIST))
        self.add(dynamic)

        def apply(t):
            phase, prog = phase_info(t)
            th, x, y, c, phi, lam, alignment = state_at(t)
            num_c.set_value(f"{c:+.3f}")
            num_phi.set_value(f"{phi:.1f}")
            num_lam.set_value("—" if lam is None else f"{lam:+.3f}")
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
