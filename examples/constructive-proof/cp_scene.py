# -*- coding: utf-8 -*-
"""
构造性证明 (Constructive Proof) — 风格 A 经典单主题公式链
核心：要证 ∃x P(x)，显式给出可计算的见证 w 并验证 P(w)。
例一：N=(n+1)!，则 N+2, N+3, ..., N+n+1 是 n 个连续合数（k|N ⇒ k|(N+k)）。
例二：有理数稠密性，mediant 见证 w=(a+c)/(b+d) 严格位于 a/b 与 c/d 之间，
      并反复插入生成 Stern–Brocot 树。
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.
无 Manim、无 LaTeX。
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
DURATION = 22.0
NFRAMES = int(FPS * DURATION)

HERE = os.path.dirname(os.path.abspath(__file__))
FORM = os.path.join(HERE, "formulas")
os.makedirs(FORM, exist_ok=True)

BG = (16, 17, 19)
PANEL = (20, 22, 26)
GRID = (48, 52, 58)
GRID_DIM = (34, 37, 42)
TEXT = (214, 219, 226)
DIMTEXT = (126, 132, 141)
CYAN = (74, 214, 200)
RED = (232, 96, 82)
GOLD = (240, 186, 84)
VIOLET = (172, 138, 226)
WHITE = (238, 240, 243)
GREEN = (116, 214, 140)

import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# ---------------- 数学定义 ----------------
def factorial(n):
    return math.factorial(n)


def run_data(n):
    """返回 (N, [(k, N+k, q=(N+k)//k) for k in 2..n+1])。"""
    N = factorial(n + 1)
    return N, [(k, N + k, (N + k) // k) for k in range(2, n + 2)]


def mediant_ok(a, b, c, d):
    """a/b < (a+c)/(b+d) < c/d 当且仅当 b,d>0 且 ad<bc。"""
    return b > 0 and d > 0 and a * d < b * c


FORMULAS = {
    "f1": r"$\exists x\, P(x)\ \Longleftarrow\ \mathrm{witness}\ w:\ P(w)$",
    "f2": r"$N=(n+1)!,\quad S=\{N+2,N+3,\ldots,N+n+1\}$",
    "f3": r"$k\mid N\ \Longrightarrow\ k\mid(N+k),\quad 2\leq k\leq n+1$",
    "f4": r"$N+k>k\ \Longrightarrow\ N+k\ \mathrm{is\ composite}$",
    "f5": r"$a/b < (a+c)/(b+d) < c/d \quad (ad < bc)$",
}
FORMULA_KEYS = ["f1", "f2", "f3", "f4", "f5"]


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


_FCACHE = {}


def formula_img(key):
    if key not in _FCACHE:
        _FCACHE[key] = Image.open(_fname(key)).convert("RGBA")
    return _FCACHE[key]


def en_text(d, text, xy, size, fill, anchor=None, bold=False):
    f = ImageFont.truetype(FONT_EN_B if bold else FONT_EN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def cn_text(d, text, xy, size, fill, anchor=None):
    f = ImageFont.truetype(FONT_CN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def mix(col, a):
    """与背景混合，a=1 原色、a=0 背景色。"""
    a = min(1.0, max(0.0, a))
    return tuple(int(BG[i] + (col[i] - BG[i]) * a) for i in range(3))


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
    TITLE_LAYER = _text_layer("构造性证明", FONT_CN, 46, WHITE)
    SUB_LAYER = _text_layer("C O N S T R U C T I V E   P R O O F", FONT_EN, 15, CYAN)
    WATER_LAYER = _text_layer("AIMaker-Lab", FONT_EN, 16, DIMTEXT)


def paste_faded(im, layer, cx, cy, fade):
    w, h = layer.size
    xy = (int(cx - w / 2), int(cy - h / 2))
    if fade >= 0.999:
        im.paste(layer, xy, layer)
    else:
        tmp = layer.copy()
        tmp.putalpha(layer.getchannel("A").point(lambda p: int(p * fade)))
        im.paste(tmp, xy, tmp)


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


# ---------------- 时间线 ----------------
PHASES = [
    (0.0,  3.6,  "intro",        "要证「存在 x 使 P(x) 成立」，构造性证明直接给出可计算的见证 w 并验证它。", 0),
    (3.6,  7.2,  "factorial",    "取 N=(n+1)!；当 n=3 时 N=24，考察连续的 N+2=26 到 N+4=28。", 1),
    (7.2,  11.4, "divisibility", "2、3、4 都整除 24，于是分别整除 26、27、28，且都大于自身因子：全是合数。", 2),
    (11.4, 15.0, "arbitrary",    "把 n 增大到 4、5，同一构造给出 4 个、5 个连续合数，对任意 n 都成立。", 3),
    (15.0, 18.8, "mediant",      "有理数稠密性：取 1/3 与 1/2，直接构造见证 w=(1+1)/(3+2)=2/5 落在中间。", 4),
    (18.8, 22.0, "iterate",      "对新区间反复插入分子分母之和，Stern–Brocot 树不断给出新的有理见证。", 4),
]


def phase_at(t):
    for lo, hi, key, cap, hi_line in PHASES:
        if lo <= t < hi:
            return key, cap, hi_line
    return PHASES[-1][2], PHASES[-1][3], PHASES[-1][4]


def phase_progress(t, key):
    for lo, hi, k, _, _ in PHASES:
        if k == key:
            return min(1.0, max(0.0, (t - lo) / (hi - lo)))
    return 1.0


# ---------------- 几何常量 ----------------
P1 = (50, 218, 1030, 578)
P2 = (50, 594, 1030, 946)

CELL_X0 = 100
CELL_W = 104
CELL_GAP = 8
CELL_TOP = 430
CELL_H = 84
TILE_TOP = 300
TILE_H = 38

AXIS_X0, AXIS_X1 = 110, 970
AXIS_Y = 708
AXIS_LO, AXIS_HI = 0.2, 0.6


def cell_rect(idx):
    x = CELL_X0 + idx * (CELL_W + CELL_GAP)
    return (x, CELL_TOP, x + CELL_W, CELL_TOP + CELL_H)


def ax_x(val):
    return AXIS_X0 + (AXIS_X1 - AXIS_X0) * (val - AXIS_LO) / (AXIS_HI - AXIS_LO)


def arrow_down(d, x, y0, y1, col, width=3):
    d.line([(x, y0), (x, y1 - 8)], fill=col, width=width)
    d.polygon([(x, y1), (x - 6, y1 - 10), (x + 6, y1 - 10)], fill=col)


def draw_panel_frame(d, rect, active):
    col = mix(GRID, 0.55 + 0.45 * active)
    d.rounded_rectangle(rect, radius=12, fill=PANEL, outline=col,
                        width=2 if active > 0.8 else 1)


def draw_factorial_panel(d, key, p):
    """上半区：阶乘整除构造连续合数的整数带。"""
    active = 0.35 if key in ("mediant", "iterate") else 1.0
    draw_panel_frame(d, P1, active)

    en_text(d, "EXAMPLE I   ARBITRARILY LONG RUNS OF COMPOSITES",
            (72, 232), 14, mix(CYAN, active), anchor="lt", bold=True)
    cn_text(d, "令 N=(n+1)!，连续 n 个数 N+2 … N+n+1 全是合数",
            (72, 254), 17, mix(WHITE, active), anchor="lt")

    # 当前 n
    if key == "arbitrary":
        n = 4 if p < 0.48 else 5
        sub = (p / 0.48) if p < 0.48 else ((p - 0.48) / 0.52)
    else:
        n = 3
        sub = p
    N, items = run_data(n)

    en_text(d, "INTEGERS AROUND N", (72, 410), 13, mix(DIMTEXT, active), anchor="lt")
    en_text(d, "n = %d    N = (n+1)! = %d" % (n, N),
            (1008, 410), 15, mix(GOLD, active), anchor="rt", bold=True)

    # 因子块 k | N，对齐到 N+k 所在格
    for k, val, q in items:
        idx = k - 1   # N+1 是 idx=0，N+k 是 idx=k-1
        x0, y0, x1, y1 = cell_rect(idx)
        if key == "intro":
            appear = 0.18
        elif key == "factorial":
            appear = smooth(p * 4 - (k - 2))
        elif key == "divisibility":
            appear = 1.0
        else:
            appear = smooth(sub * 4 - (k - 2))
        if appear <= 0.02:
            continue
        col = mix(GOLD, active * appear)
        d.rounded_rectangle((x0, TILE_TOP, x1, TILE_TOP + TILE_H), radius=6,
                            fill=mix((42, 34, 22), active * appear),
                            outline=col, width=2)
        en_text(d, "%d | N" % k, ((x0 + x1) // 2, TILE_TOP + TILE_H // 2 - 2),
                18, col, anchor="mm", bold=True)

        # 整除竖线：divisibility 与之后生长
        if key in ("divisibility", "arbitrary"):
            line_p = smooth(p * 3 - (k - 2)) if key == "divisibility" else smooth(sub * 4 - (k - 2))
            if line_p > 0.02:
                y_end = TILE_TOP + TILE_H + (CELL_TOP - TILE_TOP - TILE_H - 2) * line_p
                arrow_down(d, (x0 + x1) // 2, TILE_TOP + TILE_H + 2, y_end,
                           mix(GOLD, active), width=2)

    # 整数带：idx=0 -> N+1；idx=1..n+1 -> N+k；idx=n+2 -> N+n+2
    total = n + 2
    for idx in range(total):
        x0, y0, x1, y1 = cell_rect(idx)
        val = N + 1 + idx
        k = idx  # idx=1..n 对应格 N+(k+1)，其中因子为 k+1
        is_witness = (1 <= idx <= n)
        if key == "intro":
            lit = 0.22
        elif key == "factorial":
            lit = 0.30 if is_witness else 0.25
            if is_witness:
                lit = 0.30 + 0.70 * smooth(p * 4 - (idx - 1))
        elif key == "divisibility":
            lit = 0.60 + 0.40 * smooth(p * 3 - (idx - 1))
        else:
            lit = 0.45 + 0.55 * smooth(sub * 4 - (idx - 1))
        col = CYAN if key == "factorial" else GREEN
        if not is_witness:
            d.rounded_rectangle((x0, y0, x1, y1), radius=7,
                                fill=(23, 25, 29), outline=mix(GRID, active), width=1)
            en_text(d, str(val), ((x0 + x1) // 2, y0 + 34), 23,
                    mix(DIMTEXT, active), anchor="mm")
            en_text(d, "not ensured", ((x0 + x1) // 2, y0 + 66), 12,
                    mix(DIMTEXT, active * 0.8), anchor="mm")
            continue
        a = active * lit
        fill = (int(BG[0] + (col[0] * 0.18) * a),
                int(BG[1] + (col[1] * 0.18) * a),
                int(BG[2] + (col[2] * 0.18) * a))
        d.rounded_rectangle((x0, y0, x1, y1), radius=7, fill=fill,
                            outline=mix(col, a), width=2 if a > 0.6 else 1)
        en_text(d, str(val), ((x0 + x1) // 2, y0 + 32), 25,
                mix(col, a), anchor="mm", bold=True)
        k = idx + 1
        q = (N + k) // k
        show_decomp = (key not in ("intro", "factorial"))
        dec_a = a if show_decomp else a * 0.35
        en_text(d, "%d × %d" % (k, q), ((x0 + x1) // 2, y0 + 65), 15,
                mix(GOLD, dec_a), anchor="mm")

    # 底部小注
    cn_text(d, "每个 N+k 都被 k 整除且比 k 大，故有非平凡因子，必为合数",
            (72, 546), 16, mix(DIMTEXT, active), anchor="lt")


def draw_mediant_panel(d, key, p):
    """下半区：mediant 见证 + Stern–Brocot 迭代区间。"""
    active = 1.0 if key in ("mediant", "iterate") else 0.42
    draw_panel_frame(d, P2, active)

    en_text(d, "EXAMPLE II   MEDIANT WITNESS BETWEEN RATIONALS",
            (72, 608), 14, mix(CYAN, active), anchor="lt", bold=True)
    cn_text(d, "分子分母相加：w=(a+c)/(b+d) 必落在 a/b 与 c/d 之间",
            (72, 630), 17, mix(WHITE, active), anchor="lt")
    en_text(d, "(a,b)+(c,d)=(a+c,b+d)", (1008, 632), 14,
            mix(GOLD, active), anchor="rt")

    # 数轴 [0.2, 0.6]
    d.line([(AXIS_X0, AXIS_Y), (AXIS_X1, AXIS_Y)], fill=mix(GRID, active), width=2)
    for v in (0.2, 0.3, 0.4, 0.5, 0.6):
        x = ax_x(v)
        d.line([(x, AXIS_Y - 6), (x, AXIS_Y + 6)], fill=mix(GRID, active), width=1)
        en_text(d, "%.1f" % v, (x, AXIS_Y + 13), 12, mix(DIMTEXT, active), anchor="mt")

    xa, xc, xw = ax_x(1 / 3), ax_x(1 / 2), ax_x(2 / 5)
    # 区间括号
    d.line([(xa, 682), (xc, 682)], fill=mix(CYAN, active), width=2)
    d.line([(xa, 682), (xa, 690)], fill=mix(CYAN, active), width=2)
    d.line([(xc, 682), (xc, 690)], fill=mix(CYAN, active), width=2)
    en_text(d, "a/b < c/d", ((xa + xc) // 2, 668), 13, mix(DIMTEXT, active), anchor="mb")

    # 左端 a/b 与右端 c/d
    for x, lab, col in ((xa, "1/3", CYAN), (xc, "1/2", RED)):
        d.ellipse((x - 7, AXIS_Y - 7, x + 7, AXIS_Y + 7), fill=mix(col, active))
        en_text(d, lab, (x, AXIS_Y + 14), 16, mix(col, active), anchor="mt", bold=True)

    # mediant 出现
    med_p = 0.0 if key in ("intro", "factorial", "divisibility", "arbitrary") else smooth(p * 2.2)
    if med_p > 0.02:
        y_drop = AXIS_Y - 42 * (1 - med_p)
        d.line([(xw, 682), (xw, y_drop)], fill=mix(GOLD, active * med_p), width=2)
        rr = 9
        d.ellipse((xw - rr, y_drop - rr, xw + rr, y_drop + rr),
                  fill=mix(GOLD, active * med_p), outline=mix(WHITE, active * med_p), width=2)
        en_text(d, "2/5", (xw, AXIS_Y + 14), 17, mix(GOLD, active * med_p), anchor="mt", bold=True)

    # 迭代区间条（Stern–Brocot）
    it_p = 0.0 if key != "iterate" else smooth(p * 2.0)
    row1, row2 = 780, 828
    if it_p > 0.02:
        # 第一层：拆成 [1/3,2/5] 与 [2/5,1/2]
        d.line([(xa, row1), (xc, row1)], fill=mix(GRID, active * it_p), width=2)
        for x in (xa, xw, xc):
            d.ellipse((x - 4, row1 - 4, x + 4, row1 + 4), fill=mix(GOLD, active * it_p))
        en_text(d, "1/3", (xa, row1 - 10), 13, mix(CYAN, active * it_p), anchor="mb")
        en_text(d, "2/5", (xw, row1 - 10), 13, mix(GOLD, active * it_p), anchor="mb")
        en_text(d, "1/2", (xc, row1 - 10), 13, mix(RED, active * it_p), anchor="mb")

        it_p2 = smooth(it_p * 1.4 - 0.35)
        if it_p2 > 0.02:
            x38, x37 = ax_x(3 / 8), ax_x(3 / 7)
            d.line([(xa, row2), (xw, row2)], fill=mix(CYAN, active * it_p2), width=2)
            d.line([(xw, row2), (xc, row2)], fill=mix(RED, active * it_p2), width=2)
            for x, lab, col in ((x38, "3/8", CYAN), (x37, "3/7", RED)):
                d.ellipse((x - 5, row2 - 5, x + 5, row2 + 5), fill=mix(col, active * it_p2))
                en_text(d, lab, (x, row2 - 10), 13, mix(col, active * it_p2), anchor="mb")
            en_text(d, "1/3", (xa, row2 + 8), 11, mix(DIMTEXT, active * it_p2), anchor="mt")
            en_text(d, "2/5", (xw, row2 + 8), 11, mix(DIMTEXT, active * it_p2), anchor="mt")
            en_text(d, "1/2", (xc, row2 + 8), 11, mix(DIMTEXT, active * it_p2), anchor="mt")
    else:
        # 分子分母相加的分数卡片条（直观解释 mediant）
        bx = [300, 470, 700]
        for j, (num, den, col, lab) in enumerate([(1, 3, CYAN, "a/b"),
                                                   (1, 2, RED, "c/d"),
                                                   (2, 5, GOLD, "w")]):
            x = bx[j]
            card_a = active * (0.35 + 0.65 * med_p) if j == 2 else active
            d.rounded_rectangle((x - 52, row1 - 30, x + 52, row1 + 30), radius=8,
                                fill=mix((24, 27, 32), card_a),
                                outline=mix(col, card_a), width=2)
            en_text(d, str(num), (x, row1 - 12), 20, mix(col, card_a), anchor="mm", bold=True)
            d.line([(x - 24, row1 + 2), (x + 24, row1 + 2)], fill=mix(col, card_a), width=2)
            en_text(d, str(den), (x, row1 + 17), 20, mix(col, card_a), anchor="mm", bold=True)
            en_text(d, lab, (x, row1 + 42), 12, mix(DIMTEXT, card_a), anchor="mt")
        en_text(d, "+", (385, row1), 24, mix(DIMTEXT, active), anchor="mm")
        en_text(d, "→", (585, row1), 24, mix(GOLD, active * med_p), anchor="mm")
        en_text(d, "w - a/b = (bc-ad)/(b(b+d)) > 0   ,   c/d - w = (bc-ad)/(d(b+d)) > 0",
                (W // 2, 890), 15, mix(DIMTEXT, active), anchor="mm")

    # 底部验证条
    if key == "iterate":
        en_text(d, "each interval = one explicit witness  |  bc - ad = 1 > 0",
                (W // 2, 922), 14, mix(GOLD, active * it_p), anchor="mm")
    else:
        en_text(d, "bc - ad = 1×3 - 1×2 = 1 > 0   ,   1/3 < 2/5 < 1/2",
                (W // 2, 922), 15, mix(GOLD, active * (0.35 + 0.65 * med_p)), anchor="mm")


def draw_formula_chain(im, d, hi_line):
    fy = 968
    maxh = 38
    for i, fk in enumerate(FORMULA_KEYS):
        img = formula_img(fk)
        fw, fh = img.size
        maxw = W - 120
        sc = min(1.0, maxw / fw, maxh / fh)
        if sc < 1.0:
            img = img.resize((max(1, int(fw * sc)), max(1, int(fh * sc))), Image.LANCZOS)
        if i == hi_line:
            d.rounded_rectangle((52, fy - 3, W - 52, fy + maxh + 3), radius=6,
                                fill=(30, 32, 37), outline=(70, 74, 82), width=1)
        im.paste(img, (int((W - img.size[0]) // 2), fy + (maxh - img.size[1]) // 2), img)
        fy += 42


def render_frame(idx):
    t = idx / FPS
    key, cap, hi_line = phase_at(t)
    p = phase_progress(t, key)

    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.4)
    paste_faded(im, TITLE_LAYER, W // 2, 42, fade)
    paste_faded(im, SUB_LAYER, W // 2, 90, fade)
    ww, wh = WATER_LAYER.size
    paste_faded(im, WATER_LAYER, W - 14 - ww // 2, 42, fade)

    # 阶段副标
    en_text(d, "EXPLICIT WITNESS  >  NON-CONSTRUCTIVE EXISTENCE",
            (W // 2, 148), 14, mix(CYAN, fade), anchor="mt")
    cn_text(d, "存在性命题的证明：把见证直接造出来",
            (W // 2, 178), 18, mix(WHITE, fade), anchor="mt")

    draw_factorial_panel(d, key, p)
    draw_mediant_panel(d, key, p)
    draw_formula_chain(im, d, hi_line)

    # 底部讲述 + 进度条
    top = 1192
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((40, top + 12, W - 40, top + 14), fill=(48, 52, 58))
    d.rectangle((40, top + 12, 40 + int((W - 80) * idx / NFRAMES), top + 14), fill=CYAN)
    cn_text(d, cap, (W // 2, top + 32), 19, WHITE, anchor="mt")
    en_text(d, "CONSTRUCTIVE PROOF = ALGORITHMIC WITNESS + VERIFICATION",
            (W // 2, top + 76), 12, DIMTEXT, anchor="mt")
    return im


def render_preview():
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i * (NFRAMES - 1) / 20)
        render_frame(idx).resize((W // 2, H // 2), Image.LANCZOS).save(
            os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21", out)


def render_full():
    ensure_formulas()
    init_layers()
    out = os.path.join(HERE, "cp_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-preset", "veryfast", "-crf", "20", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for idx in range(NFRAMES):
        proc.stdin.write(render_frame(idx).tobytes())
        if idx % 300 == 0:
            print("frame", idx, flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError("ffmpeg failed: %s" % rc)
    print("rendered", out, os.path.getsize(out))


if __name__ == "__main__":
    ensure_formulas()
    init_layers()
    if "--preview" in sys.argv:
        render_preview()
    else:
        render_full()
