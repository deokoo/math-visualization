# -*- coding: utf-8 -*-
"""
等价无穷小与重要极限 (Equivalent Infinitesimals & Important Limits)
1080x1350 (4:5) 30fps 70s = 2100 frames. 风格 C 多面板仪表盘 3+3+2.
Self-contained: numpy numeric + PIL drawing + matplotlib mathtext PNG.
No Manim, no LaTeX. Frames streamed straight into an H.264 yuv420p silent mp4.

八格：
  1 等价的定义 alpha~beta        2 第一重要极限 sin x/x->1（单位圆夹逼）
  3 第二重要极限 (1+1/n)^n->e    4 七大等价无穷小家族汇聚
  5 二阶与三阶无穷小阶梯          6 乘除可换 / 加减陷阱
  7 复合替换链与综合极限          8 阶数总览与替换规则
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

W, H = 1080, 1350
FPS = 30
DURATION = 70.0
NFRAMES = int(FPS * DURATION)          # 2100

TOP = 112
ROW_H = [340, 340, 352]
ROW_Y = [TOP, TOP + ROW_H[0] + 12, TOP + ROW_H[0] + ROW_H[1] + 24]
CAPTION_H = 162
MARGIN = 20
GUTTER = 12
HEADER_H = 68

HERE = os.path.dirname(os.path.abspath(__file__))
FORM = os.path.join(HERE, "formulas")
os.makedirs(FORM, exist_ok=True)

BG = (16, 17, 19)
PANEL_BG = (22, 24, 28)
GRID = (52, 56, 63)
TEXT = (214, 219, 226)
DIMTEXT = (130, 136, 145)
CYAN = (80, 214, 224)
RED = (232, 96, 92)
GOLD = (240, 186, 84)
VIOLET = (172, 138, 226)
GREEN = (120, 206, 146)
BLUE = (108, 158, 236)
WHITE = (238, 240, 243)
AMBER = (196, 138, 62)

import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else None
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FFMPEG = os.environ.get("FFMPEG", FFMPEG)

E = math.e

# ---------------- high-precision small-x math (Taylor, no cancellation) ----------------
def tsin(x):
    s, term = 0.0, x
    for k in range(1, 22):
        s += term
        term *= -x * x / ((2 * k) * (2 * k + 1))
    return s


def tcos(x):
    s, term = 1.0, 1.0
    for k in range(1, 22):
        term *= -x * x / ((2 * k - 1) * (2 * k))
        s += term
    return s


def ttan(x):
    return tsin(x) / tcos(x)


def texpm1(x):
    s, term = x, x
    for k in range(1, 30):
        term *= x / (k + 1)
        s += term
    return s


def tlog1p(x):
    s, term = x, x
    for k in range(1, 30):
        term *= -x
        s += term / (k + 1)
    return s


def tarcsin(x):
    s, term = x, x
    for k in range(1, 22):
        term *= x * x * (2 * k - 1) ** 2 / ((2 * k) * (2 * k + 1))
        s += term
    return s


def tarctan(x):
    s, term = x, x
    for k in range(1, 22):
        term *= -x * x
        s += term / (2 * k + 1)
    return s


def tminus_sin(x):
    s, term = x ** 3 / 6.0, x ** 3 / 6.0
    for k in range(1, 16):
        term *= -x * x / ((2 * k + 2) * (2 * k + 3))
        s += term
    return s


def one_minus_cos(x):
    s, term = 0.0, x * x / 2.0
    for k in range(0, 20):
        s += ((-1) ** k) * term
        term *= x * x / ((2 * k + 3) * (2 * k + 4))
    return s


def composite(x):
    return (tsin(3 * x * x) * tlog1p(2 * x)) / (texpm1(x * x) * x)


# ---------------- formula PNGs (mathtext, no LaTeX) ----------------
FORMULAS = {
    "def_eq":     r"$\alpha\sim\beta\;\Longleftrightarrow\;\lim_{x\to x_{0}}\frac{\alpha}{\beta}=1$",
    "lim_sin":    r"$\lim_{x\to0}\frac{\sin x}{x}=1$",
    "lim_e":      r"$\lim_{n\to\infty}\left(1+\frac{1}{n}\right)^{n}=e$",
    "family":     r"$\sin x,\ \tan x,\ \arcsin x,\ \ln(1+x),\ e^{x}-1\sim x$",
    "orders":     r"$1-\cos x\sim\frac{x^{2}}{2},\qquad x-\sin x\sim\frac{x^{3}}{6}$",
    "trap":       r"$\lim_{x\to0}\frac{\tan x-\sin x}{x^{3}}=\frac{1}{2}$",
    "composite":  r"$\lim_{x\to0}\frac{\sin(3x^{2})\,\ln(1+2x)}{(e^{x^{2}}-1)\,x}=6$",
    "transitive": r"$f\sim g,\quad g\sim h\;\Longrightarrow\;f\sim h$",
}
PANEL_CN = {
    "def_eq": "等价的定义", "lim_sin": "第一重要极限", "lim_e": "第二重要极限",
    "family": "七大等价家族", "orders": "二阶与三阶", "trap": "乘除与加减",
    "composite": "复合替换链", "transitive": "阶数与规则",
}


def _fname(key):
    return os.path.join(FORM, key + ".png")


def _render_formula(tex, path, size=26):
    fig = plt.figure(figsize=(0.01, 0.01), dpi=320)
    fig.patch.set_alpha(0)
    fig.text(0, 0, tex, fontsize=size, color="#ffffff", va="bottom", ha="left")
    fig.savefig(path, dpi=320, transparent=True, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def ensure_formulas():
    for key, tex in FORMULAS.items():
        if not os.path.exists(_fname(key)):
            _render_formula(tex, _fname(key), 26)


_FORMULA_CACHE = {}


def formula_img(key):
    if key not in _FORMULA_CACHE:
        _FORMULA_CACHE[key] = Image.open(_fname(key)).convert("RGBA")
    return _FORMULA_CACHE[key]


# ---------------- drawing helpers ----------------
_FONT_CACHE = {}


def _font(path, size):
    k = (path, size)
    if k not in _FONT_CACHE:
        _FONT_CACHE[k] = ImageFont.truetype(path, size)
    return _FONT_CACHE[k]


def cn_text(d, text, xy, size, fill, anchor=None):
    d.text(xy, text, font=_font(FONT_CN, size), fill=fill, anchor=anchor)


def en_label(d, xy, text, size=11, fill=DIMTEXT, anchor=None):
    d.text(xy, text, font=_font(FONT_EN, size), fill=fill, anchor=anchor)


def panel_base(d, box):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0, x1, y1), radius=8, fill=PANEL_BG, outline=GRID, width=1)


def draw_header(d, im, key, box):
    x0, y0, x1, y1 = box
    cn_text(d, PANEL_CN[key], (x0 + 12, y0 + 15), 20, WHITE, anchor="lm")
    fimg = formula_img(key)
    fw, fh = fimg.size
    maxw = (x1 - x0) - 24
    maxh = 34
    scale = min(1.0, maxw / fw, maxh / fh)
    if scale < 1.0:
        nw, nh = max(1, int(fw * scale)), max(1, int(fh * scale))
        fimg = fimg.resize((nw, nh), Image.LANCZOS)
    im.paste(fimg, (x0 + 12, y0 + 27 + (maxh - fimg.height) // 2), fimg)
    d.line([(x0 + 10, y0 + HEADER_H), (x1 - 10, y0 + HEADER_H)], fill=GRID, width=1)


def graph_box(box):
    x0, y0, x1, y1 = box
    return (x0 + 30, y0 + HEADER_H + 14, x1 - 14, y1 - 34)


def frame_graph(d, gb):
    d.rectangle(gb, outline=GRID, width=1)


def pxmap(gb, xr, yr):
    gx0, gy0, gx1, gy1 = gb
    rx0, rx1 = xr
    ry0, ry1 = yr
    sx = (gx1 - gx0) / (rx1 - rx0)
    sy = (gy1 - gy0) / (ry1 - ry0)
    return lambda x, y: (gx0 + (x - rx0) * sx, gy1 - (y - ry0) * sy)


def readout(d, box, text, col=TEXT, size=12):
    x0, y0, x1, y1 = box
    cn_text(d, text, (x0 + 12, y1 - 20), size, col, anchor="lm")


def pulse(t, period=16.0, lo=0.02, hi=0.65):
    """在 hi 与 lo 之间平滑收缩再展开，x 从大到小逼近 0。"""
    u = 0.5 + 0.5 * math.cos(2 * math.pi * t / period)
    return lo + (hi - lo) * (u ** 1.15)


# ---------------- precomputed curves ----------------
XS = np.linspace(0.0, 0.70, 140)
FAM_DEF = {
    "sin": lambda x: tsin(x) / x,
    "tan": lambda x: ttan(x) / x,
    "arcsin": lambda x: tarcsin(x) / x,
    "arctan": lambda x: tarctan(x) / x,
    "ln": lambda x: tlog1p(x) / x,
    "exp": lambda x: texpm1(x) / x,
    "pow": lambda x: texpm1(0.5 * tlog1p(x)) / (0.5 * x),
}
FAM_COLORS = [CYAN, RED, GOLD, VIOLET, GREEN, BLUE, WHITE]
FAM_CURVES = []
for _name, _fn in FAM_DEF.items():
    _ys = np.array([1.0] + [_fn(max(float(x), 1e-8)) for x in XS[1:]])
    FAM_CURVES.append((_name, _fn, _ys))


# ---------------- eight panels ----------------
def def_panel(im, d, box, data, t):
    """等价定义：sin x 与 x 在原点贴合，比值读数 -> 1。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    mp = pxmap(gb, (-0.04, 0.74), (0.0, 0.80))
    for gx in (0.2, 0.4, 0.6):
        px, _ = mp(gx, 0)
        d.line([(px, gb[1]), (px, gb[3])], fill=(36, 39, 45), width=1)
    for gy in (0.2, 0.4, 0.6):
        _, py = mp(0, gy)
        d.line([(gb[0], py), (gb[2], py)], fill=(36, 39, 45), width=1)
    xx = np.linspace(0.0, 0.72, 90)
    pts_b = [mp(float(x), float(x)) for x in xx]
    pts_a = [mp(float(x), tsin(float(x))) for x in xx]
    d.line(pts_b, fill=CYAN, width=2)
    d.line(pts_a, fill=GOLD, width=2)
    en_label(d, mp(0.50, 0.61), "beta = x", 11, CYAN)
    en_label(d, mp(0.40, 0.30), "alpha = sin x", 11, GOLD)

    xc = pulse(t, period=17.5, lo=0.015, hi=0.68)
    pc_b, pc_a = mp(xc, xc), mp(xc, tsin(xc))
    d.line([mp(xc, 0), (pc_b[0], max(pc_b[1], pc_a[1]))], fill=(86, 92, 102), width=1)
    d.line([(pc_b[0] - 13, pc_b[1]), (pc_b[0] + 13, pc_b[1])], fill=CYAN, width=3)
    d.line([(pc_a[0] - 13, pc_a[1]), (pc_a[0] + 13, pc_a[1])], fill=GOLD, width=3)
    ratio = tsin(xc) / xc
    readout(d, box, "x=%.3f   比值=%.5f   误差=%.5f" % (xc, ratio, abs(ratio - 1)),
            CYAN if ratio > 0.98 else TEXT, 12)


def squeeze_panel(im, d, box, data, t):
    """第一重要极限：单位圆扇形夹逼 sin x <= x <= tan x。"""
    gb = graph_box(box)
    x0, y0, x1, y1 = gb
    th = pulse(t, period=15.0, lo=0.04, hi=0.85)
    R = min((x1 - x0) * 0.40, (y1 - y0) * 0.72)
    cx, cy = x0 + 46, y1 - 26
    # O=(cx,cy), x 轴向右, y 轴向上
    ax = (cx + R * math.cos(th), cy - R * math.sin(th))
    tx = cx + R
    ty = cy - R * math.tan(th)
    # 三个区域：内三角形(sin x/2) / 扇形(x/2) / 外三角形(tan x/2)
    d.polygon([(cx, cy), (tx, ty), (tx, cy)], fill=(44, 34, 28))
    d.pieslice((cx - R, cy - R, cx + R, cy + R),
               start=math.degrees(-th), end=0, fill=(30, 48, 52))
    d.polygon([(cx, cy), (cx + R * math.cos(th), cy), ax], fill=(48, 42, 26))
    d.arc((cx - R, cy - R, cx + R, cy + R), start=math.degrees(-th), end=0, fill=GOLD, width=2)
    d.line([(cx, cy), (tx, cy)], fill=GRID, width=1)
    d.line([(cx, cy), (tx, ty)], fill=AMBER, width=2)
    d.line([(tx, ty), (tx, cy)], fill=RED, width=2)
    d.line([(cx, cy), ax], fill=CYAN, width=2)
    d.line([(ax[0], ax[1]), (ax[0], cy)], fill=GOLD, width=2)
    d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=WHITE)
    en_label(d, (cx + 14, cy + 12), "O", 11, DIMTEXT)
    en_label(d, (tx + 4, cy + 6), "A", 11, RED)
    en_label(d, (ax[0] + 4, ax[1] - 10), "B", 11, CYAN)
    en_label(d, (x0 + 8, y0 + 12), "area: sin x/2 < x/2 < tan x/2", 9, DIMTEXT)

    # 右侧：sin x / x 的夹逼数值
    rx = x0 + int((x1 - x0) * 0.56)
    en_label(d, (rx, y0 + 44), "x = %.3f" % th, 13, WHITE)
    en_label(d, (rx, y0 + 72), "cos x  <=  sin x/x  <=  1", 10, DIMTEXT)
    s = tsin(th) / th
    bar_y = y0 + 102
    bw = max(20, x1 - rx - 18)
    d.rectangle((rx, bar_y, rx + bw, bar_y + 18), outline=GRID, width=1)
    d.line([(rx + bw, bar_y - 5), (rx + bw, bar_y + 23)], fill=GOLD, width=2)
    d.rectangle((rx + 1, bar_y + 1, rx + int(bw * s), bar_y + 17), fill=CYAN)
    en_label(d, (rx, bar_y + 30), "sin x / x = %.6f" % s, 13, CYAN)
    en_label(d, (rx, bar_y + 54), "cos x     = %.6f" % tcos(th), 11, AMBER)
    cn_text(d, "面积夹逼 -> 1", (rx, bar_y + 78), 11, GOLD)
    readout(d, box, "sin x <= x <= tan x，两侧同挤到 1", GOLD, 12)


def e_panel(im, d, box, data, t):
    """第二重要极限：数列 (1+1/n)^n 单调上升趋近 e。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    mp = pxmap(gb, (0, 25), (1.8, 2.85))
    _, ey = mp(0, E)
    d.line([(gb[0], ey), (gb[2], ey)], fill=GOLD, width=2)
    en_label(d, (gb[2] - 6, ey - 14), "e = 2.71828", 11, GOLD, anchor="ra")
    for gv in (2.0, 2.4, 2.6):
        _, py = mp(0, gv)
        d.line([(gb[0], py), (gb[2], py)], fill=(36, 39, 45), width=1)
        en_label(d, (gb[0] + 4, py - 10), "%.1f" % gv, 9, DIMTEXT)
    ns = np.arange(1, 26)
    vs = [(1 + 1.0 / n) ** n for n in ns]
    pts = [mp(float(n), v) for n, v in zip(ns, vs)]
    for n, p in zip(ns, pts):
        d.ellipse((p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2), fill=CYAN)
    d.line(pts, fill=CYAN, width=2)
    nc = 1 + int((t / 9.0) % 24)
    pc = mp(float(nc), vs[nc - 1])
    d.ellipse((pc[0] - 6, pc[1] - 6, pc[0] + 6, pc[1] + 6), fill=RED)
    d.line([(pc[0], ey), (pc[0], pc[1])], fill=RED, width=1)
    readout(d, box, "n=%2d  值=%.5f  距 e 差 %.5f" % (nc, vs[nc - 1], E - vs[nc - 1]),
            CYAN, 12)


def family_panel(im, d, box, data, t):
    """七大等价无穷小：f(x)/x 在 x->0 全部汇向 1。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    mp = pxmap(gb, (0.0, 0.70), (0.62, 1.34))
    _, oy = mp(0, 1.0)
    d.line([(gb[0], oy), (gb[2], oy)], fill=GOLD, width=1)
    for gv in (0.8, 1.0, 1.2):
        _, py = mp(0, gv)
        d.line([(gb[0], py), (gb[2], py)], fill=(36, 39, 45), width=1)
        en_label(d, (gb[0] + 3, py - 10), "%.1f" % gv, 9, DIMTEXT)
    for (_name, _fn, ys), col in zip(FAM_CURVES, FAM_COLORS):
        pts = [mp(float(x), float(y)) for x, y in zip(XS, ys)]
        d.line(pts, fill=col, width=2)
    xc = pulse(t, period=18.0, lo=0.02, hi=0.66)
    px, _ = mp(xc, 1.0)
    d.line([(px, gb[1]), (px, gb[3])], fill=(96, 102, 112), width=1)
    for (_name, _fn, _ys), col in zip(FAM_CURVES, FAM_COLORS):
        v = _fn(xc)
        py = mp(xc, v)[1]
        d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=col)
    # 图例（两列）
    names = ["sin", "tan", "arcsin", "arctan", "ln(1+x)", "e^x-1", "(1+x)^a-1"]
    for i, (nm, col) in enumerate(zip(names, FAM_COLORS)):
        lx = gb[0] + 8 + (i % 4) * 76
        ly = gb[1] + 6 + (i // 4) * 16
        d.line([(lx, ly + 5), (lx + 10, ly + 5)], fill=col, width=2)
        en_label(d, (lx + 13, ly), nm, 8, TEXT)
    readout(d, box, "x=%.3f：七条比值曲线共同汇向 1" % xc, GOLD, 12)


def order_panel(im, d, box, data, t):
    """阶数阶梯：log-log 坐标下斜率 1/2/3，高阶更小。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    # 横 u = -log10(x) ∈ [0.4, 2.2]，纵 v = -log10(值) ∈ [0, 7.4]
    mp = pxmap(gb, (0.4, 2.2), (0.0, 7.4))
    for gu in (0.5, 1.0, 1.5, 2.0):
        px, _ = mp(gu, 0)
        d.line([(px, gb[1]), (px, gb[3])], fill=(36, 39, 45), width=1)
    for gv in (1, 2, 3, 4, 5, 6, 7):
        _, py = mp(0.4, gv)
        d.line([(gb[0], py), (gb[2], py)], fill=(36, 39, 45), width=1)
    en_label(d, (gb[0] + 8, gb[1] + 6), "log-log: slope = order", 9, DIMTEXT)
    lines = [
        ("一阶 x", 1.0, 0.0, CYAN),
        ("二阶 x^2/2", 2.0, -math.log10(0.5), GOLD),
        ("三阶 x^3/6", 3.0, -math.log10(1.0 / 6.0), VIOLET),
    ]
    for lab, k, c, col in lines:
        p0, p1 = mp(0.4, 0.4 * k + c), mp(2.2, 2.2 * k + c)
        d.line([p0, p1], fill=col, width=2)
        pl = mp(1.72, 1.72 * k + c)
        cn_text(d, lab, (pl[0] + 4, pl[1] - 8), 9, col)
    xc = pulse(t, period=16.0, lo=0.008, hi=0.35)
    u = -math.log10(xc)
    px, _ = mp(u, 0)
    d.line([(px, gb[1]), (px, gb[3])], fill=(96, 102, 112), width=1)
    r2 = one_minus_cos(xc) / (xc * xc / 2)
    r3 = tminus_sin(xc) / (xc ** 3 / 6)
    for k, c, col in [(1.0, 0.0, CYAN), (2.0, -math.log10(0.5), GOLD),
                      (3.0, -math.log10(1.0 / 6.0), VIOLET)]:
        py = mp(u, k * u + c)[1]
        d.ellipse((px - 4, py - 4, px + 4, py + 4), fill=col)
    readout(d, box, "x=%.3f  (1-cos x)/(x^2/2)=%.4f  (x-sin x)/(x^3/6)=%.4f"
            % (xc, r2, r3), TEXT, 11)


def trap_panel(im, d, box, data, t):
    """乘除可换，加减相消须保留高阶；数值收敛到 0.5。"""
    gb = graph_box(box)
    x0, y0, x1, y1 = gb
    cn_text(d, "直接换：tan x - sin x ~ x - x = 0", (x0 + 6, y0 + 10), 12, RED)
    cn_text(d, "保留三阶：x^3/3 + x^3/6 = x^3/2", (x0 + 6, y0 + 34), 12, CYAN)
    gb2 = (x0, y0 + 60, x1, y1)
    d.rectangle(gb2, outline=GRID, width=1)
    mp = pxmap(gb2, (0.02, 0.42), (0.30, 0.64))
    _, py = mp(0, 0.5)
    d.line([(gb2[0], py), (gb2[2], py)], fill=GOLD, width=1)
    en_label(d, (gb2[2] - 5, py - 12), "1/2", 10, GOLD, anchor="ra")
    xs = np.linspace(0.025, 0.42, 70)
    pts = [mp(float(x), (ttan(float(x)) - tsin(float(x))) / (float(x) ** 3)) for x in xs]
    d.line(pts, fill=CYAN, width=2)
    xc = pulse(t, period=15.0, lo=0.025, hi=0.40)
    v = (ttan(xc) - tsin(xc)) / (xc ** 3)
    pc = mp(xc, v)
    d.ellipse((pc[0] - 5, pc[1] - 5, pc[0] + 5, pc[1] + 5), fill=RED)
    d.line([(pc[0], py), pc], fill=RED, width=1)
    readout(d, box, "x=%.3f  (tan x - sin x)/x^3 = %.4f" % (xc, v), CYAN, 12)


def composite_panel(im, d, box, data, t):
    """宽格：三层复合整体替换 + 综合极限数值验证。"""
    x0, y0, x1, y1 = box
    xc = pulse(t, period=18.0, lo=0.01, hi=0.16)
    cards = [
        ("sin(3x^2) ~ 3x^2", tsin(3 * xc * xc) / (3 * xc * xc), CYAN),
        ("ln(1+2x)  ~ 2x", tlog1p(2 * xc) / (2 * xc), GOLD),
        ("e^(x^2)-1 ~ x^2", texpm1(xc * xc) / (xc * xc), VIOLET),
    ]
    cw = (x1 - x0 - 68) // 3
    for i, (lab, ratio, col) in enumerate(cards):
        cx0 = x0 + 16 + i * (cw + 18)
        cy0, cy1 = y0 + HEADER_H + 16, y0 + HEADER_H + 112
        d.rounded_rectangle((cx0, cy0, cx0 + cw, cy1), radius=6,
                            fill=(28, 31, 37), outline=col, width=1)
        en_label(d, (cx0 + cw // 2, cy0 + 26), lab, 13, WHITE, anchor="mm")
        cn_text(d, "比值 = %.5f" % ratio, (cx0 + cw // 2, cy0 + 62), 12, col, anchor="mm")
        cn_text(d, "整体 -> 0", (cx0 + cw // 2, cy0 + 84), 10, DIMTEXT, anchor="mm")
    # 合并计算链
    ly = y0 + HEADER_H + 132
    d.line([(x0 + 16, ly), (x1 - 16, ly)], fill=GRID, width=1)
    cn_text(d, "乘除逐项替换：分子 3x^2 · 2x = 6x^3    分母 x^2 · x = x^3",
            (x0 + 18, ly + 18), 14, TEXT)
    val = composite(xc)
    d.rounded_rectangle((x0 + 18, ly + 48, x0 + 290, ly + 94), radius=6,
                        fill=(24, 42, 44), outline=CYAN, width=1)
    en_label(d, (x0 + 30, ly + 62), "6x^3 / x^3 = 6", 15, CYAN)
    d.rounded_rectangle((x0 + 310, ly + 48, x1 - 18, ly + 94), radius=6,
                        fill=(44, 36, 24), outline=GOLD, width=1)
    cn_text(d, "x=%.3f  精确 = %.5f" % (xc, val), (x0 + 324, ly + 62), 13, GOLD)
    readout(d, box, "只要内层整体趋于 0，乘除链上就能整块用等价替换", GREEN, 12)


def summary_panel(im, d, box, data, t):
    """宽格：阶数数值阶梯 + 替换规则总览。"""
    x0, y0, x1, y1 = box
    top = y0 + HEADER_H + 14
    div = x0 + int((x1 - x0) * 0.50)
    cn_text(d, "x = 0.1 时的阶数阶梯", (x0 + 16, top + 6), 13, WHITE)
    rows = [("一阶  x", 0.1, CYAN), ("二阶  x^2/2", 0.00499583, GOLD),
            ("三阶  x^3/6", 0.000166583, VIOLET)]
    for i, (lab, val, col) in enumerate(rows):
        yy = top + 38 + i * 48
        cn_text(d, lab, (x0 + 16, yy), 12, col, anchor="lm")
        # 对数长度条，直观区分量级
        mag = (math.log10(val) + 4.5) / 4.5
        bw = int(max(8, (div - x0 - 198) * mag))
        d.rectangle((x0 + 112, yy - 6, x0 + 112 + bw, yy + 8), fill=col)
        en_label(d, (div - 12, yy), "%.6f" % val, 11, TEXT, anchor="rm")
    cn_text(d, "阶越高，趋零越快", (x0 + 16, top + 194), 12, DIMTEXT)

    d.line([(div, top), (div, y1 - 34)], fill=GRID, width=1)
    cn_text(d, "替换规则", (div + 16, top + 6), 13, WHITE)
    rules = [("乘除可换", "tan x / sin x -> 1", GREEN),
             ("加减慎用", "相消须留高阶项", RED),
             ("等价传递", "a~b, b~c => a~c", CYAN)]
    for i, (cn, en, col) in enumerate(rules):
        yy = top + 38 + i * 46
        d.rounded_rectangle((div + 16, yy - 12, x1 - 16, yy + 24), radius=5,
                            fill=(27, 30, 35), outline=col, width=1)
        cn_text(d, cn, (div + 26, yy), 12, col, anchor="lm")
        if any("\u4e00" <= ch <= "\u9fff" for ch in en):
            cn_text(d, en, (div + 110, yy), 11, TEXT, anchor="lm")
        else:
            en_label(d, (div + 110, yy), en, 11, TEXT, anchor="lm")
    readout(d, box, "等价即一阶近似：sin / tan / arcsin / arctan / ln(1+x) / e^x-1 ~ x",
            GOLD, 11)


# ---------------- title layers ----------------
def _text_layer(text, font_path, size, color):
    fnt = _font(font_path, size)
    bb = ImageDraw.Draw(Image.new("RGB", (8, 8))).textbbox((0, 0), text, font=fnt)
    tw, th = bb[2] - bb[0] + 12, bb[3] - bb[1] + 12
    layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((6 - bb[0], 6 - bb[1]), text, font=fnt,
                               fill=color + (255,), anchor="lt")
    return layer


TITLE_LAYER = None
SUB_LAYER = None
WATER_LAYER = None


def init_layers():
    global TITLE_LAYER, SUB_LAYER, WATER_LAYER
    TITLE_LAYER = _text_layer("等价无穷小与重要极限", FONT_CN, 36, WHITE)
    SUB_LAYER = _text_layer("E Q U I V A L E N T   I N F I N I T E S I M A L S   /   I M P O R T A N T   L I M I T S",
                            FONT_EN, 10, DIMTEXT)
    WATER_LAYER = _text_layer("AIMaker-Lab", FONT_EN, 12, (120, 126, 136))


def paste_faded(im, layer, cx, cy, fade):
    w, h = layer.size
    xy = (int(cx - w / 2), int(cy - h / 2))
    if fade >= 0.999:
        im.paste(layer, xy, layer)
    else:
        tmp = layer.copy()
        tmp.putalpha(layer.getchannel("A").point(lambda p: int(p * fade)))
        im.paste(tmp, xy, tmp)


CAPTIONS = [
    "等价无穷小的定义：当 x 趋近 x0 时，若两个无穷小量 alpha 与 beta 的比值极限为 1，就记作 alpha 等价于 beta，本质是同一个一阶近似。",
    "第一重要极限来自单位圆面积夹逼：内三角形 sin x、扇形 x、外三角形 tan x 层层相夹，x 收缩到 0 时 sin x 除以 x 被挤到 1。",
    "第二重要极限刻画自然常数 e：数列 (1+1/n)^n 随 n 增大单调上升，从 2 一路靠近 2.71828，却永远不到达 e。",
    "七大常用等价无穷小：sin x、tan x、arcsin x、arctan x、ln(1+x)、e^x-1 与 (1+x)^a-1 除以 a，在 x 趋近 0 时与 x 的比值全汇向 1。",
    "不只一阶：1-cos x 与 x^2/2 等价是二阶，x-sin x 与 x^3/6 等价是三阶；对数坐标里斜率 1、2、3 清楚标出阶数，阶越高趋零越快。",
    "替换的边界在这里：乘除因子可以直接换一阶，但加减相消会把一阶项抹掉，tan x 减 sin x 必须保留三阶，结果是 x^3/2，极限为 1/2 而不是 0。",
    "复合函数只要内层整体趋于 0，就能整块替换：sin(3x^2)、ln(1+2x)、e^(x^2)-1 分别换成 3x^2、2x、x^2，综合极限一眼算出 6。",
    "一句话收束：等价就是一阶近似，乘除直接替换、加减保留高阶；七个常见函数共享同一个一阶骨架，传递性让整条替换链合法。",
]

SPECS = [
    ("def_eq",     0, 0, 3, def_panel),
    ("lim_sin",    0, 1, 3, squeeze_panel),
    ("lim_e",      0, 2, 3, e_panel),
    ("family",     1, 0, 3, family_panel),
    ("orders",     1, 1, 3, order_panel),
    ("trap",       1, 2, 3, trap_panel),
    ("composite",  2, 0, 2, composite_panel),
    ("transitive", 2, 1, 2, summary_panel),
]


def _wrap_cn(text, size, maxpx):
    """按实际像素宽度把长字幕折成最多两行，优先在中文标点处断开。"""
    fnt = _font(FONT_CN, size)
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    if probe.textlength(text, font=fnt) <= maxpx:
        return [text]
    cuts = [i + 1 for i, ch in enumerate(text) if ch in "，。；：、"]
    best = min(cuts, key=lambda i: abs(probe.textlength(text[:i], font=fnt) - maxpx * 0.52))
    if probe.textlength(text[:best], font=fnt) > maxpx:
        best = max(1, best // 2)
    return [text[:best], text[best:]]


def render_frame(data, idx):
    t = idx / FPS
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.6)
    paste_faded(im, TITLE_LAYER, W // 2, 38, fade)
    paste_faded(im, SUB_LAYER, W // 2, 82, fade)
    w, _ = WATER_LAYER.size
    paste_faded(im, WATER_LAYER, W - 8 - w // 2, 40, fade)

    for key, row, col, ncols, painter in SPECS:
        y0 = ROW_Y[row]
        rh = ROW_H[row]
        total = W - 2 * MARGIN - (ncols - 1) * GUTTER
        pw = total // ncols
        x0 = MARGIN + col * (pw + GUTTER)
        box = (x0, y0, x0 + pw, y0 + rh)
        panel_base(d, box)
        draw_header(d, im, key, box)
        painter(im, d, box, data, t)

    seg = DURATION / len(CAPTIONS)
    ci = min(int(t / seg), len(CAPTIONS) - 1)
    top = H - CAPTION_H
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((MARGIN, top + 16, W - MARGIN, top + 18), fill=(48, 52, 58))
    d.rectangle((MARGIN, top + 16,
                 MARGIN + int((W - 2 * MARGIN) * idx / NFRAMES), top + 18), fill=CYAN)
    lines = _wrap_cn(CAPTIONS[ci], 19, W - 60)
    cn_text(d, lines[0], (W // 2, top + 28), 19, WHITE, anchor="mt")
    if len(lines) > 1:
        cn_text(d, lines[1], (W // 2, top + 56), 19, WHITE, anchor="mt")
    cn_text(d, "现场数值计算 · 四风格轮换之 C 多面板仪表盘", (W // 2, top + 94), 13, DIMTEXT, anchor="mt")
    en_label(d, (W // 2, top + 122), "8 PANELS   ·   EQUIVALENT INFINITESIMALS & IMPORTANT LIMITS",
             11, DIMTEXT, anchor="mt")
    return im


# ---------------- render entry points ----------------
def render_preview():
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i * (NFRAMES - 1) / 20)
        render_frame(None, idx).resize((W // 2, H // 2), Image.LANCZOS).save(
            os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21", out)


def render_full():
    ensure_formulas()
    init_layers()
    out = os.path.join(HERE, "ei_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-preset", "veryfast", "-crf", "20", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for idx in range(NFRAMES):
        proc.stdin.write(render_frame(None, idx).tobytes())
        if idx % 300 == 0:
            print("frame", idx, flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError("ffmpeg failed: %s" % rc)
    print("rendered", out, os.path.getsize(out))
    print("NS total frames:", NFRAMES)


if __name__ == "__main__":
    ensure_formulas()
    init_layers()
    if "--preview" in sys.argv:
        render_preview()
    else:
        render_full()
