# -*- coding: utf-8 -*-
"""
无穷级数收敛性图鉴 (Infinite Series Convergence Gallery)
1080x1350 (4:5) 30fps 70s = 2100 frames. Layout 3+3+2 (eight panels).
Self-contained: numpy numeric series + PIL drawing + matplotlib mathtext PNG.
No Manim, no LaTeX. Frames streamed straight into an H.264 yuv420p silent mp4.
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
NFRAMES = int(FPS * DURATION)          # 2100, hard requirement

TOP = 112
ROW_H = [340, 340, 352]
ROW_Y = [TOP, TOP + ROW_H[0] + 12, TOP + ROW_H[0] + ROW_H[1] + 24]
CAPTION_H = 162
MARGIN = 20
GUTTER = 12
HEADER_H = 40                          # Chinese title + formula, one line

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

GAMMA = 0.5772156649015329            # Euler-Mascheroni constant
LN2 = math.log(2.0)


# ---------------- formula PNGs (mathtext, no LaTeX) ----------------
FORMULAS = {
    "geo":   r"$\sum_{n=0}^{\infty}r^{n}=\frac{1}{1-r},\quad |r|<1$",
    "p":     r"$\sum_{n=1}^{\infty}\frac{1}{n^{p}},\quad p>1$",
    "harm":  r"$\sum_{n=1}^{\infty}\frac{1}{n}\sim\ln n\to\infty$",
    "alt":   r"$\sum_{n=1}^{\infty}\frac{(-1)^{n-1}}{n}=\ln 2$",
    "ratio": r"$\lim_{n\to\infty}\frac{a_{n+1}}{a_n}=L<1$",
    "integ": r"$\sum_{n=1}^{\infty}\frac{1}{n^{2}}<1+\int_{1}^{\infty}\frac{dx}{x^{2}}$",
    "cauch": r"$\sum\frac{1}{n\ln n}:\ 2^{k}a_{2^{k}}=\frac{1}{k\ln 2}$",
    "four":  r"$S_N(x)=\frac{4}{\pi}\sum_{k=0}^{N}\frac{\sin((2k+1)x)}{2k+1}$",
}
PANEL_CN = {
    "geo": "几何级数", "p": "p 级数", "harm": "调和级数", "alt": "交错级数",
    "ratio": "比值判别", "integ": "积分判别", "cauch": "柯西凝聚", "four": "傅里叶和",
}


def _fname(key):
    return os.path.join(FORM, key + ".png")


def _render_formula(tex, path, size=19):
    fig = plt.figure(figsize=(0.01, 0.01), dpi=200)
    fig.patch.set_alpha(0)
    fig.text(0, 0, tex, fontsize=size, color="#e6ebf2", va="bottom", ha="left")
    fig.savefig(path, dpi=200, transparent=True, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def ensure_formulas():
    """Changed expr -> delete the same-named PNG first."""
    for key, tex in FORMULAS.items():
        if not os.path.exists(_fname(key)):
            _render_formula(tex, _fname(key), 19)


_FORMULA_CACHE = {}


def formula_img(key):
    if key not in _FORMULA_CACHE:
        _FORMULA_CACHE[key] = Image.open(_fname(key)).convert("RGBA")
    return _FORMULA_CACHE[key]


# ---------------- numeric data (all precomputed with numpy) ----------------
class SeriesData:
    def __init__(self):
        # 1. geometric: r^n, S_n -> 1/(1-r)
        self.n_geo = np.arange(0, 61, dtype=float)

        # 2. p-series: p scans 0.7..2.2; zeta(p) precomputed on a fine grid
        self.n_p = np.arange(1, 161, dtype=float)
        self.pgrid = np.linspace(0.7, 2.2, 151)
        big = np.arange(1, 200001, dtype=float)
        self.zeta = np.array([np.sum(big ** (-q)) for q in self.pgrid])
        self.p_ref = [0.8, 1.0, 1.2, 1.5, 2.0, 2.4]
        self.p_ref_curves = [np.cumsum(self.n_p ** (-q)) for q in self.p_ref]

        # 3. harmonic numbers H_n ~ ln n + gamma
        self.n_h = np.arange(1, 401, dtype=float)
        self.H = np.cumsum(1.0 / self.n_h)
        self.lnH = np.log(self.n_h) + GAMMA

        # 4. alternating harmonic -> ln 2
        self.n_a = np.arange(1, 401, dtype=float)
        self.A = np.cumsum(((-1.0) ** (self.n_a - 1.0)) / self.n_a)

        # 5. ratio test: a_n = n^2 / 2^n, a_{n+1}/a_n -> 1/2
        self.n_r = np.arange(1, 81, dtype=float)
        self.a_r = self.n_r ** 2 / (2.0 ** self.n_r)
        self.r_r = ((self.n_r + 1.0) / self.n_r) ** 2 / 2.0

        # 6. integral test: sum 1/n^2 vs integral of 1/x^2
        self.n_i = np.arange(1, 21, dtype=float)
        self.a_i = 1.0 / self.n_i ** 2
        self.x_i = np.linspace(1.0, 21.0, 300)
        self.y_i = 1.0 / self.x_i ** 2

        # 7. Cauchy condensation: a_n = 1/(n ln n), b_k = 1/(k ln2)
        self.n_c = np.arange(2, 121, dtype=float)
        self.a_c = 1.0 / (self.n_c * np.log(self.n_c))
        self.k_c = np.arange(1, 9, dtype=float)
        self.b_c = 1.0 / (self.k_c * LN2)
        self.block_edges = [2 ** k for k in range(1, 7)]

        # 8. Fourier square-wave partial sums, Gibbs overshoot
        self.x_f = np.linspace(-np.pi, np.pi, 400)
        terms = np.array([np.sin((2 * k + 1) * self.x_f) / (2 * k + 1)
                          for k in range(41)])
        self.S_f = (4.0 / np.pi) * np.cumsum(terms, axis=0)
        self.sq_f = np.sign(np.sin(self.x_f))


# ---------------- drawing helpers ----------------
def cn_text(im, d, text, xy, size, fill, anchor=None):
    d.text(xy, text, font=ImageFont.truetype(FONT_CN, size), fill=fill, anchor=anchor)


def en_label(d, xy, text, size=11, fill=DIMTEXT, anchor=None):
    d.text(xy, text, font=ImageFont.truetype(FONT_EN, size), fill=fill, anchor=anchor)


def panel_base(d, box):
    d.rounded_rectangle(box, radius=8, fill=PANEL_BG, outline=(44, 48, 54), width=1)


def draw_header(d, im, key, box):
    """Chinese name and mathtext formula on ONE line inside the panel header."""
    x0, y0, x1, y1 = box
    pw = x1 - x0
    title = PANEL_CN[key]
    fcn = ImageFont.truetype(FONT_CN, 15)
    bb = d.textbbox((0, 0), title, font=fcn)
    tw = bb[2] - bb[0]
    d.text((x0 + 10, y0 + HEADER_H // 2), title, font=fcn, fill=WHITE, anchor="lm")
    f = formula_img(key)
    avail_w = pw - 10 - tw - 16
    avail_h = HEADER_H - 6
    r = min(avail_w / f.width, avail_h / f.height, 1.0)
    f2 = f.resize((max(1, int(f.width * r)), max(1, int(f.height * r))), Image.LANCZOS)
    im.paste(f2, (x0 + 10 + tw + 8, y0 + (HEADER_H - f2.height) // 2), f2)


def frame_graph(d, px0, py0, px1, py1):
    d.rectangle((px0, py0, px1, py1), outline=(44, 48, 55), width=1)
    for f in (0.25, 0.5, 0.75):
        yy = int(py1 - f * (py1 - py0))
        d.line([(px0, yy), (px1, yy)], fill=(58, 62, 70), width=1)
    for f in (0.25, 0.5, 0.75):
        xx = int(px0 + f * (px1 - px0))
        d.line([(xx, py0), (xx, py1)], fill=(58, 62, 70), width=1)


def plot_line(d, xs, ys, col, width=2, skip_above=None):
    pts = []
    for xv, yv in zip(xs, ys):
        if skip_above is not None and yv > skip_above:
            break
        pts.append((int(xv), int(yv)))
    if len(pts) > 1:
        d.line(pts, fill=col, width=width)


def dashed_h(d, x0, x1, yy, col, dash=5, gap=4, width=1):
    x = x0
    while x < x1:
        d.line([(x, yy), (min(x + dash, x1), yy)], fill=col, width=width)
        x += dash + gap


# ---------------- eight panel painters ----------------
def geo_panel(im, d, box, data, t, gy0):
    x0, y0, x1, y1 = box
    px0, px1 = x0 + 14, x1 - 14
    py0, py1 = gy0 + 8, y1 - 30
    frame_graph(d, px0, py0, px1, py1)
    ymax = 5.2
    r = 0.20 + 0.58 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 23.0))
    pwr = r ** data.n_geo
    S = np.cumsum(pwr)
    lim = 1.0 / (1.0 - r)
    nshow = 8 + int(((t % 9.0) / 9.0) * 52)
    # term bars (faint)
    for i in range(0, min(nshow, 45)):
        bx = px0 + int(i / 60.0 * (px1 - px0))
        by = py1 - int(min(pwr[i], 1.0) * 0.30 * (py1 - py0))
        d.rectangle((bx, by, min(bx + 3, px1), py1), fill=(52, 92, 104))
    # partial sums
    xs = [px0 + i / 60.0 * (px1 - px0) for i in range(nshow)]
    ys = [py1 - min(S[i], ymax) / ymax * (py1 - py0) for i in range(nshow)]
    plot_line(d, xs, ys, CYAN, 2)
    ly = py1 - min(lim, ymax) / ymax * (py1 - py0)
    dashed_h(d, px0, px1, int(ly), GOLD)
    d.ellipse((xs[-1] - 3, ys[-1] - 3, xs[-1] + 3, ys[-1] + 3), fill=WHITE)
    en_label(d, (px1 - 6, py0 + 4), "r=%.2f  Sinf=%.2f" % (r, lim), 10, GOLD, anchor="ra")
    en_label(d, (x0 + 12, y1 - 20), "PARTIAL SUM -> 1/(1-r)", 10, DIMTEXT)


def p_panel(im, d, box, data, t, gy0):
    x0, y0, x1, y1 = box
    px0, px1 = x0 + 14, x1 - 14
    py0, py1 = gy0 + 8, y1 - 30
    frame_graph(d, px0, py0, px1, py1)
    ymax = 4.5
    p = 0.7 + 1.5 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 19.0))
    S = np.cumsum(data.n_p ** (-p))
    zi = float(np.interp(p, data.pgrid, data.zeta))
    # reference curves (dim)
    for ref in data.p_ref_curves:
        xs = [px0 + i / (len(data.n_p) - 1) * (px1 - px0) for i in range(len(data.n_p))]
        ys = [py1 - min(v, ymax) / ymax * (py1 - py0) for v in ref]
        plot_line(d, xs, ys, (54, 70, 78), 1, skip_above=py0)
    nshow = 20 + int(((t % 11.0) / 11.0) * 140)
    xs = [px0 + i / (len(data.n_p) - 1) * (px1 - px0) for i in range(nshow)]
    ys = [py1 - min(S[i], ymax) / ymax * (py1 - py0) for i in range(nshow)]
    plot_line(d, xs, ys, CYAN, 2)
    if zi <= ymax:
        ly = py1 - zi / ymax * (py1 - py0)
        dashed_h(d, px0, px1, int(ly), GOLD)
    col = GREEN if p > 1.0 else RED
    en_label(d, (px1 - 6, py0 + 4), "p=%.2f  zeta~%.2f  %s" %
             (p, zi, "CONV" if p > 1.0 else "DIV"), 10, col, anchor="ra")
    # p slider
    sy = py1 - 6
    d.line([(px0 + 4, sy), (px1 - 4, sy)], fill=(60, 64, 70), width=1)
    sx = px0 + 4 + (p - 0.7) / 1.5 * (px1 - px0 - 8)
    d.polygon([(sx, sy - 4), (sx + 4, sy + 3), (sx - 4, sy + 3)], fill=GOLD)
    en_label(d, (x0 + 12, y1 - 20), "P-SLIDER  ·  CONVERGES IFF p>1", 10, DIMTEXT)


def harm_panel(im, d, box, data, t, gy0):
    x0, y0, x1, y1 = box
    px0, px1 = x0 + 14, x1 - 14
    py0, py1 = gy0 + 8, y1 - 30
    frame_graph(d, px0, py0, px1, py1)
    ymax = 7.0
    nshow = 30 + int(((t % 13.0) / 13.0) * 370)
    xs = [px0 + i / 400.0 * (px1 - px0) for i in range(nshow)]
    ys = [py1 - min(data.H[i], ymax) / ymax * (py1 - py0) for i in range(nshow)]
    plot_line(d, xs, ys, RED, 2)
    lxs = [px0 + i / 400.0 * (px1 - px0) for i in range(nshow)]
    lys = [py1 - min(data.lnH[i], ymax) / ymax * (py1 - py0) for i in range(nshow)]
    plot_line(d, lxs, lys, GOLD, 1)
    d.ellipse((xs[-1] - 3, ys[-1] - 3, xs[-1] + 3, ys[-1] + 3), fill=WHITE)
    en_label(d, (px1 - 6, py0 + 4), "H_n=%.3f  ln n+gamma=%.3f" %
             (data.H[nshow - 1], data.lnH[nshow - 1]), 10, GOLD, anchor="ra")
    en_label(d, (x0 + 12, y1 - 20), "H_n ~ ln n  ·  SLOW DIVERGENCE", 10, DIMTEXT)


def alt_panel(im, d, box, data, t, gy0):
    x0, y0, x1, y1 = box
    px0, px1 = x0 + 14, x1 - 14
    py0, py1 = gy0 + 8, y1 - 30
    frame_graph(d, px0, py0, px1, py1)
    lo, hi = 0.52, 1.05

    def yy(v):
        return py1 - (v - lo) / (hi - lo) * (py1 - py0)

    nshow = 6 + int(((t % 14.0) / 14.0) * 394)
    xs = [px0 + i / 400.0 * (px1 - px0) for i in range(nshow)]
    ys = [yy(data.A[i]) for i in range(nshow)]
    plot_line(d, xs, ys, CYAN, 2)
    dashed_h(d, px0, px1, int(yy(LN2)), GOLD)
    d.ellipse((xs[-1] - 3, ys[-1] - 3, xs[-1] + 3, ys[-1] + 3), fill=WHITE)
    en_label(d, (px1 - 6, py0 + 4), "S_n=%.4f  ln2=0.6931" % data.A[nshow - 1],
             10, GOLD, anchor="ra")
    en_label(d, (x0 + 12, y1 - 20), "ALTERNATING  ·  SQUEEZED TO ln2", 10, DIMTEXT)


def ratio_panel(im, d, box, data, t, gy0):
    x0, y0, x1, y1 = box
    px0, px1 = x0 + 14, x1 - 14
    py0, py1 = gy0 + 8, y1 - 30
    frame_graph(d, px0, py0, px1, py1)
    mid = py0 + int((py1 - py0) * 0.42)
    d.line([(px0, mid), (px1, mid)], fill=(40, 43, 49), width=1)
    # lower lane: term bars a_n
    nshow = 6 + int(((t % 10.0) / 10.0) * 74)
    for i in range(nshow):
        bx = px0 + int(i / 80.0 * (px1 - px0))
        h = int(min(data.a_r[i] / 0.5, 1.0) * (py1 - mid - 12))
        d.rectangle((bx, py1 - h, min(bx + 3, px1), py1), fill=(62, 110, 120))
    # upper lane: ratio r_n -> 0.5
    ry0, ry1 = py0 + 8, mid - 8
    ymax = 1.2

    def ryy(v):
        return ry1 - min(v, ymax) / ymax * (ry1 - ry0)

    xs = [px0 + i / 80.0 * (px1 - px0) for i in range(nshow)]
    ys = [ryy(data.r_r[i]) for i in range(nshow)]
    plot_line(d, xs, ys, GOLD, 2)
    dashed_h(d, px0, px1, int(ryy(0.5)), GREEN)
    en_label(d, (px1 - 6, py0 + 2), "r_n=%.4f  L=0.5" % data.r_r[nshow - 1],
             10, GOLD, anchor="ra")
    en_label(d, (x0 + 12, y1 - 20), "a_n=n^2/2^n  ·  a_{n+1}/a_n -> 1/2", 10, DIMTEXT)


def integ_panel(im, d, box, data, t, gy0):
    x0, y0, x1, y1 = box
    px0, px1 = x0 + 14, x1 - 14
    py0, py1 = gy0 + 8, y1 - 30
    frame_graph(d, px0, py0, px1, py1)
    sx = (px1 - px0) / 21.0
    sy = py1 - py0 - 12

    def X(x):
        return px0 + x * sx

    def Y(v):
        return py1 - min(v, 1.05) * sy

    nshow = 3 + int(((t % 10.0) / 10.0) * 17)
    # shaded area under 1/x^2 up to nshow+1
    poly = [(X(1.0), py1)] + [(X(xv), Y(yv)) for xv, yv in zip(data.x_i, data.y_i) if xv <= nshow + 1]
    poly += [(X(min(nshow + 1, 21.0)), py1)]
    if len(poly) > 2:
        d.polygon(poly, fill=(72, 58, 36))
    # analytic curve
    pts = [(X(xv), Y(yv)) for xv, yv in zip(data.x_i, data.y_i)]
    plot_line(d, [p[0] for p in pts], [p[1] for p in pts], GOLD, 2)
    # rectangle bars (term upper sums)
    for n in range(1, nshow + 1):
        h = Y(data.a_i[n - 1])
        d.rectangle((X(n - 1), h, X(n), py1), outline=(70, 170, 184), width=1)
        d.line([(X(n - 1), h), (X(n), h)], fill=CYAN, width=2)
    en_label(d, (px1 - 6, py0 + 4), "N=%d  sum<%.4f" %
             (nshow, float(np.sum(data.a_i[:nshow]))), 10, GOLD, anchor="ra")
    en_label(d, (x0 + 12, y1 - 20), "SUM 1/n^2 < 1 + INTEGRAL = 2", 10, DIMTEXT)


def cauch_panel(im, d, box, data, t, gy0):
    x0, y0, x1, y1 = box
    px0, px1 = x0 + 14, x1 - 14
    total = y1 - gy0 - 34
    top0, top1 = gy0 + 6, gy0 + int(total * 0.44)
    bot0, bot1 = gy0 + int(total * 0.56), y1 - 28
    # top lane: original terms, log-compressed x
    d.rectangle((px0, top0, px1, top1), outline=(44, 48, 55), width=1)
    logmax = math.log(data.n_c[-1])

    def cx(n):
        return px0 + math.log(n) / logmax * (px1 - px0)

    for n, a in zip(data.n_c, data.a_c):
        h = int(min(a / 0.5, 1.0) * (top1 - top0 - 6))
        xx = cx(n)
        d.line([(xx, top1 - 2), (xx, top1 - 2 - h)], fill=(70, 152, 170), width=1)
    for e in data.block_edges:
        if e <= data.n_c[-1]:
            xx = cx(e)
            d.line([(xx, top0), (xx, top1)], fill=(70, 74, 82), width=1)
    # bottom lane: condensed terms b_k = 1/(k ln2)
    d.rectangle((px0, bot0, px1, bot1), outline=(44, 48, 55), width=1)
    nk = 2 + int(((t % 12.0) / 12.0) * 6)
    bw = (px1 - px0) / 9.0
    for k in range(1, nk + 1):
        bh = min(data.b_c[k - 1] / 1.5, 1.0) * (bot1 - bot0 - 8)
        bx = px0 + k * bw
        d.rectangle((bx - bw * 0.32, bot1 - bh, bx + bw * 0.32, bot1), fill=GOLD)
    en_label(d, (x0 + 12, top0 + 2), "a_n = 1/(n ln n)", 10, CYAN)
    en_label(d, (x0 + 12, bot0 + 2), "b_k = 2^k a_{2^k} = 1/(k ln2)  ->  DIV", 10, GOLD)
    en_label(d, (x0 + 12, y1 - 20), "CAUCHY CONDENSATION  ·  HARMONIC BARS", 10, DIMTEXT)


def four_panel(im, d, box, data, t, gy0):
    x0, y0, x1, y1 = box
    px0, px1 = x0 + 14, x1 - 14
    py0, py1 = gy0 + 8, y1 - 30
    frame_graph(d, px0, py0, px1, py1)
    lo, hi = -1.45, 1.45

    def yy(v):
        return py1 - (v - lo) / (hi - lo) * (py1 - py0)

    xs = [px0 + i / (len(data.x_f) - 1) * (px1 - px0) for i in range(len(data.x_f))]
    # target square wave (dashed gray)
    for i in range(0, len(xs) - 1, 6):
        yv = yy(data.sq_f[i])
        d.line([(xs[i], yv), (xs[min(i + 3, len(xs) - 1)], yv)], fill=(92, 96, 104), width=1)
    N = 1 + int(((t % 14.0) / 14.0) * 39)
    ys = [yy(v) for v in data.S_f[N]]
    plot_line(d, xs, ys, CYAN, 2)
    over = float(np.max(data.S_f[N]))
    # Gibbs marker near the right jump (x ~ 0+)
    jx = int(len(xs) * 0.51)
    d.ellipse((xs[jx] - 3, yy(over) - 3, xs[jx] + 3, yy(over) + 3), outline=GOLD, width=1)
    en_label(d, (px1 - 6, py0 + 4), "N=%d  overshoot=%.3f" % (N, over - 1.0),
             10, GOLD, anchor="ra")
    en_label(d, (x0 + 12, y1 - 20), "FOURIER PARTIAL SUM  ·  GIBBS PHENOMENON", 10, DIMTEXT)


# ---------------- title layers (pre-rendered, fade-in) ----------------
def _text_layer(text, font_path, size, color, anchor="mm"):
    fnt = ImageFont.truetype(font_path, size)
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
    TITLE_LAYER = _text_layer("无穷级数收敛性图鉴", FONT_CN, 36, WHITE)
    SUB_LAYER = _text_layer("I N F I N I T E   S E R I E S", FONT_EN, 13, DIMTEXT)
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
    "几何级数：公比绝对值小于 1，部分和一步步贴住 1/(1−r)。",
    "p 级数：滑过 p，只有 p>1 时那根部分和曲线才肯躺平。",
    "调和级数：每一项都趋近零，部分和却以 ln n 的速度慢慢爬向无穷。",
    "交错级数：一上一下的逼近被越收越紧，最终夹到 ln2。",
    "比值判别法：后项与前项之比趋近 L<1，像几何级数一样把它按收敛。",
    "积分判别法：把 1/n² 画成矩形，曲线下的有限面积给出上界。",
    "柯西凝聚：把 n ln n 按 2 的幂分组，凝聚成发散的调和级数。",
    "傅里叶级数：方波的部分和越加越像，跳点旁那道过冲始终不肯消失。",
]


# ---------------- frame ----------------
SPECS = [
    ("geo",   0, 0, 3, geo_panel),
    ("p",     0, 1, 3, p_panel),
    ("harm",  0, 2, 3, harm_panel),
    ("alt",   1, 0, 3, alt_panel),
    ("ratio", 1, 1, 3, ratio_panel),
    ("integ", 1, 2, 3, integ_panel),
    ("cauch", 2, 0, 2, cauch_panel),
    ("four",  2, 1, 2, four_panel),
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
        painter(im, d, box, data, t, y0 + HEADER_H + 4)

    seg = DURATION / len(CAPTIONS)
    ci = min(int(t / seg), len(CAPTIONS) - 1)
    top = H - CAPTION_H
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((MARGIN, top + 16, W - MARGIN, top + 18), fill=(48, 52, 58))
    d.rectangle((MARGIN, top + 16,
                 MARGIN + int((W - 2 * MARGIN) * idx / NFRAMES), top + 18), fill=CYAN)
    cn_text(im, d, CAPTIONS[ci], (W // 2, top + 38), 23, WHITE, anchor="mt")
    cn_text(im, d, "现场数值计算 · 无预渲染路径", (W // 2, top + 84), 13, DIMTEXT, anchor="mt")
    en_label(d, (W // 2, top + 116), "8 SERIES   ·   LIVE PARTIAL SUMS", 12, DIMTEXT, anchor="mt")
    return im


# ---------------- render entry points ----------------
def render_preview():
    data = SeriesData()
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
    data = SeriesData()
    out = os.path.join(HERE, "infinite_series_silent.mp4")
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
