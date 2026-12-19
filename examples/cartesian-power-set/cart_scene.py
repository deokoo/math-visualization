# -*- coding: utf-8 -*-
"""
笛卡尔积与幂集 (Cartesian Product & Power Set)
1080x1350 (4:5) 30fps 70s = 2100 frames. 风格 C 多面板仪表盘 3+3+2.
Self-contained: numpy numeric + PIL drawing + matplotlib mathtext PNG.
No Manim, no LaTeX. Frames streamed straight into an H.264 yuv420p silent mp4.

八格：
  1 笛卡尔积定义 A×B      2 基数 |A×B|=|A||B|   3 有序对 (a,b)≠(b,a)
  4 不交换性 A×B≠B×A       5 幂集定义 P(A)        6 幂集基数 |P(A)|=2^n
  7 布尔格分层 ΣC(n,k)=2^n  8 特征函数 P(A)≅{0,1}^A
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
    "cart_def":  r"$A\times B=\{(a,b)\mid a\in A,\;b\in B\}$",
    "cart_card": r"$|A\times B|=|A|\cdot|B|$",
    "ordered":   r"$(a,b)=(b,a)\;\Longleftrightarrow\;a=b$",
    "noncomm":   r"$A\times B\neq B\times A\quad(A\neq B)$",
    "power_def": r"$\mathcal{P}(A)=\{S\mid S\subseteq A\}$",
    "power_card":r"$|\mathcal{P}(A)|=2^{|A|}$",
    "lattice":   r"$\sum_{k=0}^{n}\binom{n}{k}=2^{n}$",
    "char":      r"$\mathcal{P}(A)\cong\{0,1\}^{A}$",
}
PANEL_CN = {
    "cart_def": "笛卡尔积", "cart_card": "基数公式", "ordered": "有序对",
    "noncomm": "不交换性", "power_def": "幂集定义", "power_card": "幂集基数",
    "lattice": "布尔格分层", "char": "特征函数",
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


def subset_str(bits, names):
    """bits: int 掩码; names: 元素名列表; 返回形如 {1,3} 或 空集"""
    els = [names[i] for i in range(len(names)) if (bits >> (len(names) - 1 - i)) & 1]
    return "{" + ",".join(els) + "}" if els else "空集"


# ---------------- eight panels ----------------
def cart_def_panel(im, d, box, data, t):
    """笛卡尔积：A×B 网格点阵，横 A 纵 B，扫描高亮当前有序对."""
    gb = graph_box(box)
    frame_graph(d, gb)
    A = ["a", "b", "c", "d"]
    B = ["1", "2", "3"]
    m, n = len(A), len(B)
    x0, y0, x1, y1 = gb
    gx0, gx1 = x0 + 26, x1 - 12
    gy0, gy1 = y0 + 22, y1 - 22
    cw = (gx1 - gx0) / m
    ch = (gy1 - gy0) / n
    cur = int((t / DURATION) * m * n * 2) % (m * n)
    ci, cj = cur // n, cur % n          # i: A 列, j: B 行
    for i in range(m):
        for j in range(n):
            px = gx0 + (i + 0.5) * cw
            py = gy0 + (j + 0.5) * ch
            on = (i == ci and j == cj)
            col = GOLD if on else CYAN
            r = 7 if on else 4
            d.ellipse((px - r, py - r, px + r, py + r), fill=col)
            if cw > 34 and ch > 26:
                en_label(d, (px, py - 14 if on else py - 10), "(%s,%s)" % (A[i], B[j]),
                         8, WHITE if on else DIMTEXT, anchor="mb")
    for i in range(m):
        en_label(d, (gx0 + (i + 0.5) * cw, y0 + 8), A[i], 11, GOLD, anchor="mt")
    for j in range(n):
        en_label(d, (x0 + 12, gy0 + (j + 0.5) * ch), B[j], 11, CYAN, anchor="rm")
    en_label(d, ((gx0 + gx1) / 2, y1 - 6), "A (横) x B (纵)", 9, DIMTEXT, anchor="mb")
    readout(d, box, "当前有序对 (%s,%s) 属于 AxB" % (A[ci], B[cj]), TEXT, 12)


def cart_card_panel(im, d, box, data, t):
    """基数公式：m×n 网格逐格填充，m 行 n 列 = mn 个有序对."""
    gb = graph_box(box)
    frame_graph(d, gb)
    m, n = 5, 4
    x0, y0, x1, y1 = gb
    gx0, gx1 = x0 + 20, x1 - 14
    gy0, gy1 = y0 + 18, y1 - 26
    cw = (gx1 - gx0) / m
    ch = (gy1 - gy0) / n
    filled = int((t / DURATION) * m * n * 1.3)
    for i in range(m):
        for j in range(n):
            idx = j * m + i
            on = idx < filled
            cur = idx == filled - 1
            col = GOLD if cur else (CYAN if on else (30, 34, 40))
            d.rectangle((gx0 + i * cw + 2, gy0 + j * ch + 2,
                         gx0 + (i + 1) * cw - 2, gy0 + (j + 1) * ch - 2), fill=col)
    for i in range(m):
        en_label(d, (gx0 + (i + 0.5) * cw, y0 + 6), str(i + 1), 9, DIMTEXT, anchor="mt")
    for j in range(n):
        en_label(d, (x0 + 8, gy0 + (j + 0.5) * ch), str(j + 1), 9, DIMTEXT, anchor="rm")
    cn_text(None, d, "%d 行 x %d 列 = %d 个格点" % (m, n, m * n),
            (x0 + 10, y1 - 8), 12, GOLD, anchor="lb")
    readout(d, box, "|AxB| = |A| x |B| = %d x %d = %d" % (m, n, m * n), TEXT, 12)


def ordered_panel(im, d, box, data, t):
    """有序对：(a,b) 与 (b,a) 两坐标系镜像，顺序不同即不同点."""
    gb = graph_box(box)
    frame_graph(d, gb)
    A = ["1", "2", "3"]
    B = ["x", "y"]
    x0, y0, x1, y1 = gb
    mid = (x0 + x1) // 2
    # 左：AxB（横 A 3 纵 B 2）；右：BxA（横 B 2 纵 A 3）
    def grid(gxa, gxb, gya, gyb, rax, ray, cur_i, cur_j, title):
        cw = (gxb - gxa) / len(rax)
        ch = (gyb - gya) / len(ray)
        for i in range(len(rax)):
            for j in range(len(ray)):
                px = gxa + (i + 0.5) * cw
                py = gya + (j + 0.5) * ch
                on = (i == cur_i and j == cur_j)
                r = 6 if on else 3
                d.ellipse((px - r, py - r, px + r, py + r), fill=GOLD if on else GRID)
        en_label(d, ((gxa + gxb) / 2, gya - 12), title, 9, CYAN, anchor="mb")
    # 选 a=2(A 索引1), b=x(B 索引0)
    ai, bj = 1, 0
    pad = 12
    gx0, gx1 = x0 + 26, mid - pad
    gy0, gy1 = y0 + 34, y1 - 30
    grid(gx0, gx1, gy0, gy1, A, B, ai, bj, "AxB: (2,x)")
    gx0b, gx1b = mid + pad, x1 - 14
    # BxA 中 (x,2) => 横 B 索引0, 纵 A 索引1
    grid(gx0b, gx1b, gy0, gy1, B, A, bj, ai, "BxA: (x,2)")
    d.line([(mid, y0 + 16), (mid, y1 - 14)], fill=GRID, width=1)
    blink = 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.0)
    col = RED if blink > 0.5 else TEXT
    cn_text(None, d, "顺序不同 => (2,x) 与 (x,2) 是不同点", (x0 + 8, y1 - 8), 11, col, anchor="lb")
    readout(d, box, "(a,b)=(b,a) 当且仅当 a=b", GOLD, 12)


def noncomm_panel(im, d, box, data, t):
    """不交换性：A×B 与 B×A 网格转置，尺寸不同直观不等."""
    gb = graph_box(box)
    frame_graph(d, gb)
    A = ["1", "2"]
    B = ["a", "b", "c"]
    x0, y0, x1, y1 = gb
    mid = (x0 + x1) // 2
    def dots(gxa, gxb, gya, gyb, rax, ray, hi):
        cw = (gxb - gxa) / len(rax)
        ch = (gyb - gya) / len(ray)
        for i in range(len(rax)):
            for j in range(len(ray)):
                px = gxa + (i + 0.5) * cw
                py = gya + (j + 0.5) * ch
                on = (i, j) == hi
                d.rectangle((px - cw * 0.34, py - ch * 0.32, px + cw * 0.34, py + ch * 0.32),
                            fill=GOLD if on else (34, 74, 82))
    gx0, gx1 = x0 + 30, mid - 16
    gy0, gy1 = y0 + 32, y1 - 30
    dots(gx0, gx1, gy0, gy1, A, B, (int(t / 2) % 2, int(t / 3) % 3))
    en_label(d, ((gx0 + gx1) / 2, y0 + 12), "AxB  2x3", 10, CYAN, anchor="mb")
    gx0b, gx1b = mid + 16, x1 - 18
    dots(gx0b, gx1b, gy0, gy1, B, A, (int(t / 3) % 3, int(t / 2) % 2))
    en_label(d, ((gx0b + gx1b) / 2, y0 + 12), "BxA  3x2", 10, RED, anchor="mb")
    d.line([(mid, y0 + 16), (mid, y1 - 14)], fill=GRID, width=1)
    readout(d, box, "A不等于B时 AxB 与 BxA 一般不同", TEXT, 12)


def power_def_panel(im, d, box, data, t):
    """幂集定义：A={1,2,3} 逐个元素的纳入/不纳入决策树，叶子=子集."""
    gb = graph_box(box)
    frame_graph(d, gb)
    names = ["1", "2", "3"]
    x0, y0, x1, y1 = gb
    top = y0 + 30
    lv = (y1 - 40 - top) / 3.0
    # 画完整二叉树 2^3=8 叶
    def node_pos(level, idx):
        cnt = 2 ** level
        span = x1 - x0 - 40
        return (x0 + 20 + span * (idx + 0.5) / cnt, top + level * lv)
    cur_mask = int((t / DURATION) * 8) % 8
    for level in range(4):
        for idx in range(2 ** level):
            px, py = node_pos(level, idx)
            if level == 3:
                d.ellipse((px - 4, py - 4, px + 4, py + 4),
                          fill=GOLD if idx == cur_mask else GRID)
            else:
                d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=(60, 66, 74))
            if level < 3:
                for b in (0, 1):
                    cpx, cpy = node_pos(level + 1, idx * 2 + b)
                    on_path = ((cur_mask >> (2 - level)) & 1) == b
                    d.line([(px, py), (cpx, cpy)],
                           fill=GOLD if on_path else GRID, width=2 if on_path else 1)
    # 0=不选(左),1=选(右)，路径由 cur_mask 的高 3 位决定
    cn_text(None, d, "决策: 每个元素 选/不选", (x0 + 8, y0 + 6), 11, CYAN, anchor="lt")
    cn_text(None, d, "当前叶子 -> " + subset_str(cur_mask, names),
            (x0 + 8, y1 - 8), 12, GOLD, anchor="lb")
    readout(d, box, "P(A) 含空集与 A 本身共 8 个子集", TEXT, 12)


def power_card_panel(im, d, box, data, t):
    """幂集基数：4 位掩码 0000..1111 ↔ 16 个子集，扫描高亮."""
    gb = graph_box(box)
    frame_graph(d, gb)
    names = ["1", "2", "3", "4"]
    x0, y0, x1, y1 = gb
    gx0, gx1 = x0 + 16, x1 - 12
    gy0, gy1 = y0 + 22, y1 - 26
    cols, rows = 4, 4
    cw = (gx1 - gx0) / cols
    ch = (gy1 - gy0) / rows
    cur = int((t / DURATION) * 16 * 1.2) % 16
    for mask in range(16):
        r, c = divmod(mask, cols)
        px0 = gx0 + c * cw
        py0 = gy0 + r * ch
        on = mask == cur
        d.rectangle((px0 + 2, py0 + 2, px0 + cw - 2, py0 + ch - 2),
                    fill=GOLD if on else (30, 40, 46))
        bits = format(mask, "04b")
        en_label(d, (px0 + cw / 2, py0 + ch * 0.38), bits, 10,
                 WHITE if on else CYAN, anchor="mm")
        if cw > 40:
            cn_text(None, d, subset_str(mask, names), (px0 + cw / 2, py0 + ch * 0.75),
                    9, WHITE if on else DIMTEXT, anchor="mm")
    readout(d, box, "2^4 = 16 个子集，掩码逐位独立选 0/1", TEXT, 12)


def lattice_panel(im, d, box, data, t):
    """布尔格 B3：8 子集按基数分 4 层，覆盖连线 + 上升链高亮."""
    gb = graph_box(box)
    frame_graph(d, gb)
    names = ["1", "2", "3"]
    # 各层子集（掩码）
    layers = [[0], [4, 2, 1], [6, 5, 3], [7]]  # 位: 1=高... 用 3 位
    x0, y0, x1, y1 = gb
    top = y0 + 34
    bottom = y1 - 34
    lv = (bottom - top) / 3.0
    def pos(mask):
        k = bin(mask).count("1")
        idx = layers[k].index(mask)
        cnt = len(layers[k])
        return (x0 + 30 + (x1 - x0 - 60) * (idx + 0.5) / cnt, bottom - k * lv)
    # 覆盖关系：S⊂T 且 |T|=|S|+1
    for k in range(3):
        for s in layers[k]:
            for tmask in layers[k + 1]:
                if (s & tmask) == s:
                    p, q = pos(s), pos(tmask)
                    d.line([p, q], fill=(48, 54, 62), width=1)
    # 上升链 0->1->3->7
    chain = [0, 1, 3, 7]
    prog = (t / DURATION) * 4.0
    for i in range(3):
        if prog >= i + 1:
            p, q = pos(chain[i]), pos(chain[i + 1])
            d.line([p, q], fill=GOLD, width=3)
    for k in range(4):
        for mask in layers[k]:
            px, py = pos(mask)
            on_chain = mask in chain
            d.ellipse((px - 6, py - 6, px + 6, py + 6), fill=GOLD if (on_chain and prog >= chain.index(mask)) else (70, 76, 86))
            cn_text(None, d, subset_str(mask, names), (px, py - 12), 9,
                    WHITE if mask in chain else DIMTEXT, anchor="mb")
    for k in range(4):
        en_label(d, (x0 + 8, bottom - k * lv), "C(3,%d)" % k, 8, DIMTEXT, anchor="lm")
    readout(d, box, "C(3,0)+C(3,1)+C(3,2)+C(3,3)=8", GOLD, 12)


def char_panel(im, d, box, data, t):
    """特征函数：子集 S ↔ χ_S∈{0,1}^A，即 A 到 {0,1} 的笛卡尔积."""
    gb = graph_box(box)
    frame_graph(d, gb)
    names = ["1", "2", "3", "4"]
    x0, y0, x1, y1 = gb
    cur = int((t / DURATION) * 16) % 16
    cn_text(None, d, "A = {1,2,3,4}", (x0 + 10, y0 + 8), 13, CYAN, anchor="lt")
    # 上排：子集 S
    py1 = y0 + 66
    cn_text(None, d, "子集 S:", (x0 + 10, py1 - 16), 11, DIMTEXT, anchor="lb")
    cn_text(None, d, subset_str(cur, names), (x0 + 92, py1 - 16), 13, GOLD, anchor="lb")
    # 特征向量 4 格
    gx0, gx1 = x0 + 20, x1 - 16
    cw = (gx1 - gx0) / 4
    fy = y0 + 116
    for i in range(4):
        bit = (cur >> (3 - i)) & 1
        px = gx0 + (i + 0.5) * cw
        col = CYAN if bit else (44, 48, 54)
        d.rounded_rectangle((px - cw * 0.34, fy - 18, px + cw * 0.34, fy + 18),
                            radius=5, fill=col)
        en_label(d, (px, fy), str(bit), 15, WHITE, anchor="mm")
        cn_text(None, d, "元素" + names[i], (px, fy - 26), 9, DIMTEXT, anchor="mb")
    # 箭头到函数记号
    cn_text(None, d, "χ_S : A -> {0,1}", (x0 + 10, y1 - 60), 13, GREEN, anchor="lb")
    cn_text(None, d, "P(A) 与全体 {0,1}^A 一一对应", (x0 + 10, y1 - 30), 11, TEXT, anchor="lb")
    readout(d, box, "每个子集 = 一个特征向量 = 一个函数", DIMTEXT, 12)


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
    TITLE_LAYER = _text_layer("笛卡尔积与幂集", FONT_CN, 36, WHITE)
    SUB_LAYER = _text_layer("C A R T E S I A N   P R O D U C T   /   P O W E R   S E T", FONT_EN, 11, DIMTEXT)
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
    "笛卡尔积：A×B 是所有有序对 (a,b) 的集合，横坐标取自 A、纵坐标取自 B。",
    "基数公式：A 有 m 个元素、B 有 n 个元素，网格正好 m×n 个格点，所以 |A×B|=|A||B|。",
    "有序对：先写谁后写谁很关键，(a,b) 与 (b,a) 是不同点，只有 a=b 时才重合。",
    "不交换性：A×B 与 B×A 把网格整个转置，元素顺序变了，一般并不相等。",
    "幂集：P(A) 是 A 的全部子集组成的集合，空集和 A 自己都算，逐个选或不选长成一棵决策树。",
    "幂集基数：n 个元素各自独立地选在或不在，n 位二进制掩码给出 2 的 n 次方个子集。",
    "布尔格：按包含关系把子集排成哈斯图，第 k 层恰有组合数 C(n,k) 个，各层加起来正好 2 的 n 次方。",
    "特征函数：每个子集对应一个 A 到 {0,1} 的函数，幂集就是全体这样的函数，即集合 {0,1}^A。",
]


SPECS = [
    ("cart_def",   0, 0, 3, cart_def_panel),
    ("cart_card",  0, 1, 3, cart_card_panel),
    ("ordered",    0, 2, 3, ordered_panel),
    ("noncomm",    1, 0, 3, noncomm_panel),
    ("power_def",  1, 1, 3, power_def_panel),
    ("power_card", 1, 2, 3, power_card_panel),
    ("lattice",    2, 0, 2, lattice_panel),
    ("char",       2, 1, 2, char_panel),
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
    en_label(d, (W // 2, top + 116), "8 PANELS   ·   CARTESIAN PRODUCT & POWER SET", 12, DIMTEXT, anchor="mt")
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
    out = os.path.join(HERE, "cart_silent.mp4")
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
