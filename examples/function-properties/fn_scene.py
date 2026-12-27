# -*- coding: utf-8 -*-
"""
函数性质 (Properties of Functions: Injective / Surjective / Bijective / Inverse / Composition)
1080x1350 (4:5) 30fps 70s = 2100 frames. 风格 C 多面板仪表盘 3+3+2.
Self-contained: numpy numeric + PIL drawing + matplotlib mathtext PNG.
No Manim, no LaTeX. Frames streamed straight into an H.264 yuv420p silent mp4.

八格：
  1 函数定义 f:A->B          2 单射与水平线检验      3 满射与值域=陪域
  4 双射与置换              5 反函数与 y=x 镜像      6 复合函数与不交换
  7 有限集 n^n 与 n! 判据    8 0-1 关系矩阵行和判据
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
HEADER_H = 74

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

import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
if os.path.exists(FFMPEG_DEFAULT):
    FFMPEG = FFMPEG_DEFAULT
else:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FFMPEG = os.environ.get("FFMPEG", FFMPEG)


# ---------------- formula PNGs (mathtext, no LaTeX) ----------------
FORMULAS = {
    "fn_def":     r"$f:A\to B,\quad \forall a\in A,\ \exists!\,b\in B$",
    "injective":  r"$f(x_1)=f(x_2)\ \Rightarrow\ x_1=x_2$",
    "surjective": r"$\forall b\in B,\ \exists a\in A:\ f(a)=b$",
    "bijective":  r"$\mathrm{inj}\wedge\mathrm{surj}\ \Longleftrightarrow\ \mathrm{bij}$",
    "inverse":    r"$f^{-1}(f(x))=x,\quad f(f^{-1}(y))=y$",
    "compose":    r"$(g\circ f)(x)=g(f(x))\neq f(g(x))$",
    "finite":     r"$|A|=|B|=n:\ \mathrm{inj}\Longleftrightarrow\mathrm{surj}\Longleftrightarrow\mathrm{bij}$",
    "matrix":     r"$M_{b,a}=1\ \Longleftrightarrow\ f(a)=b$",
}
PANEL_CN = {
    "fn_def": "函数定义", "injective": "单射", "surjective": "满射",
    "bijective": "双射", "inverse": "反函数", "compose": "复合函数",
    "finite": "有限集判据", "matrix": "0-1 矩阵判据",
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


def cn_text(im, d, text, xy, size, fill, anchor=None):
    d.text(xy, text, font=_font(FONT_CN, size), fill=fill, anchor=anchor)


def en_label(d, xy, text, size=11, fill=DIMTEXT, anchor=None):
    d.text(xy, text, font=_font(FONT_EN, size), fill=fill, anchor=anchor)


def panel_base(d, box):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0, x1, y1), radius=8, fill=PANEL_BG, outline=GRID, width=1)


def draw_header(d, im, key, box):
    x0, y0, x1, y1 = box
    title = PANEL_CN[key]
    d.text((x0 + 12, y0 + 15), title, font=_font(FONT_CN, 20), fill=WHITE, anchor="lm")
    fimg = formula_img(key)
    fw, fh = fimg.size
    maxw = (x1 - x0) - 24
    maxh = 32
    scale = min(1.0, maxw / fw, maxh / fh)
    if scale < 1.0:
        nw, nh = max(1, int(fw * scale)), max(1, int(fh * scale))
        fimg = fimg.resize((nw, nh), Image.LANCZOS)
        fw, fh = fimg.size
    im.paste(fimg, (x0 + 12, y0 + 34 + (maxh - fh) // 2), fimg)
    d.line([(x0 + 10, y0 + HEADER_H), (x1 - 10, y0 + HEADER_H)], fill=GRID, width=1)


def inner_box(box):
    x0, y0, x1, y1 = box
    return (x0 + 14, y0 + HEADER_H + 12, x1 - 14, y1 - 36)


def frame_box(d, gb):
    d.rectangle(gb, outline=GRID, width=1)


def readout(d, box, text, col=TEXT, size=12):
    x0, y0, x1, y1 = box
    cn_text(None, d, text, (x0 + 12, y1 - 20), size, col, anchor="lm")


def arrow(d, p0, p1, col, width=2, head=7):
    d.line([p0, p1], fill=col, width=width)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    if L < 1:
        return
    ux, uy = dx / L, dy / L
    a = (p1[0] - head * ux - 0.48 * head * uy, p1[1] - head * uy + 0.48 * head * ux)
    b = (p1[0] - head * ux + 0.48 * head * uy, p1[1] - head * uy - 0.48 * head * ux)
    d.polygon([p1, a, b], fill=col)


def mapping_diagram(d, gb, na, nb, fmap, hi_a=None, hi_b=None, cols=None, show_dots=False, phase=0.0):
    """A (左列) -> B (右列) 映射图；返回节点坐标."""
    gx0, gy0, gx1, gy1 = gb
    xa = gx0 + 44
    xb = gx1 - 44
    an = ["1", "2", "3", "4", "5"][:na]
    bn = ["u", "v", "w", "z", "t"][:nb]
    ay = [gy0 + 20 + (gy1 - gy0 - 40) * (i + 0.5) / na for i in range(na)]
    by = [gy0 + 20 + (gy1 - gy0 - 40) * (j + 0.5) / nb for j in range(nb)]
    for i in range(na):
        j = fmap[i]
        c = cols[i] if cols else CYAN
        p0 = (xa + 11, ay[i])
        p1 = (xb - 13, by[j])
        arrow(d, p0, p1, c, 2 if i != hi_a else 3, 6)
        if show_dots and i == hi_a:
            px = p0[0] + (p1[0] - p0[0]) * phase
            py = p0[1] + (p1[1] - p0[1]) * phase
            d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=GOLD)
    for i, y in enumerate(ay):
        col = GOLD if i == hi_a else (CYAN if (cols is None or cols[i] == CYAN) else WHITE)
        d.ellipse((xa - 11, y - 11, xa + 11, y + 11), fill=PANEL_BG, outline=col, width=2)
        en_label(d, (xa, y), an[i], 12, col, anchor="mm")
    for j, y in enumerate(by):
        col = RED if hi_b == j else (GOLD if hi_b == "all" else (GREEN if j in fmap else DIMTEXT))
        d.ellipse((xb - 11, y - 11, xb + 11, y + 11), fill=PANEL_BG, outline=col, width=2)
        en_label(d, (xb, y), bn[j], 12, col, anchor="mm")
    en_label(d, (xa, gy0 + 7), "A", 11, GOLD, anchor="mm")
    en_label(d, (xb, gy0 + 7), "B", 11, CYAN, anchor="mm")
    return ay, by, an, bn


def pxmap(gb, xr, yr):
    gx0, gy0, gx1, gy1 = gb
    rx0, rx1 = xr
    ry0, ry1 = yr
    sx = (gx1 - gx0) / (rx1 - rx0)
    sy = (gy1 - gy0) / (ry1 - ry0)
    def f(x, y):
        return (gx0 + (x - rx0) * sx, gy1 - (y - ry0) * sy)
    return f


# ---------------- eight panels ----------------
def fn_def_panel(im, d, box, data, t):
    """函数定义：A 中每个元素恰有一条箭头到 B."""
    gb = inner_box(box)
    frame_box(d, gb)
    fmap = [0, 1, 2, 0]
    phase = (t / 3.4) % 1.0
    hi = int((t / 3.4)) % 4
    cols = [GOLD if i == hi else CYAN for i in range(4)]
    ay, by, an, bn = mapping_diagram(d, gb, 4, 3, fmap, hi_a=hi, cols=cols,
                                     show_dots=True, phase=phase)
    readout(d, box, "每个 A 元素恰发一条箭头；f(%s)=%s" % (an[hi], bn[fmap[hi]]), TEXT, 12)


def injective_panel(im, d, box, data, t):
    """单射：水平线检验；抛物线在全体实数非单射，限制 x>=0 后单射."""
    gb = inner_box(box)
    frame_box(d, gb)
    P = pxmap(gb, (-1.75, 1.75), (-0.2, 2.4))
    # 坐标轴
    d.line([P(-1.75, 0), P(1.75, 0)], fill=GRID, width=1)
    d.line([P(0, -0.2), P(0, 2.4)], fill=GRID, width=1)
    en_label(d, P(1.62, 0.14), "x", 9, DIMTEXT, anchor="mm")
    en_label(d, P(0.10, 2.24), "y", 9, DIMTEXT, anchor="mm")
    xs = np.linspace(-1.55, 1.55, 140)
    ys = xs ** 2
    d.line([P(float(x), float(y)) for x, y in zip(xs, ys)], fill=RED, width=2)
    xs2 = np.linspace(0.0, 1.55, 80)
    d.line([P(float(x), float(y)) for x, y in zip(xs2, xs2 ** 2)], fill=CYAN, width=4)
    c = 0.22 + 1.75 * ((t / 6.5) % 1.0)
    d.line([P(-1.65, c), P(1.65, c)], fill=GOLD, width=1)
    for x in (-math.sqrt(c), math.sqrt(c)):
        px, py = P(x, c)
        d.ellipse((px - 4, py - 4, px + 4, py + 4), fill=RED)
    px, py = P(math.sqrt(c), c)
    d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=CYAN)
    cn_text(None, d, "x>=0 单射", P(0.42, 2.18), 10, CYAN, anchor="lm")
    readout(d, box, "水平线交 2 点(红) / 限 x>=0 交 1 点(青)", TEXT, 11)


def surjective_panel(im, d, box, data, t):
    """满射：值域等于陪域，每个 B 元素至少有一条入箭头."""
    gb = inner_box(box)
    frame_box(d, gb)
    fmap = [0, 1, 2, 2]
    j = int((t / 3.2)) % 3
    cols = [GOLD if fmap[i] == j else CYAN for i in range(4)]
    mapping_diagram(d, gb, 4, 3, fmap, hi_b=j, cols=cols, show_dots=True,
                    phase=(t / 3.2) % 1.0)
    # 命中进度条
    x0, y0, x1, y1 = gb
    d.rectangle((x0 + 14, y1 - 14, x1 - 14, y1 - 10), fill=GRID)
    d.rectangle((x0 + 14, y1 - 14,
                 x0 + 14 + int((x1 - x0 - 28) * (j + 1) / 3.0), y1 - 10), fill=GREEN)
    readout(d, box, "逐一检查 B: 第 %d/3 个有原像，值域 = 陪域" % (j + 1), TEXT, 11)


def bijective_panel(im, d, box, data, t):
    """双射：一一对应，等价于置换矩阵."""
    import itertools
    gb = inner_box(box)
    frame_box(d, gb)
    perms = list(itertools.permutations(range(3)))
    k = int((t / 9.0)) % len(perms)
    fmap = list(perms[k])
    hi = int((t / 1.6)) % 3
    mapping_diagram(d, gb, 3, 3, fmap, hi_a=hi, cols=[CYAN] * 3,
                    show_dots=True, phase=(t / 1.6) % 1.0)
    readout(d, box, "一一对应；3! = 6 种置换，当前第 %d 种" % (k + 1), TEXT, 12)


def inverse_panel(im, d, box, data, t):
    """反函数：f 与 f_inv 关于 y=x 镜像，往返抵消."""
    gb = inner_box(box)
    frame_box(d, gb)
    P = pxmap(gb, (-3.2, 4.6), (-2.8, 4.4))
    d.line([P(-3.2, 0), P(4.6, 0)], fill=GRID, width=1)
    d.line([P(0, -2.8), P(0, 4.4)], fill=GRID, width=1)
    xs = np.linspace(-3.0, 4.4, 160)
    d.line([P(float(x), float(x)) for x in xs], fill=GOLD, width=1)
    # f(x)=2x+1 及其反函数 (x-1)/2
    xf = np.linspace(-1.8, 1.65, 100)
    d.line([P(float(x), float(2 * x + 1)) for x in xf], fill=CYAN, width=3)
    yr = np.linspace(-1.9, 2.7, 100)
    d.line([P(float(2 * y + 1), float(y)) for y in yr], fill=RED, width=3)
    x0 = 0.95 * math.sin(2 * math.pi * t / 9.0)
    y0 = 2 * x0 + 1
    p = P(x0, y0)
    q = P(y0, x0)
    d.line([p, q], fill=(110, 116, 126), width=1)
    for pt, col in ((p, CYAN), (q, RED)):
        d.ellipse((pt[0] - 6, pt[1] - 6, pt[0] + 6, pt[1] + 6), fill=col)
    en_label(d, P(3.6, 3.9), "y=x", 10, GOLD, anchor="mm")
    en_label(d, P(0.85, 3.80), "f", 12, CYAN, anchor="mm")
    en_label(d, P(3.20, 0.48), "f_inv", 11, RED, anchor="mm")
    readout(d, box, "x=%.2f -> f=%.2f -> f_inv=%.2f，两点关于 y=x 对称" % (x0, y0, x0), TEXT, 12)


def compose_panel(im, d, box, data, t):
    """复合函数：f(x)=x+1, g(x)=x^2；两条流水线对照不交换."""
    gb = inner_box(box)
    frame_box(d, gb)
    x0 = 1.2 + 0.55 * math.sin(2 * math.pi * t / 11.0)
    g1 = (x0 + 1) ** 2
    f2 = x0 ** 2 + 1
    prog = (t / 3.6) % 1.0
    gx0, gy0, gx1, gy1 = gb
    span = gx1 - gx0
    xs = [gx0 + span * 0.17, gx0 + span * 0.50, gx0 + span * 0.83]
    bw = 40
    for row, (label, vals, col) in enumerate([
        ("g(f(x))", ["x=%.2f" % x0, "f=%.2f" % (x0 + 1), "=%.2f" % g1], CYAN),
        ("f(g(x))", ["x=%.2f" % x0, "g=%.2f" % (x0 ** 2), "=%.2f" % f2], RED),
    ]):
        y = gy0 + 60 + row * 96
        en_label(d, (gx0 + 12, y - 36), label, 11, col, anchor="lm")
        for k in range(2):
            arrow(d, (xs[k] + bw + 4, y), (xs[k + 1] - bw - 4, y), GRID, 2, 5)
        for k, vx in enumerate(xs):
            on = (k <= int(prog * 2.4))
            c = col if on else DIMTEXT
            d.rounded_rectangle((vx - bw, y - 20, vx + bw, y + 20), radius=6,
                                fill=PANEL_BG, outline=c, width=2 if on else 1)
            en_label(d, (vx, y), vals[k], 11, WHITE if on else DIMTEXT, anchor="mm")
        if prog < 1.0:
            seg = min(1, int(prog * 2))
            frac = prog * 2 - seg
            px = xs[seg] + bw + 4 + (xs[seg + 1] - bw - 4 - (xs[seg] + bw + 4)) * frac
            d.ellipse((px - 4, y - 4, px + 4, y + 4), fill=GOLD)
    readout(d, box, "g(f(%.2f))=%.2f  不等于  f(g(%.2f))=%.2f" % (x0, g1, x0, f2), TEXT, 12)


def finite_panel(im, d, box, data, t):
    """有限集判据：|A|=|B|=n 时 单射等价于满射等价于双射；n^n 中的 n! 个双射."""
    gb = inner_box(box)
    frame_box(d, gb)
    n = 2 + int((t / 21.0)) % 3            # 2, 3, 4
    bij = (int((t / 10.5)) % 2 == 0)
    if bij:
        fmap = list(range(n))
    else:
        fmap = [0] + list(range(1, n - 1)) + [n - 2] if n >= 2 else [0]
        if n == 2:
            fmap = [0, 0]
    gx0, gy0, gx1, gy1 = gb
    # 左侧输入、右侧输出
    xa, xb = gx0 + 62, gx1 - 62
    ay = [gy0 + 30 + (gy1 - gy0 - 58) * (i + 0.5) / n for i in range(n)]
    by = [gy0 + 30 + (gy1 - gy0 - 58) * (j + 0.5) / n for j in range(n)]
    hits = [0] * n
    for i in range(n):
        j = fmap[i]
        hits[j] += 1
        c = GREEN if bij else (RED if hits[j] > 1 else CYAN)
        arrow(d, (xa + 11, ay[i]), (xb - 13, by[j]), c, 2, 6)
    for i, y in enumerate(ay):
        d.ellipse((xa - 11, y - 11, xa + 11, y + 11), fill=PANEL_BG, outline=CYAN, width=2)
        en_label(d, (xa, y), str(i + 1), 11, WHITE, anchor="mm")
    for j, y in enumerate(by):
        c = GREEN if hits[j] == 1 else (RED if hits[j] > 1 else GOLD)
        d.ellipse((xb - 11, y - 11, xb + 11, y + 11), fill=PANEL_BG, outline=c, width=2)
        en_label(d, (xb, y), str(j + 1), 11, WHITE, anchor="mm")
    en_label(d, (xa, gy0 + 8), "A (%d)" % n, 10, GOLD, anchor="mm")
    en_label(d, (xb, gy0 + 8), "B (%d)" % n, 10, CYAN, anchor="mm")
    # 右上方比例条：n! / n^n
    bx0, by0, bx1 = gx0 + 150, gy0 + 12, gx1 - 130
    ratio = math.factorial(n) / float(n ** n)
    d.rectangle((bx0, by0 + 12, bx1, by0 + 20), fill=GRID)
    d.rectangle((bx0, by0 + 12, bx0 + int((bx1 - bx0) * ratio), by0 + 20), fill=GREEN)
    en_label(d, (bx0, by0 + 3), "n!/n^n = %.1f%%" % (100 * ratio), 10, WHITE, anchor="lm")
    verdict = "双射(单射且满射)" if bij else ("碰撞+空位 -> 非单射非满射" if n >= 2 else "")
    readout(d, box, "n=%d 共 %d 个映射，双射 %d 个；%s" % (n, n ** n, math.factorial(n), verdict), TEXT, 11)


def matrix_panel(im, d, box, data, t):
    """0-1 关系矩阵判据：列和恒为 1（函数），行和 <=1 单射、>=1 满射、=1 双射."""
    gb = inner_box(box)
    frame_box(d, gb)
    cases = [
        # (na, nb, fmap, 标题)
        (3, 3, [0, 1, 2], "双射：每行恰 1 个 1"),
        (4, 3, [0, 1, 2, 2], "满射非单射：行和 (1,1,2)"),
        (3, 4, [0, 1, 2], "单射非满射：行和 (1,1,1,0)"),
    ]
    ci = int((t / 21.0)) % 3
    na, nb, fmap, title = cases[ci]
    M = np.zeros((nb, na), dtype=int)
    for i, j in enumerate(fmap):
        M[j, i] = 1
    rowsum = M.sum(axis=1)
    colsum = M.sum(axis=0)
    gx0, gy0, gx1, gy1 = gb
    cell = 34
    ox = gx0 + 108
    oy = gy0 + 22
    for j in range(nb):
        for i in range(na):
            x, y = ox + i * cell, oy + j * cell
            v = M[j, i]
            d.rectangle((x, y, x + cell - 4, y + cell - 4),
                        fill=(34, 44, 48) if v else PANEL_BG,
                        outline=GRID, width=1)
            if v:
                d.ellipse((x + 9, y + 9, x + cell - 13, y + cell - 13), fill=CYAN)
            else:
                d.ellipse((x + 13, y + 13, x + cell - 17, y + cell - 17), outline=GRID, width=1)
    for j in range(nb):
        s = int(rowsum[j])
        c = GREEN if s == 1 else (RED if s > 1 else GOLD)
        cn_text(None, d, "行和 %d" % s, (ox + na * cell + 12, oy + j * cell + 15), 12, c, anchor="lm")
    for i in range(na):
        en_label(d, (ox + i * cell + 15, oy + nb * cell + 14), "1", 10, GREEN, anchor="mm")
    cn_text(None, d, "列和", (ox - 12, oy + nb * cell + 14), 11, DIMTEXT, anchor="rm")
    cn_text(None, d, title, (gx0 + 14, gy0 + 10), 12, WHITE, anchor="lm")
    readout(d, box, "列和恒 1(函数)；行和全 1 双射，有行 >1 非单射，有行 0 非满射", TEXT, 11)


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
    TITLE_LAYER = _text_layer("函数性质", FONT_CN, 36, WHITE)
    SUB_LAYER = _text_layer("P R O P E R T I E S   O F   F U N C T I O N S", FONT_EN, 11, DIMTEXT)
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
    "函数 f:A->B 要求 A 中每个元素恰好发出一条箭头，据此唯一确定陪域 B 中的一个像。",
    "单射要求不同输入给出不同输出：水平线最多交图像一次，抛物线限制到 x>=0 就变成单射。",
    "满射要求 B 中每个元素都有原像，也就是值域 f(A) 恰好等于整个陪域 B。",
    "双射同时是单射和满射，实现 A 与 B 的一一对应；有限集上就是一次置换。",
    "只有双射才有反函数：把 f 的图像沿 y=x 镜像即得 f_inv，往返套用完全抵消。",
    "复合按从右到左的顺序执行；先加一再平方与先平方再加一结果不同，所以复合不交换。",
    "当 |A|=|B|=n，单射、满射、双射三者等价；n^n 个映射中恰有 n! 个双射。",
    "0-1 关系矩阵每列恰有一个 1；行和全为 1 是双射，出现 2 非单射，出现 0 非满射。",
]


SPECS = [
    ("fn_def",    0, 0, 3, fn_def_panel),
    ("injective", 0, 1, 3, injective_panel),
    ("surjective",0, 2, 3, surjective_panel),
    ("bijective", 1, 0, 3, bijective_panel),
    ("inverse",   1, 1, 3, inverse_panel),
    ("compose",   1, 2, 3, compose_panel),
    ("finite",    2, 0, 2, finite_panel),
    ("matrix",    2, 1, 2, matrix_panel),
]


def render_frame(data, idx):
    t = idx / FPS
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.6)
    paste_faded(im, TITLE_LAYER, W // 2, 38, fade)
    paste_faded(im, SUB_LAYER, W // 2, 82, fade)
    w, h = WATER_LAYER.size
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
    cn_text(im, d, CAPTIONS[ci], (W // 2, top + 38), 21, WHITE, anchor="mt")
    cn_text(im, d, "现场数值计算 · 四风格轮换之 C 多面板仪表盘", (W // 2, top + 84), 13, DIMTEXT, anchor="mt")
    en_label(d, (W // 2, top + 116), "8 PANELS   ·   PROPERTIES OF FUNCTIONS", 12, DIMTEXT, anchor="mt")
    return im


# ---------------- render entry points ----------------
def render_preview():
    data = None
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i * (NFRAMES - 1) / 20)
        render_frame(data, idx).resize((W // 2, H // 2), Image.LANCZOS).save(
            os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21", out)


def render_full():
    ensure_formulas()
    init_layers()
    data = None
    out = os.path.join(HERE, "fn_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-preset", "veryfast", "-crf", "20", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for idx in range(NFRAMES):
        proc.stdin.write(render_frame(data, idx).tobytes())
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
