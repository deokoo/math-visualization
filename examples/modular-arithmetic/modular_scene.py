# -*- coding: utf-8 -*-
"""
模运算与同余 (Modular Arithmetic & Congruence)
1080x1350 (4:5) 30fps 70s = 2100 frames. 风格 C 多面板仪表盘 3+3+2.
Self-contained: numpy numeric + PIL drawing + matplotlib mathtext PNG.
No Manim, no LaTeX. Frames streamed straight into an H.264 yuv420p silent mp4.

八格：
  1 带余除法 a=qn+r   2 同余定义 a≡b(mod n)   3 剩余类环 Z_n
  4 模加法 (a+b)mod n 5 模乘法表 Cayley table  6 模逆元 a·x≡1
  7 费马小定理 a^(p-1)≡1(mod p)               8 欧几里得算法 gcd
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
    "division": r"$a=qn+r,\quad 0\leq r<n$",
    "congr":    r"$a\equiv b\;(\mathrm{mod}\;n)\;\Longleftrightarrow\;n\mid(a-b)$",
    "residue":  r"$\mathbb{Z}_n=\{0,1,\ldots,n-1\}$",
    "add":      r"$(a+b)\;\mathrm{mod}\;n$",
    "mult":     r"$c\equiv ab\;(\mathrm{mod}\;n)$",
    "inverse":  r"$ax\equiv 1\;(\mathrm{mod}\;n)$",
    "fermat":   r"$a^{p-1}\equiv 1\;(\mathrm{mod}\;p)$",
    "euclid":   r"$\mathrm{gcd}(a,b)=\mathrm{gcd}(b,a\;\mathrm{mod}\;b)$",
}
PANEL_CN = {
    "division": "带余除法", "congr": "同余的定义", "residue": "剩余类环 Z_n",
    "add": "模加法", "mult": "模乘法表", "inverse": "模逆元",
    "fermat": "费马小定理", "euclid": "欧几里得算法",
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
    d.text((x0 + 12, y0 + 17), title, font=_font(FONT_CN, 21), fill=WHITE, anchor="lm")
    fimg = formula_img(key)
    fw, fh = fimg.size
    maxw = (x1 - x0) - 24
    maxh = 34
    scale = min(1.0, maxw / fw, maxh / fh)
    if scale < 1.0:
        nw, nh = max(1, int(fw * scale)), max(1, int(fh * scale))
        fimg = fimg.resize((nw, nh), Image.LANCZOS)
        fw, fh = fimg.size
    im.paste(fimg, (x0 + 12, y0 + 28 + (maxh - fh) // 2), fimg)
    d.line([(x0 + 10, y0 + HEADER_H), (x1 - 10, y0 + HEADER_H)], fill=GRID, width=1)


def graph_box(box):
    x0, y0, x1, y1 = box
    return (x0 + 34, y0 + HEADER_H + 16, x1 - 16, y1 - 34)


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


def readout(d, box, text, col=TEXT, size=13):
    x0, y0, x1, y1 = box
    cn_text(None, d, text, (x0 + 12, y1 - 22), size, col, anchor="lm")


def gcd(a, b):
    while b:
        a, b = b, a % b
    return a


def modinv(a, n):
    for x in range(1, n):
        if (a * x) % n == 1:
            return x
    return None


def draw_clock(d, cx, cy, r, n, label_color=DIMTEXT, tick=True):
    """画一个 n 等分钟面，返回角度函数与点位函数."""
    import math as _m
    def ang(k):
        return -_m.pi / 2 + 2 * _m.pi * (k % n) / n
    def pos(k, rr=None):
        rr = r if rr is None else rr
        return (cx + rr * _m.cos(ang(k)), cy + rr * _m.sin(ang(k)))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=GRID, width=1)
    if tick:
        for k in range(n):
            px, py = pos(k)
            ix, iy = pos(k, r * 0.86)
            d.line([(ix, iy), (px, py)], fill=GRID, width=1)
            tx, ty = pos(k, r * 0.68)
            en_label(d, (tx, ty), str(k), 10, label_color, anchor="mm")
    return pos, ang


# ---------------- eight panels ----------------
def division_panel(im, d, box, data, t):
    """带余除法：a = qn+r，数轴上整数按 n 分块，余数高亮."""
    gb = graph_box(box)
    frame_graph(d, gb)
    n = 5 + int(2 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 21.0)))   # 5..7
    a = 4 + int((t / DURATION) * 26)                                   # 4..30
    q, r = divmod(a, n)
    xr = (0, 31)
    ybase = gb[3] - 26
    m = pxmap(gb, xr, (0, 1))
    # 数轴
    d.line([(gb[0] + 8, ybase), (gb[2] - 8, ybase)], fill=GRID, width=1)
    # 按 n 分块，交替底色
    for b in range(0, 31, n):
        x0 = m(min(b, 31), 0)[0]
        x1 = m(min(b + n, 31), 0)[0]
        if (b // n) % 2 == 0:
            d.rectangle((x0, ybase - 30, x1, ybase - 4), fill=(30, 34, 40))
        d.line([(x0, ybase - 34), (x0, ybase + 2)], fill=(70, 76, 86), width=1)
    # 完整商段（青）+ 余数段（红）
    qend = m(q * n, 0)[0]
    aend = m(a, 0)[0]
    a0 = m(0, 0)[0]
    d.line([(a0, ybase - 18), (qend, ybase - 18)], fill=CYAN, width=3)
    if r > 0:
        d.line([(qend, ybase - 18), (aend, ybase - 18)], fill=RED, width=3)
    d.ellipse((aend - 5, ybase - 23, aend + 5, ybase - 13), fill=GOLD)
    for k in range(0, 31, n):
        xx = m(k, 0)[0]
        en_label(d, (xx, ybase + 8), str(k), 9, DIMTEXT, anchor="mt")
    cn_text(None, d, "%d = %d x %d + %d" % (a, q, n, r), (gb[0] + 10, gb[1] + 8), 15,
            CYAN, anchor="lt")
    readout(d, box, "商 q=%d  余数 r=%d (0<=r<%d)" % (q, r, n), TEXT, 13)


def congr_panel(im, d, box, data, t):
    """同余定义：a≡b (mod n) ⟺ n | (a-b)，同余的整数落在同一余数格."""
    gb = graph_box(box)
    frame_graph(d, gb)
    n = 7
    a = 3 + int((t / DURATION) * 24)         # 3..27
    k = 1 + int(3 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 13.0)))  # 1..4
    b = a + k * n
    ra, rb = a % n, b % n
    # 两条数轴
    ya = gb[1] + 40
    yb = gb[3] - 34
    xr = (0, 34)
    m = pxmap(gb, xr, (0, 1))
    for yy in (ya, yb):
        d.line([(gb[0] + 8, yy), (gb[2] - 8, yy)], fill=GRID, width=1)
        for g in range(0, 35, n):
            gx = m(min(g, 34), 0)[0]
            d.line([(gx, yy - 6), (gx, yy + 6)], fill=(70, 76, 86), width=1)
            en_label(d, (gx, yy + 10), str(g), 8, DIMTEXT, anchor="mt")
    ax = m(a, 0)[0]
    bx = m(min(b, 34), 0)[0]
    d.ellipse((ax - 5, ya - 5, ax + 5, ya + 5), fill=CYAN)
    d.ellipse((bx - 5, yb - 5, bx + 5, yb + 5), fill=RED)
    # 同余同色余数标记
    cn_text(None, d, "%d mod %d = %d" % (a, n, ra), (gb[0] + 8, ya - 24), 12, CYAN, anchor="lt")
    bshow = b if b <= 34 else a
    cn_text(None, d, "%d mod %d = %d" % (bshow, n, rb), (gb[0] + 8, yb - 30), 12, RED, anchor="lt")
    readout(d, box, "%d 与 %d 相差 %d x %d => 同余" % (a, bshow, k, n), GREEN, 12)


def residue_panel(im, d, box, data, t):
    """剩余类环 Z_n：钟面上 n 个剩余类，指针指向 a mod n."""
    gb = graph_box(box)
    frame_graph(d, gb)
    n = 8
    cx, cy = (gb[0] + gb[2]) // 2, (gb[1] + gb[3]) // 2
    r = min((gb[2] - gb[0]) // 2, (gb[3] - gb[1]) // 2) - 10
    pos, ang = draw_clock(d, cx, cy, r, n)
    a = int((t / DURATION) * 40)
    rem = a % n
    # 高亮当前剩余类扇区
    pa = pos(rem, r * 0.9)
    d.line([(cx, cy), (pa[0], pa[1])], fill=GOLD, width=3)
    d.ellipse((pa[0] - 6, pa[1] - 6, pa[0] + 6, pa[1] + 6), fill=GOLD)
    en_label(d, (cx, cy), str(rem), 18, WHITE, anchor="mm")
    cn_text(None, d, "Z_%d : %d 个等价类" % (n, n), (gb[0] + 8, gb[1] + 6), 12, CYAN, anchor="lt")
    readout(d, box, "%d mod %d = %d" % (a, n, rem), TEXT, 13)


def add_panel(im, d, box, data, t):
    """模加法：钟面上从 a 走 b 步，到 (a+b) mod n."""
    gb = graph_box(box)
    frame_graph(d, gb)
    n = 12
    cx, cy = (gb[0] + gb[2]) // 2, (gb[1] + gb[3]) // 2 + 4
    r = min((gb[2] - gb[0]) // 2, (gb[3] - gb[1]) // 2) - 12
    pos, ang = draw_clock(d, cx, cy, r, n)
    a = (2 + int(t / 3)) % n
    b = 3 + int(5 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 11.0)))   # 3..8
    c = (a + b) % n
    pa = pos(a, r * 0.82)
    pc = pos(c, r * 0.82)
    # 从 a 到 c 的弧线
    pts = []
    steps = b
    for j in range(steps + 1):
        k = a + j
        px, py = pos(k, r * 0.82)
        pts.append((px, py))
    if len(pts) >= 2:
        d.line(pts, fill=CYAN, width=2)
    d.line([(cx, cy), (pa[0], pa[1])], fill=(90, 96, 106), width=2)
    d.line([(cx, cy), (pc[0], pc[1])], fill=GOLD, width=3)
    d.ellipse((pa[0] - 5, pa[1] - 5, pa[0] + 5, pa[1] + 5), fill=CYAN)
    d.ellipse((pc[0] - 6, pc[1] - 6, pc[0] + 6, pc[1] + 6), fill=GOLD)
    readout(d, box, "(%d + %d) mod %d = %d" % (a, b, n, c), TEXT, 13)


def mult_panel(im, d, box, data, t):
    """模乘法表：n×n Cayley 表，颜色编码 (i*j) mod n，扫描线高亮."""
    gb = graph_box(box)
    frame_graph(d, gb)
    n = 8
    x0, y0, x1, y1 = gb
    cw = (x1 - x0 - 30) / n
    ch = (y1 - y0 - 26) / n
    ox, oy = x0 + 26, y0 + 24
    # 扫描位置
    si = int((t / DURATION) * n * 3) % n
    sj = (si + 2) % n
    for i in range(n):
        for j in range(n):
            v = (i * j) % n
            # 颜色按值映射青->紫
            frac = v / max(1, n - 1)
            col = (int(28 + 40 * frac), int(40 + 90 * frac), int(52 + 120 * frac))
            cx0 = ox + j * cw
            cy0 = oy + i * ch
            d.rectangle((cx0 + 1, cy0 + 1, cx0 + cw - 1, cy0 + ch - 1), fill=col)
            if cw > 20 and ch > 16:
                en_label(d, (cx0 + cw / 2, cy0 + ch / 2), str(v), 9, WHITE, anchor="mm")
    # 表头
    for j in range(n):
        en_label(d, (ox + j * cw + cw / 2, oy - 12), str(j), 8, DIMTEXT, anchor="mm")
        en_label(d, (ox - 10, oy + j * ch + ch / 2), str(j), 8, DIMTEXT, anchor="mm")
    # 高亮扫描单元格
    hx0 = ox + sj * cw
    hy0 = oy + si * ch
    d.rectangle((hx0, hy0, hx0 + cw, hy0 + ch), outline=GOLD, width=2)
    val = (si * sj) % n
    readout(d, box, "%d x %d = %d mod %d = %d" % (si, sj, si * sj, n, val), TEXT, 13)


def inverse_panel(im, d, box, data, t):
    """模逆元：n=12，列出与 n 互素的 a 及其逆元，配对连线."""
    gb = graph_box(box)
    frame_graph(d, gb)
    n = 12
    units = [(a, modinv(a, n)) for a in range(1, n) if gcd(a, n) == 1]
    x0, y0, x1, y1 = gb
    # 两列：a 列 / inv 列
    lx = x0 + 40
    rx = x1 - 40
    top = y0 + 20
    rowh = (y1 - top - 16) / max(1, len(units))
    cur = int((t / DURATION) * len(units)) % len(units)
    for idx, (a, inv) in enumerate(units):
        yy = top + idx * rowh + rowh / 2
        col = GOLD if idx == cur else (90, 96, 106)
        d.ellipse((lx - 4, yy - 4, lx + 4, yy + 4), fill=CYAN if idx == cur else GRID)
        d.ellipse((rx - 4, yy - 4, rx + 4, yy + 4), fill=RED if idx == cur else GRID)
        d.line([(lx + 4, yy), (rx - 4, yy)], fill=col, width=2 if idx == cur else 1)
        en_label(d, (lx - 12, yy), str(a), 10, WHITE if idx == cur else DIMTEXT, anchor="rm")
        en_label(d, (rx + 12, yy), str(inv), 10, WHITE if idx == cur else DIMTEXT, anchor="lm")
    a, inv = units[cur]
    en_label(d, ((lx + rx) / 2, y1 - 6), "a x inv =1 (mod %d)" % n, 9, DIMTEXT, anchor="mm")
    readout(d, box, "%d x %d = %d = 1 mod %d" % (a, inv, a * inv, n), TEXT, 13)


def fermat_panel(im, d, box, data, t):
    """费马小定理：p=7，a=2，柱状显示 a^k mod p，k=p-1 时回到 1."""
    gb = graph_box(box)
    frame_graph(d, gb)
    p = 7
    a = 2 + int(2 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 17.0)))  # 2..4
    vals = [pow(a, k, p) for k in range(1, p)]
    x0, y0, x1, y1 = gb
    n = len(vals)
    bw = (x1 - x0 - 24) / n
    base = y1 - 22
    maxh = y1 - y0 - 54
    cur = int((t / DURATION) * n) % n
    for idx, v in enumerate(vals):
        bh = maxh * v / (p - 1)
        bx0 = x0 + 14 + idx * bw
        col = GOLD if idx == n - 1 else (CYAN if idx == cur else (54, 92, 104))
        d.rectangle((bx0 + 2, base - bh, bx0 + bw - 2, base), fill=col)
        en_label(d, (bx0 + bw / 2, base - bh - 8), str(v), 10, WHITE, anchor="mb")
        en_label(d, (bx0 + bw / 2, base + 8), "a^%d" % (idx + 1), 8, DIMTEXT, anchor="mt")
    readout(d, box, "%d^%d = %d mod %d = 1" % (a, p - 1, vals[-1], p), GREEN, 13)


def euclid_panel(im, d, box, data, t):
    """欧几里得算法：a=q·b+r 带余条形，逐步展示辗转相除链."""
    gb = graph_box(box)
    frame_graph(d, gb)
    A, B = 1071, 462
    # 预演算
    chain = []
    x, y = A, B
    while y:
        chain.append((x, y, x // y, x % y))
        x, y = y, x % y
    g = x
    cur = int((t / DURATION) * (len(chain) + 1)) % (len(chain) + 1)
    cn_text(None, d, "gcd(%d,%d)=%d" % (A, B, g), (gb[0] + 10, gb[1] + 6), 14, GOLD, anchor="lt")
    x0, y0, x1, y1 = gb
    rowh = (y1 - y0 - 40) / (len(chain) + 1)
    maxw = x1 - x0 - 120
    for i, (aa, bb, q, r) in enumerate(chain):
        yy = y0 + 34 + i * rowh
        col = GOLD if i == cur else (CYAN if i < cur else GRID)
        bwid = maxw * bb / A
        qwid = maxw * (q * bb) / A
        d.rectangle((x0 + 10, yy, x0 + 10 + qwid, yy + rowh - 6), fill=(34, 74, 82))
        if r:
            d.rectangle((x0 + 10 + qwid, yy, x0 + 10 + qwid + (maxw * r / A), yy + rowh - 6), fill=(92, 44, 44))
        d.rectangle((x0 + 10, yy, x0 + 10 + bwid, yy + rowh - 6), outline=col, width=1)
        cn_text(None, d, "%d = %d x %d + %d" % (aa, q, bb, r),
                (x0 + 20, yy + 1), 11, WHITE if i == cur else DIMTEXT, anchor="lm")
    if cur == len(chain):
        cn_text(None, d, "最后一个非零余数 = %d" % g, (gb[0] + 10, y1 - 6), 12, GREEN, anchor="lm")
    else:
        readout(d, box, "每一步: a = q x b + r", TEXT, 12)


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
    TITLE_LAYER = _text_layer("模运算与同余", FONT_CN, 36, WHITE)
    SUB_LAYER = _text_layer("M O D U L A R   A R I T H M E T I C   /   C O N G R U E N C E", FONT_EN, 11, DIMTEXT)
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
    "带余除法：任何整数除以 n，都能唯一写成 qn+r，余数落在 0 到 n-1 之间。",
    "同余：两个数相差 n 的整数倍，除以 n 就落在同一格，记作 a≡b (mod n)。",
    "剩余类：模 n 把全体整数切成 n 个等价类，钟面上每个刻度就是一个家。",
    "模加法：钟面上从 a 走 b 步，绕过 12 就归零，这就是 (a+b) mod n。",
    "模乘法表：i 行 j 列填 ij mod n，对称的彩色格子藏着乘法的所有规律。",
    "模逆元：与 n 互素的 a 才有逆元，两者相乘余 1，像一把配对的锁和钥匙。",
    "费马小定理：p 为素数时，a 的 p-1 次方除以 p 余 1，幂次绕一圈必回原点。",
    "欧几里得算法：反复用 a=qb+r 替换，余数越来越小，最后非零余数就是最大公因数。",
]


SPECS = [
    ("division", 0, 0, 3, division_panel),
    ("congr",    0, 1, 3, congr_panel),
    ("residue",  0, 2, 3, residue_panel),
    ("add",      1, 0, 3, add_panel),
    ("mult",     1, 1, 3, mult_panel),
    ("inverse",  1, 2, 3, inverse_panel),
    ("fermat",   2, 0, 2, fermat_panel),
    ("euclid",   2, 1, 2, euclid_panel),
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
    en_label(d, (W // 2, top + 116), "8 PANELS   ·   MODULAR ARITHMETIC & CONGRUENCE", 12, DIMTEXT, anchor="mt")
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
    out = os.path.join(HERE, "modular_silent.mp4")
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

