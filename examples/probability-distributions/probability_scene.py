# -*- coding: utf-8 -*-
"""
概率分布图鉴 (Gallery of Probability Distributions)
1080x1350 (4:5) 30fps 70s = 2100 frames. Layout 3+3+2 (eight panels).
Self-contained: numpy numeric + PIL drawing + matplotlib mathtext PNG.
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
    "normal":  r"$f(x)=\frac{1}{\sigma\sqrt{2\pi}}e^{-\frac{(x-\mu)^2}{2\sigma^2}}$",
    "expo":    r"$f(x)=\lambda e^{-\lambda x},\quad x\geq 0$",
    "uniform": r"$f(x)=\frac{1}{b-a},\quad a\leq x\leq b$",
    "binom":   r"$P(X=k)=\binom{n}{k}p^k(1-p)^{n-k}$",
    "poiss":   r"$P(X=k)=\frac{\lambda^k e^{-\lambda}}{k!}$",
    "geom":    r"$P(X=k)=(1-p)^{k-1}p$",
    "student": r"$t_\nu=\frac{Z}{\sqrt{V/\nu}}$",
    "clt":     r"$\bar X_n\to N(\mu,\sigma^2/n)$",
}
PANEL_CN = {
    "normal": "正态分布", "expo": "指数分布", "uniform": "均匀分布", "binom": "二项分布",
    "poiss": "泊松分布", "geom": "几何分布", "student": "t 分布", "clt": "中心极限定理",
}


def _fname(key):
    return os.path.join(FORM, key + ".png")


def _render_formula(tex, path, size=26):
    # High source resolution -> LANCZOS downscale keeps glyphs crisp on screen.
    fig = plt.figure(figsize=(0.01, 0.01), dpi=320)
    fig.patch.set_alpha(0)
    fig.text(0, 0, tex, fontsize=size, color="#ffffff", va="bottom", ha="left")
    fig.savefig(path, dpi=320, transparent=True, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def ensure_formulas():
    """Changed expr -> delete the same-named PNG first."""
    for key, tex in FORMULAS.items():
        if not os.path.exists(_fname(key)):
            _render_formula(tex, _fname(key), 26)


_FORMULA_CACHE = {}


def formula_img(key):
    if key not in _FORMULA_CACHE:
        _FORMULA_CACHE[key] = Image.open(_fname(key)).convert("RGBA")
    return _FORMULA_CACHE[key]


# ---------------- numeric helpers ----------------
def normal_pdf(x, mu, sig):
    return np.exp(-0.5 * ((np.asarray(x) - mu) / sig) ** 2) / (sig * math.sqrt(2 * math.pi))


def expo_pdf(x, lam):
    return lam * np.exp(-lam * np.asarray(x))


def binom_pmf(n, p):
    k = np.arange(n + 1)
    logc = np.array([math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) for i in k])
    return np.exp(logc + k * math.log(p) + (n - k) * math.log(1 - p))


def poiss_pmf(lam, kmax=40):
    k = np.arange(kmax + 1)
    return np.exp(k * math.log(lam) - lam - np.array([math.lgamma(i + 1) for i in k]))


def geom_pmf(p, kmax=300):
    k = np.arange(1, kmax + 1)
    return (1 - p) ** (k - 1) * p


def student_pdf(x, nu):
    c = math.exp(math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2)) / math.sqrt(nu * math.pi)
    return c * (1 + np.asarray(x) ** 2 / nu) ** (-(nu + 1) / 2)


class DistData:
    def __init__(self):
        rng = np.random.default_rng(20261204)
        # CLT: sample means of n uniforms, n=1..12
        self.clt = {}
        nsamp = 12000
        for n in range(1, 13):
            s = rng.random((nsamp, n)).mean(axis=1)
            hist, edges = np.histogram(s, bins=46, range=(0.0, 1.0), density=True)
            self.clt[n] = (hist, edges)
        self.clt_edges = np.linspace(0, 1, 47)
        # binom/poisson fixed support
        self.kbinom = np.arange(21)
        self.kpoiss = np.arange(41)
        self.kgeom = np.arange(1, 21)


# ---------------- drawing helpers ----------------
def cn_text(im, d, text, xy, size, fill, anchor=None):
    f = ImageFont.truetype(FONT_CN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def en_label(d, xy, text, size=11, fill=DIMTEXT, anchor=None):
    f = ImageFont.truetype(FONT_EN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def panel_base(d, box):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0, x1, y1), radius=8, fill=PANEL_BG, outline=GRID, width=1)


def draw_header(d, im, key, box):
    x0, y0, x1, y1 = box
    title = PANEL_CN[key]
    fcn = ImageFont.truetype(FONT_CN, 21)
    d.text((x0 + 12, y0 + 17), title, font=fcn, fill=WHITE, anchor="lm")
    # Formula gets its own full-width row (no longer squeezed beside the title).
    fimg = formula_img(key)
    fw, fh = fimg.size
    maxw = (x1 - x0) - 24
    maxh = 38
    scale = min(1.0, maxw / fw, maxh / fh)
    if scale < 1.0:
        nw, nh = max(1, int(fw * scale)), max(1, int(fh * scale))
        fimg = fimg.resize((nw, nh), Image.LANCZOS)
        fw, fh = fimg.size
    fx = x0 + 12
    fy = y0 + 30 + (maxh - fh) // 2
    im.paste(fimg, (fx, fy), fimg)
    d.line([(x0 + 10, y0 + HEADER_H), (x1 - 10, y0 + HEADER_H)], fill=GRID, width=1)


def graph_box(box):
    x0, y0, x1, y1 = box
    return (x0 + 34, y0 + HEADER_H + 16, x1 - 16, y1 - 34)


def frame_graph(d, gb):
    x0, y0, x1, y1 = gb
    d.rectangle((x0, y0, x1, y1), outline=GRID, width=1)
    # subtle grid
    for i in range(1, 4):
        yy = y0 + (y1 - y0) * i // 4
        d.line([(x0, yy), (x1, yy)], fill=(36, 39, 44), width=1)
    for i in range(1, 5):
        xx = x0 + (x1 - x0) * i // 5
        d.line([(xx, y0), (xx, y1)], fill=(36, 39, 44), width=1)


def pxmap(gb, xr, yr):
    gx0, gy0, gx1, gy1 = gb
    rx0, rx1 = xr
    ry0, ry1 = yr
    sx = (gx1 - gx0) / (rx1 - rx0)
    sy = (gy1 - gy0) / (ry1 - ry0)
    def f(x, y):
        return (gx0 + (x - rx0) * sx, gy1 - (y - ry0) * sy)
    return f


def plot_line(d, xs, ys, col, m, width=2, skip_above=None):
    pts = []
    for x, y in zip(xs, ys):
        if skip_above is not None and y > skip_above:
            if len(pts) >= 2:
                d.line(pts, fill=col, width=width)
            pts = []
            continue
        pts.append(m(float(x), float(y)))
    if len(pts) >= 2:
        d.line(pts, fill=col, width=width)


def dashed_v(d, gb, x, xr, col, width=1, dash=5, gap=4):
    gx0, gy0, gx1, gy1 = gb
    xx = gx0 + (x - xr[0]) / (xr[1] - xr[0]) * (gx1 - gx0)
    yy = gy0
    while yy < gy1:
        d.line([(xx, yy), (xx, min(yy + dash, gy1))], fill=col, width=width)
        yy += dash + gap


def fill_under(im, d, xs, ys, m, gy1, col, alpha=46):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    pts = [m(float(x), float(y)) for x, y in zip(xs, ys)]
    if len(pts) >= 2:
        base = m(float(xs[0]), 0)[1]
        poly = [pts[0]] + pts + [(pts[-1][0], base), (pts[0][0], base)]
        ld.polygon(poly, fill=col + (alpha,))
    im.paste(layer, (0, 0), layer)


def bars(d, centers, heights, m, col, width=6):
    for c, h in zip(centers, heights):
        x, y = m(float(c), float(h))
        _, yb = m(float(c), 0.0)
        d.line([(int(x), int(y)), (int(x), int(yb))], fill=col, width=width)


def readout(d, box, text, col=TEXT, size=14):
    x0, y0, x1, y1 = box
    cn_text(None, d, text, (x0 + 12, y1 - 22), size, col, anchor="lm")


# ---------------- eight panels ----------------
def normal_panel(im, d, box, data, t):
    gb = graph_box(box)
    frame_graph(d, gb)
    mu = 1.2 * math.sin(2 * math.pi * t / 22.0)
    sig = 0.9 + 0.3 * math.sin(2 * math.pi * t / 15.0 + 0.7)
    xr, yr = (-4.0, 4.0), (0.0, 0.72)
    m = pxmap(gb, xr, yr)
    xs = np.linspace(-4, 4, 200)
    ys = normal_pdf(xs, mu, sig)
    fill_under(im, d, xs, ys, m, gb[3], CYAN, 34)
    plot_line(d, xs, ys, CYAN, m, 2)
    dashed_v(d, gb, mu, xr, GOLD)
    dashed_v(d, gb, mu - sig, xr, (120, 126, 136))
    dashed_v(d, gb, mu + sig, xr, (120, 126, 136))
    d.line([(gb[0], int(m(0, 0)[1])), (gb[2], int(m(0, 0)[1]))], fill=GRID, width=1)
    readout(d, box, "mu=%+.2f  sigma=%.2f  P(|X-mu|<sigma)=68.3%%" % (mu, sig), TEXT, 13)


def expo_panel(im, d, box, data, t):
    gb = graph_box(box)
    frame_graph(d, gb)
    lam = 1.25 + 0.75 * math.sin(2 * math.pi * t / 18.0)
    xr, yr = (0.0, 6.0), (0.0, 2.2)
    m = pxmap(gb, xr, yr)
    xs = np.linspace(0, 6, 200)
    ys = expo_pdf(xs, lam)
    fill_under(im, d, xs, ys, m, gb[3], RED, 32)
    plot_line(d, xs, ys, RED, m, 2, skip_above=2.2)
    mean = 1.0 / lam
    if mean <= 6:
        dashed_v(d, gb, mean, xr, GOLD)
    d.line([(gb[0], int(m(0, 0)[1])), (gb[2], int(m(0, 0)[1]))], fill=GRID, width=1)
    readout(d, box, "lambda=%.2f  E[X]=1/lambda=%.2f  area=1" % (lam, mean), TEXT, 13)


def uniform_panel(im, d, box, data, t):
    gb = graph_box(box)
    frame_graph(d, gb)
    a = -2.4 + 0.6 * math.sin(2 * math.pi * t / 17.0)
    b = 2.0 + 0.7 * math.sin(2 * math.pi * t / 17.0 + 1.4)
    hgt = 1.0 / (b - a)
    mean = (a + b) / 2.0
    xr, yr = (-3.5, 3.5), (0.0, 0.5)
    m = pxmap(gb, xr, yr)
    x0p, ytop = m(a, hgt)
    x1p, yb = m(b, 0.0)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rectangle((int(x0p), int(ytop), int(x1p), int(yb)), fill=CYAN + (40,), outline=CYAN + (180,))
    im.paste(layer, (0, 0), layer)
    d.line([(int(x0p), int(ytop)), (int(x1p), int(ytop))], fill=CYAN, width=2)
    dashed_v(d, gb, mean, xr, GOLD)
    d.line([(gb[0], int(m(0, 0)[1])), (gb[2], int(m(0, 0)[1]))], fill=GRID, width=1)
    readout(d, box, "a=%+.2f  b=%+.2f  density=%.3f  E[X]=%+.2f" % (a, b, hgt, mean), TEXT, 13)


def binom_panel(im, d, box, data, t):
    gb = graph_box(box)
    frame_graph(d, gb)
    p = 0.5 + 0.3 * math.sin(2 * math.pi * t / 20.0)
    n = 20
    k = data.kbinom
    pmf = binom_pmf(n, p)
    xr, yr = (-0.5, 20.5), (0.0, 0.28)
    m = pxmap(gb, xr, yr)
    bars(d, k, pmf, m, CYAN, 6)
    mu = n * p
    sig = math.sqrt(n * p * (1 - p))
    xs = np.linspace(0, 20, 200)
    ys = normal_pdf(xs, mu, sig)
    plot_line(d, xs, ys, GOLD, m, 2, skip_above=0.28)
    d.line([(gb[0], int(m(0, 0)[1])), (gb[2], int(m(0, 0)[1]))], fill=GRID, width=1)
    readout(d, box, "n=20  p=%.2f  E[X]=%.1f  Var=%.2f  gold approx" % (p, mu, mu * (1 - p)), TEXT, 13)


def poiss_panel(im, d, box, data, t):
    gb = graph_box(box)
    frame_graph(d, gb)
    lam = 5.0 + 4.0 * math.sin(2 * math.pi * t / 19.0)
    k = data.kpoiss[:20]
    pmf = poiss_pmf(lam)[:20]
    xr, yr = (-0.5, 19.5), (0.0, 0.42)
    m = pxmap(gb, xr, yr)
    bars(d, k, pmf, m, RED, 6)
    dashed_v(d, gb, lam, xr, GOLD)
    d.line([(gb[0], int(m(0, 0)[1])), (gb[2], int(m(0, 0)[1]))], fill=GRID, width=1)
    readout(d, box, "lambda=%.2f  E[X]=lambda  Var=lambda=%.2f" % (lam, lam), TEXT, 13)


def geom_panel(im, d, box, data, t):
    gb = graph_box(box)
    frame_graph(d, gb)
    p = 0.42 + 0.26 * math.sin(2 * math.pi * t / 16.0)
    k = data.kgeom
    pmf = geom_pmf(p)[:20]
    xr, yr = (0.0, 21.0), (0.0, 0.78)
    m = pxmap(gb, xr, yr)
    bars(d, k, pmf, m, VIOLET, 6)
    d.line([(gb[0], int(m(0, 0)[1])), (gb[2], int(m(0, 0)[1]))], fill=GRID, width=1)
    readout(d, box, "p=%.2f  E[X]=1/p=%.2f  P(X>5)=(1-p)^5" % (p, 1.0 / p), TEXT, 13)


def student_panel(im, d, box, data, t):
    gb = graph_box(box)
    frame_graph(d, gb)
    nu = 1.0 + 29.0 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 24.0))
    xr, yr = (-5.0, 5.0), (0.0, 0.46)
    m = pxmap(gb, xr, yr)
    xs = np.linspace(-5, 5, 240)
    ys = student_pdf(xs, nu)
    ys = np.clip(ys, 0, 0.46)
    plot_line(d, xs, ys, CYAN, m, 2)
    yn = normal_pdf(xs, 0, 1)
    plot_line(d, xs, yn, GOLD, m, 1)
    d.line([(gb[0], int(m(0, 0)[1])), (gb[2], int(m(0, 0)[1]))], fill=GRID, width=1)
    var = "inf" if nu <= 2 else "%.2f" % (nu / (nu - 2))
    readout(d, box, "nu=%.1f  Var=nu/(nu-2)=%s  cyan t / gold N(0,1)" % (nu, var), TEXT, 13)


def clt_panel(im, d, box, data, t):
    gb = graph_box(box)
    frame_graph(d, gb)
    n = max(1, min(12, 1 + int((t % DURATION) / DURATION * 12)))
    hist, edges = data.clt[n]
    centers = (edges[:-1] + edges[1:]) / 2.0
    xr, yr = (0.0, 1.0), (0.0, 5.2)
    m = pxmap(gb, xr, yr)
    bars(d, centers, hist, m, CYAN, 5)
    sig = math.sqrt(1.0 / (12.0 * n))
    xs = np.linspace(0, 1, 200)
    ys = normal_pdf(xs, 0.5, sig)
    plot_line(d, xs, ys, GOLD, m, 2, skip_above=5.2)
    d.line([(gb[0], int(m(0, 0)[1])), (gb[2], int(m(0, 0)[1]))], fill=GRID, width=1)
    readout(d, box, "n=%d  mean=0.5  Var=1/(12n)=%.4f  bars->gold" % (n, 1.0 / (12.0 * n)), TEXT, 13)


# ---------------- title layers ----------------
def _text_layer(text, font_path, size, color):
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
    TITLE_LAYER = _text_layer("概率分布图鉴", FONT_CN, 36, WHITE)
    SUB_LAYER = _text_layer("G A L L E R Y   O F   P R O B A B I L I T Y   D I S T R I B U T I O N S", FONT_EN, 11, DIMTEXT)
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
    "正态分布：mu 定中心、sigma 定宽窄，68% 的概率落在正负一个标准差之内。",
    "指数分布：lambda 越大衰减越快，均值 1/lambda 就是等待时间的期望。",
    "均匀分布：区间上密度恒定，均值落在正中，宽度越大高度越低。",
    "二项分布：n 次独立试验的成功次数，p 拉动整排柱子的重心。",
    "泊松分布：稀有事件的计数，均值与方差都是 lambda，柱子随 lambda 右移。",
    "几何分布：直到首次成功所需的试验次数，尾巴按 (1-p) 的幂次衰减。",
    "t 分布：自由度 nu 越小尾部越厚；nu 增大时逐渐贴紧标准正态。",
    "中心极限定理：样本均值的直方图，样本量越大越像一条钟形曲线。",
]


SPECS = [
    ("normal", 0, 0, 3, normal_panel),
    ("expo", 0, 1, 3, expo_panel),
    ("uniform", 0, 2, 3, uniform_panel),
    ("binom", 1, 0, 3, binom_panel),
    ("poiss", 1, 1, 3, poiss_panel),
    ("geom", 1, 2, 3, geom_panel),
    ("student", 2, 0, 2, student_panel),
    ("clt", 2, 1, 2, clt_panel),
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
    cn_text(im, d, "现场数值计算 · 无预渲染路径", (W // 2, top + 84), 13, DIMTEXT, anchor="mt")
    en_label(d, (W // 2, top + 116), "8 DISTRIBUTIONS   ·   LIVE DENSITIES", 12, DIMTEXT, anchor="mt")
    return im


# ---------------- render entry points ----------------
def render_preview():
    data = DistData()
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
    data = DistData()
    out = os.path.join(HERE, "probability_silent.mp4")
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
