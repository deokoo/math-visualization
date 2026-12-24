# -*- coding: utf-8 -*-
"""
线性递推关系 (Linear Recurrence Relations)
1080x1350 (4:5) 30fps 70s = 2100 frames. 风格 C 多面板仪表盘 3+3+2.
Self-contained: numpy numeric + PIL drawing + matplotlib mathtext PNG.
No Manim, no LaTeX. Frames streamed straight into an H.264 yuv420p silent mp4.

八格：
  1 递推定义 a_n=c1 a_{n-1}+c2 a_{n-2}   2 特征方程 r^2-c1 r-c2=0
  3 通解结构 a_n=A r1^n+B r2^n           4 初值定系数 两直线交点
  5 比内公式 F_n=(phi^n-psi^n)/sqrt5      6 重根情形 a_n=(A+Bn)r^n
  7 矩阵幂形式 [F_{n+1},F_n]^T=M^n[1,0]^T 8 黄金比极限 F_{n+1}/F_n -> phi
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
HEADER_H = 80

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
    "rec_def":    r"$a_n=c_1a_{n-1}+c_2a_{n-2}$",
    "char_eq":    r"$r^2-c_1r-c_2=0$",
    "general":    r"$a_n=Ar_1^n+Br_2^n$",
    "initial":    r"$a_0=A+B,\quad a_1=Ar_1+Br_2$",
    "binet":      r"$F_n=\frac{\varphi^n-\psi^n}{\sqrt{5}}$",
    "repeated":   r"$a_n=(A+Bn)\,r^n$",
    "matrix":     r"$[F_{n+1},\,F_n]^T=M^n[1,\,0]^T$",
    "ratio_limit":r"$\lim_{n\to\infty}\frac{F_{n+1}}{F_n}=\varphi$",
}
PANEL_CN = {
    "rec_def": "线性递推定义", "char_eq": "特征方程", "general": "通解结构",
    "initial": "初值定系数", "binet": "比内公式", "repeated": "重根情形",
    "matrix": "矩阵幂形式", "ratio_limit": "黄金比极限",
}
PANEL_EN = {
    "rec_def": "RECURRENCE", "char_eq": "CHARACTERISTIC EQUATION",
    "general": "GENERAL SOLUTION", "initial": "INITIAL CONDITIONS",
    "binet": "BINET FORMULA", "repeated": "REPEATED ROOT",
    "matrix": "MATRIX POWER", "ratio_limit": "GOLDEN RATIO LIMIT",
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
    en_label(d, (x1 - 12, y0 + 15), PANEL_EN[key], 8, (96, 102, 112), anchor="rm")
    fimg = formula_img(key)
    fw, fh = fimg.size
    maxw = (x1 - x0) - 24
    maxh = 44
    scale = min(1.0, maxw / fw, maxh / fh)
    if scale < 1.0:
        nw, nh = max(1, int(fw * scale)), max(1, int(fh * scale))
        fimg = fimg.resize((nw, nh), Image.LANCZOS)
        fw, fh = fimg.size
    im.paste(fimg, (x0 + 12, y0 + 30 + (maxh - fh) // 2), fimg)
    d.line([(x0 + 10, y0 + HEADER_H), (x1 - 10, y0 + HEADER_H)], fill=GRID, width=1)


def graph_box(box):
    x0, y0, x1, y1 = box
    return (x0 + 30, y0 + HEADER_H + 12, x1 - 14, y1 - 32)


def frame_graph(d, gb):
    x0, y0, x1, y1 = gb
    d.rectangle((x0, y0, x1, y1), outline=GRID, width=1)


def pxmap(gb, xr, yr):
    gx0, gy0, gx1, gy1 = gb
    rx0, rx1 = xr
    ry0, ry1 = yr
    sx = (gx1 - gx0) / (rx1 - rx0)
    sy = (gy1 - gy0) / (ry1 - ry0)
    def f(x, y):
        return (gx0 + (x - rx0) * sx, gy1 - (y - ry0) * sy)
    return f


def readout(d, box, text, col=TEXT, size=12):
    x0, y0, x1, y1 = box
    cn_text(None, d, text, (x0 + 12, y1 - 14), size, col, anchor="lm")


def arrow(d, p, q, col, width=2, head=6):
    d.line([p, q], fill=col, width=width)
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    for s in (-1, 1):
        a = ang + math.pi + s * 0.45
        d.line([q, (q[0] + head * math.cos(a), q[1] + head * math.sin(a))], fill=col, width=width)


def dashed_line(d, p, q, col, dash=6, gap=4, width=1):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < 1:
        return
    ux, uy = dx / L, dy / L
    s = 0.0
    while s < L:
        e = min(L, s + dash)
        d.line([(p[0] + ux * s, p[1] + uy * s), (p[0] + ux * e, p[1] + uy * e)],
               fill=col, width=width)
        s += dash + gap


# ---------------- numerical constants ----------------
PHI = (1.0 + math.sqrt(5.0)) / 2.0
PSI = (1.0 - math.sqrt(5.0)) / 2.0
A_COEF = 1.0 / math.sqrt(5.0)
B_COEF = -1.0 / math.sqrt(5.0)
FIB = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233]  # F_1..F_13


# ---------------- eight panels ----------------
def rec_def_panel(im, d, box, data, t):
    """递推定义：F_1..F_8 生长柱状图，逐项由两个前驱累加，箭头指示来源。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    x0, y0, x1, y1 = gb
    vals = FIB[:8]
    n = len(vals)
    gx0, gx1 = x0 + 14, x1 - 10
    gy0, gy1 = y0 + 22, y1 - 22
    cw = (gx1 - gx0) / n
    prog = (t / DURATION) * n * 1.55 + 0.35
    cur = min(n - 1, int(prog) % n)
    vmax = max(vals)
    for i, v in enumerate(vals):
        h = (v / vmax) * (gy1 - gy0)
        bx = gx0 + i * cw
        if i > cur:
            col = (36, 40, 46)
            hh = 6
        elif i == cur:
            col = GOLD
            hh = h * min(1.0, max(0.0, prog - i))
        else:
            col = CYAN if i >= cur - 2 else (54, 116, 126)
            hh = h
        d.rectangle((bx + 3, gy1 - hh, bx + cw - 3, gy1), fill=col)
        en_label(d, (bx + cw / 2, gy1 - hh - 8), str(v), 9,
                 WHITE if i <= cur else DIMTEXT, anchor="mb")
        en_label(d, (bx + cw / 2, gy1 + 8), "F%d" % (i + 1), 8, DIMTEXT, anchor="mt")
    if cur >= 2:
        bx_t = gx0 + cur * cw + cw / 2
        h_t = (vals[cur] / vmax) * (gy1 - gy0)
        hy = gy1 - h_t - 6
        for off, col in ((2, CYAN), (1, RED)):
            pi = cur - off
            h_p = (vals[pi] / vmax) * (gy1 - gy0)
            dashed_line(d, (gx0 + pi * cw + cw / 2, gy1 - h_p - 3),
                        (bx_t, hy), col, 4, 3, 1)
        cn_text(None, d, "%d+%d=%d" % (vals[cur - 1], vals[cur - 2], vals[cur]),
                (bx_t, gy0 + 6), 10, GOLD, anchor="mt")
    readout(d, box, "F_n = F_{n-1} + F_{n-2}  (n≥3)", GOLD, 12)


def char_eq_panel(im, d, box, data, t):
    """特征方程：抛物线 r^2-r-1 与 r 轴交点 φ、ψ 的求根动画。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    x0, y0, x1, y1 = gb
    f = pxmap(gb, (-1.55, 2.25), (-1.95, 2.75))
    ox, oy = f(0, 0)
    d.line([(x0, oy), (x1, oy)], fill=(82, 88, 98), width=1)
    d.line([(ox, y0), (ox, y1)], fill=(82, 88, 98), width=1)
    # 抛物线
    pts = []
    for k in range(121):
        r = -1.55 + k * (2.25 + 1.55) / 120.0
        pts.append(f(r, r * r - r - 1))
    d.line(pts, fill=CYAN, width=2)
    # 扫描竖线
    scan = -1.45 + ((t / DURATION) * 2.0 % 1.0) * 3.55
    sx, sy = f(scan, scan * scan - scan - 1)
    dashed_line(d, (sx, y0), (sx, y1), (70, 78, 88), 3, 4, 1)
    d.ellipse((sx - 4, sy - 4, sx + 4, sy + 4), fill=GOLD)
    # 两根
    for r, lab in ((PSI, "psi=-0.618"), (PHI, "phi=1.618")):
        rx, ry = f(r, 0)
        d.ellipse((rx - 5, ry - 5, rx + 5, ry + 5), fill=RED if r < 0 else GOLD)
        en_label(d, (rx, ry + 10), lab, 8, WHITE, anchor="mt")
    cn_text(None, d, "设 a_n = rⁿ 代入，指数消去下标", ((x0 + x1) / 2, y0 + 4), 10, TEXT, anchor="mt")
    readout(d, box, "r²-r-1=0 → r=φ≈1.618, ψ≈-0.618", GOLD, 11)


def general_panel(im, d, box, data, t):
    """通解结构：A·phi^n（增长）与 B·psi^n（衰减振荡）叠加成 F_n。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    x0, y0, x1, y1 = gb
    f = pxmap(gb, (-0.3, 7.7), (-1.0, 13.5))
    ox, oy = f(0, 0)
    d.line([(x0, oy), (x1, oy)], fill=(72, 78, 88), width=1)
    for n in range(8):
        xx, _ = f(n, 0)
        d.line([(xx, y0), (xx, y1)], fill=(36, 40, 46), width=1)
    scan = min(7.5, (t / DURATION) * 9.5)
    # 递推只在整数下标有定义，ψ<0 无实数连续幂，三系列均按整数节点连线
    smooth = np.linspace(0, scan, max(2, int(scan * 25)))
    if len(smooth) > 1:
        d.line([f(n, A_COEF * (PHI ** n)) for n in smooth], fill=(44, 118, 126), width=1)
    ns = [n for n in range(8) if n <= scan]
    if len(ns) > 1:
        d.line([f(n, A_COEF * (PHI ** n)) for n in ns], fill=CYAN, width=2)
        d.line([f(n, B_COEF * (PSI ** n)) for n in ns], fill=RED, width=2)
        d.line([f(n, (PHI ** n - PSI ** n) / math.sqrt(5)) for n in ns], fill=GOLD, width=2)
    for n in ns:
        for val, col, rad in ((A_COEF * PHI ** n, CYAN, 2),
                              (B_COEF * PSI ** n, RED, 2),
                              ((PHI ** n - PSI ** n) / math.sqrt(5), GOLD, 3)):
            px, py = f(n, val)
            d.ellipse((px - rad, py - rad, px + rad, py + rad), fill=col)
    # 图例
    ly = y0 + 10
    for k, (lab, col) in enumerate([("A·φⁿ", CYAN), ("B·ψⁿ", RED), ("F_n", GOLD)]):
        cn_text(None, d, lab, (x0 + 8 + k * 76, ly), 9, col, anchor="lt")
    readout(d, box, "|ψ|<1 衰减，φⁿ 主导增长", TEXT, 11)


def initial_panel(im, d, box, data, t):
    """初值定系数：(A,B) 平面上两条约束直线 a0=0 与 a1=1 的交点。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    x0, y0, x1, y1 = gb
    f = pxmap(gb, (-1.25, 1.25), (-1.25, 1.25))
    ox, oy = f(0, 0)
    d.line([(x0, oy), (x1, oy)], fill=(76, 82, 92), width=1)
    d.line([(ox, y0), (ox, y1)], fill=(76, 82, 92), width=1)
    en_label(d, (x1 - 4, oy - 6), "A", 9, DIMTEXT, anchor="rb")
    en_label(d, (ox + 6, y0 + 4), "B", 9, DIMTEXT, anchor="lt")
    prog = min(1.0, (t / DURATION) * 2.2)
    # 线 1: A + B = 0  => B = -A
    p1 = f(-1.2, 1.2)
    q1 = f(-1.2 + 2.4 * prog, 1.2 - 2.4 * prog)
    d.line([p1, q1], fill=CYAN, width=2)
    # 线 2: phi*A + psi*B = 1 => B = (1 - phi*A)/psi
    def b2(a):
        return (1.0 - PHI * a) / PSI
    # 在视窗内截取有效段
    aa = np.linspace(0.0, 1.2, 60)
    pts2 = [f(a, b2(a)) for a in aa if -1.25 <= b2(a) <= 1.25]
    if len(pts2) > 1:
        m = max(2, int(len(pts2) * prog))
        d.line(pts2[:m], fill=RED, width=2)
    # 交点
    ix, iy = f(A_COEF, B_COEF)
    if prog > 0.72:
        pulse = 5 + 2 * math.sin(t * 4)
        d.ellipse((ix - pulse, iy - pulse, ix + pulse, iy + pulse), outline=GOLD, width=1)
        d.ellipse((ix - 3, iy - 3, ix + 3, iy + 3), fill=GOLD)
        en_label(d, (ix + 9, iy - 8), "(1/√5, -1/√5)", 8, WHITE, anchor="lb")
    cn_text(None, d, "A+B=0", (x0 + 6, y1 - 6), 10, CYAN, anchor="lb")
    cn_text(None, d, "φA+ψB=1", (x0 + 6, y1 - 24), 10, RED, anchor="lb")
    readout(d, box, "两直线唯一交点定出 A、B", GOLD, 11)


def binet_panel(im, d, box, data, t):
    """比内公式：精确整数 F_n 与实数值 (φ^n-ψ^n)/√5 重合，误差 |ψ|^n/√5 收缩。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    x0, y0, x1, y1 = gb
    ns = list(range(1, 9))       # F_1..F_8
    gx0, gx1 = x0 + 14, x1 - 10
    gy0, gy1 = y0 + 20, y1 - 24
    cw = (gx1 - gx0) / len(ns)
    vmax = FIB[7]
    prog = (t / DURATION) * len(ns) * 1.6 + 0.4
    cur = min(len(ns) - 1, int(prog) % len(ns))
    for i, n in enumerate(ns):
        v = FIB[n - 1]
        real = (PHI ** n - PSI ** n) / math.sqrt(5)
        err = abs(PSI) ** n / math.sqrt(5)
        hh = (v / vmax) * (gy1 - gy0)
        bx = gx0 + i * cw
        on = i == cur
        if i <= cur:
            d.rectangle((bx + 3, gy1 - hh, bx + cw - 3, gy1),
                        fill=GOLD if on else (52, 122, 132))
            py = gy1 - (real / vmax) * (gy1 - gy0)
            d.ellipse((bx + cw / 2 - 3, py - 3, bx + cw / 2 + 3, py + 3), fill=RED)
            # 放大 12 倍的误差短横（仅示意收缩）
            eh = min(28.0, err * 12.0 * (gy1 - gy0) / 21.0)
            d.line([(bx + cw - 7, gy1 - hh), (bx + cw - 7, gy1 - hh - eh)], fill=RED, width=2)
            en_label(d, (bx + cw / 2, gy1 - hh - 8), str(v), 9,
                     WHITE if on else DIMTEXT, anchor="mb")
        else:
            d.rectangle((bx + 3, gy1 - 4, bx + cw - 3, gy1), fill=(36, 40, 46))
        en_label(d, (bx + cw / 2, gy1 + 7), "n=%d" % n, 8, DIMTEXT, anchor="mt")
    n = ns[cur]
    real = (PHI ** n - PSI ** n) / math.sqrt(5)
    err = abs(PSI) ** n / math.sqrt(5)
    cn_text(None, d, "n=%d  F_n=%d  φⁿ/√5 误差=%.4f" % (n, FIB[n - 1], err),
            (x0 + 6, y0 + 4), 10, GOLD, anchor="lt")
    readout(d, box, "实数值四舍五入恰好得整数 F_n", TEXT, 11)


def repeated_panel(im, d, box, data, t):
    """重根情形：(r-2)^2=0，a_n=(1+n)2^n，对比基解 2^n 与 n·2^n。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    x0, y0, x1, y1 = gb
    ns = list(range(6))
    gx0, gx1 = x0 + 14, x1 - 10
    gy0, gy1 = y0 + 22, y1 - 24
    cw = (gx1 - gx0) / len(ns)
    vmax = (1 + 5) * (2 ** 5)   # a_5 = 192
    prog = (t / DURATION) * len(ns) * 1.5 + 0.2
    cur = min(len(ns) - 1, int(prog) % len(ns))
    for i, n in enumerate(ns):
        b = 2 ** n
        nb = n * (2 ** n)
        tot = (1 + n) * (2 ** n)
        bx = gx0 + i * cw
        if i <= cur:
            h1 = (b / vmax) * (gy1 - gy0)
            h2 = (nb / vmax) * (gy1 - gy0)
            ht = (tot / vmax) * (gy1 - gy0)
            d.rectangle((bx + 4, gy1 - h1, bx + cw * 0.45, gy1), fill=CYAN)
            d.rectangle((bx + cw * 0.55, gy1 - h2, bx + cw - 4, gy1), fill=RED)
            px, py = bx + cw / 2, gy1 - ht
            d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=GOLD)
            d.line([(bx + 4, py), (bx + cw - 4, py)], fill=GOLD, width=1)
        en_label(d, (bx + cw / 2, gy1 + 8), "n=%d" % n, 8, DIMTEXT, anchor="mt")
    cn_text(None, d, "青: 2ⁿ   红: n·2ⁿ   金: (1+n)2ⁿ",
            (x0 + 6, y0 + 4), 10, TEXT, anchor="lt")
    readout(d, box, "重根 r=2 → 补出 n·2ⁿ 成通解", GOLD, 11)


def matrix_panel(im, d, box, data, t):
    """矩阵幂：状态向量 v_n=[F_{n+1},F_n]^T 逐次被 M 推向特征方向 (φ,1)。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    x0, y0, x1, y1 = gb
    # 宽面板：左右分区，左画向量平面，右画矩阵与数值
    mid = x0 + int((x1 - x0) * 0.62)
    vx0, vy0, vx1, vy1 = x0 + 8, y0 + 18, mid - 8, y1 - 18
    f = pxmap((vx0, vy0, vx1, vy1), (0.0, 36.0), (0.0, 23.0))
    ox, oy = f(0, 0)
    d.line([(vx0, oy), (vx1, oy)], fill=(76, 82, 92), width=1)
    d.line([(ox, vy0), (ox, vy1)], fill=(76, 82, 92), width=1)
    # 特征向量方向 y = x/phi
    p_dir = f(0, 0)
    q_dir = f(36.0, 36.0 / PHI)
    dashed_line(d, p_dir, q_dir, GOLD, 5, 4, 1)
    en_label(d, (q_dir[0] - 2, q_dir[1] - 6), "y=x/φ", 8, GOLD, anchor="rb")
    prog = (t / DURATION) * 9.0
    cur = min(8, int(prog) % 9)
    for n in range(0, 9):
        if n > cur:
            break
        vx, vy = FIB[n], (FIB[n - 1] if n >= 1 else 0)
        if n == 0:
            vx, vy = 1, 0
        px, py = f(vx, vy)
        col = GOLD if n == cur else (CYAN if n > cur - 3 else (58, 112, 122))
        arrow(d, (ox, oy), (px, py), col, 2 if n == cur else 1, 5)
        d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=col)
        if n == cur:
            if px > vx0 + 0.62 * (vx1 - vx0):
                en_label(d, (px - 6, py + 10), "v%d=(%d,%d)" % (n, vx, vy), 8, WHITE, anchor="rb")
            else:
                en_label(d, (px + 6, py - 4), "v%d=(%d,%d)" % (n, vx, vy), 8, WHITE, anchor="lb")
    # 右侧矩阵说明
    rx = mid + 12
    cn_text(None, d, "M = [[1,1],[1,0]]", (rx, y0 + 22), 11, CYAN, anchor="lt")
    cn_text(None, d, "v_0 = (1, 0)ᵀ", (rx, y0 + 56), 11, TEXT, anchor="lt")
    cn_text(None, d, "v_n = Mⁿ v_0", (rx, y0 + 90), 11, GOLD, anchor="lt")
    cn_text(None, d, "M·(φ,1)ᵀ = φ(φ,1)ᵀ", (rx, y0 + 126), 10, DIMTEXT, anchor="lt")
    vn, vp = (FIB[cur], FIB[cur - 1] if cur >= 1 else 0)
    slope = vp / vn if vn else 0
    cn_text(None, d, "n=%d  v=(%d,%d)" % (cur, vn, vp), (rx, y0 + 166), 11, WHITE, anchor="lt")
    cn_text(None, d, "斜率=%.4f" % slope, (rx, y0 + 194), 10, GOLD, anchor="lt")
    readout(d, box, "反复乘 M 逼近特征方向 1/φ≈0.618", TEXT, 11)


def ratio_limit_panel(im, d, box, data, t):
    """黄金比极限：F_{n+1}/F_n 在 φ 两侧交替振荡收敛。"""
    gb = graph_box(box)
    frame_graph(d, gb)
    x0, y0, x1, y1 = gb
    f = pxmap(gb, (0.5, 12.5), (0.95, 2.15))
    # φ 水平渐近线
    p1 = f(0.5, PHI)
    p2 = f(12.5, PHI)
    dashed_line(d, p1, p2, GOLD, 6, 4, 1)
    en_label(d, (x1 - 6, y0 + 6), "φ≈1.618034", 9, GOLD, anchor="rt")
    ratios = [FIB[n] / FIB[n - 1] for n in range(1, 13)]   # F_2/F_1 .. F_13/F_12
    prog = min(12.0, (t / DURATION) * 14.5)
    pts = []
    for n in range(1, 13):
        if n <= prog:
            pts.append(f(n, ratios[n - 1]))
    if len(pts) > 1:
        d.line(pts, fill=CYAN, width=2)
    cur = min(12, max(1, int(prog)))
    for n in range(1, cur + 1):
        px, py = f(n, ratios[n - 1])
        on = (n == cur)
        col = RED if (n % 2 == 0) else CYAN
        r = 4 if on else 2
        d.ellipse((px - r, py - r, px + r, py + r), fill=GOLD if on else col)
        if on:
            if n >= 10:
                en_label(d, (px - 6, py - 12), "%.4f" % ratios[n - 1], 9, WHITE, anchor="rb")
            else:
                en_label(d, (px + 6, py - 10), "%.4f" % ratios[n - 1], 9, WHITE, anchor="lb")
    for n in (2, 4, 6, 8, 10, 12):
        px, _ = f(n, 0.95)
        en_label(d, (px, y1 - 4), str(n), 8, DIMTEXT, anchor="mb")
    readout(d, box, "F(n+1)/F(n) 在 φ 两侧振荡收敛", TEXT, 11)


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
    TITLE_LAYER = _text_layer("线性递推关系", FONT_CN, 36, WHITE)
    SUB_LAYER = _text_layer("L I N E A R   R E C U R R E N C E   R E L A T I O N S", FONT_EN, 11, DIMTEXT)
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
    "线性递推用前几项的线性组合生成后一项：斐波那契 F_n=F_{n-1}+F_{n-2}，两项相加长出整个数列。",
    "关键是设 a_n=rⁿ 代入，指数把下标平移化成幂次，得到特征方程 r²-r-1=0，两根为 φ≈1.618 与 ψ≈-0.618。",
    "两个特征根张成通解 a_n=Aφⁿ+Bψⁿ：因为 |ψ|<1，第二项迅速衰减，第一项指数增长并主导全局。",
    "把初值 a_0=0、a_1=1 代入通解，就是 (A,B) 平面上两条直线求交点，唯一确定 A=1/√5、B=-1/√5。",
    "代回即得比内公式 F_n=(φⁿ-ψⁿ)/√5；误差 |ψ|ⁿ/√5 指数收缩，因此只用 φⁿ/√5 四舍五入就能得到精确整数。",
    "若特征方程出现重根 r，则 rⁿ 与 n·rⁿ 线性无关，通解为 (A+Bn)rⁿ，例如 (r-2)²=0 给出 (1+n)2ⁿ。",
    "二阶递推也可写成矩阵幂 Mⁿ：每乘一次 M，状态向量就被拉向特征向量 (φ,1)，斜率趋于 1/φ，这是快速幂求 F_n 的原理。",
    "于是相邻项之比 F_{n+1}/F_n 在黄金比例两侧交替振荡并收敛：1, 2, 1.5, 1.667, 1.6 … 最终逼近 1.6180339…",
]


SPECS = [
    ("rec_def",    0, 0, 3, rec_def_panel),
    ("char_eq",    0, 1, 3, char_eq_panel),
    ("general",    0, 2, 3, general_panel),
    ("initial",    1, 0, 3, initial_panel),
    ("binet",      1, 1, 3, binet_panel),
    ("repeated",   1, 2, 3, repeated_panel),
    ("matrix",     2, 0, 2, matrix_panel),
    ("ratio_limit",2, 1, 2, ratio_limit_panel),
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
    cn_text(im, d, CAPTIONS[ci], (W // 2, top + 38), 20, WHITE, anchor="mt")
    cn_text(im, d, "现场数值计算 · 四风格轮换之 C 多面板仪表盘", (W // 2, top + 84), 13, DIMTEXT, anchor="mt")
    en_label(d, (W // 2, top + 116), "8 PANELS   ·   LINEAR RECURRENCE RELATIONS", 12, DIMTEXT, anchor="mt")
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
    out = os.path.join(HERE, "lr_silent.mp4")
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
