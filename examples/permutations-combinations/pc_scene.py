# -*- coding: utf-8 -*-
"""
排列与组合 (Permutations and Combinations)
1080x1350 (4:5) 30fps 70s = 2100 frames. 风格 C 多面板仪表盘 3+3+2.
Self-contained: numpy numeric + PIL drawing + matplotlib mathtext PNG.
No Manim, no LaTeX. Frames streamed straight into an H.264 yuv420p silent mp4.

八格：
  1 有序与无序              2 排列数 P(n,k)        3 组合与杨辉三角
  4 全排列与阶乘            5 对称与补集            6 二项式定理
  7 重复与多重集            8 圆排列与隔板法
"""
import itertools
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
    "p1_order":  r"$P(3,2)=6,\quad C(3,2)=3$",
    "p2_perm":   r"$P(n,k)=\frac{n!}{(n-k)!}=n(n-1)\cdots(n-k+1)$",
    "p3_pascal": r"$C(n,k)=C(n-1,k-1)+C(n-1,k)$",
    "p4_factor": r"$P(n,n)=n!,\qquad 0!=1$",
    "p5_sym":    r"$C(n,k)=C(n,n-k)$",
    "p6_binom":  r"$(a+b)^n=\sum_{k=0}^{n}C(n,k)a^{n-k}b^k$",
    "p7_multi":  r"$\frac{n!}{n_1!\,n_2!\cdots n_m!},\qquad n^k$",
    "p8_circle": r"$(n-1)!,\qquad C(n+r-1,\ r-1)$",
}
PANEL_CN = {
    "p1_order": "有序与无序", "p2_perm": "排列数 P(n,k)", "p3_pascal": "组合与杨辉三角",
    "p4_factor": "全排列与阶乘", "p5_sym": "对称与补集", "p6_binom": "二项式定理",
    "p7_multi": "重复与多重集", "p8_circle": "圆排列与隔板法",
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
    maxh = 36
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


def readout(d, box, text, col=TEXT, size=11):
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


def chip(d, cx, cy, text, col, w=48, h=24, fill=None, size=12, font=FONT_EN):
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), radius=5,
                        fill=fill or PANEL_BG, outline=col, width=2)
    d.text((cx, cy), text, font=_font(font, size), fill=WHITE if col != DIMTEXT else DIMTEXT,
           anchor="mm")


# ---------------- eight panels ----------------
def p1_order_panel(im, d, box, data, t):
    """从 {A,B,C} 取 2 个：有序 6 个排列，两两折叠成 3 个无序组合。"""
    gb = inner_box(box)
    frame_box(d, gb)
    gx0, gy0, gx1, gy1 = gb
    ord_pairs = ["AB", "AC", "BA", "BC", "CA", "CB"]
    unb_sets = ["AB", "AC", "BC"]
    k = int(t / 3.2) % 6
    en_label(d, (gx0 + 10, gy0 + 11), "ORDERED  6", 10, CYAN, anchor="lm")
    for i, s in enumerate(ord_pairs):
        cx = gx0 + 56 + (i % 3) * 98
        cy = gy0 + 38 + (i // 3) * 32
        chip(d, cx, cy, s, GOLD if i == k else CYAN, w=64, h=25, size=13)
    # 折叠：每两个互为倒序的有序对归并到同一个无序集合，用并列标注避免交叉连线
    en_label(d, (gx0 + 10, gy0 + 108), "UNORDERED  3  (each = 2!)", 10, GOLD, anchor="lm")
    cur_set = ord_pairs[k][0] + ord_pairs[k][1]
    if cur_set == "BA":
        cur_set = "AB"
    elif cur_set == "CA":
        cur_set = "AC"
    elif cur_set == "CB":
        cur_set = "BC"
    for j, s in enumerate(unb_sets):
        cx = gx0 + 56 + j * 98
        cy = gy0 + 144
        on = (s == cur_set)
        chip(d, cx, cy, "{" + s[0] + "," + s[1] + "}", GOLD if on else DIMTEXT,
             w=70, h=27, size=12)
        en_label(d, (cx, cy + 27), "%s = %s" % (s, s[::-1]), 11,
                 GOLD if on else DIMTEXT, anchor="mm")
    readout(d, box, "3取2: 有序6 = 无序3 x 2!", TEXT, 11)


def p2_perm_panel(im, d, box, data, t):
    """排列 P(5,3)：3 个有序槽依次从 5 个候选里不回放入，5x4x3=60。"""
    gb = inner_box(box)
    frame_box(d, gb)
    gx0, gy0, gx1, gy1 = gb
    n, kk = 5, 3
    seq = [5, 4, 3]
    cyc = (t / 2.4) % 4.0          # 0..3 逐槽点亮，末段全亮
    act = min(kk, int(cyc))
    en_label(d, (gx0 + 12, gy0 + 12), "SLOTS  k=3   FROM  n=5", 10, CYAN, anchor="lm")
    slot_w, gap = 76, 18
    sx0 = gx0 + (gx1 - gx0 - kk * slot_w - (kk - 1) * gap) / 2
    for j in range(kk):
        sx = sx0 + j * (slot_w + gap)
        on = (j <= act)
        col = GOLD if j == act else (CYAN if on else GRID)
        d.rounded_rectangle((sx, gy0 + 34, sx + slot_w, gy0 + 82), radius=6,
                            fill=(34, 44, 48) if on else PANEL_BG, outline=col, width=2)
        en_label(d, (sx + slot_w / 2, gy0 + 58), "%d" % seq[j], 22,
                 GOLD if j == act else WHITE if on else DIMTEXT, anchor="mm")
        if j < kk - 1:
            arrow(d, (sx + slot_w + 3, gy0 + 58), (sx + slot_w + gap - 3, gy0 + 58),
                  GOLD if j < act else GRID, 2, 5)
    # 候选池 5 个球，已用变暗
    cands = ["1", "2", "3", "4", "5"]
    used = set()
    # 用固定代表排列映出前 act 步的消耗，仅作直观提示
    for j in range(min(act, kk)):
        used.add(j)
    for i, c in enumerate(cands):
        cx = gx0 + 34 + i * 60
        cy = gy0 + 122
        col = DIMTEXT if i in used else CYAN
        d.ellipse((cx - 15, cy - 15, cx + 15, cy + 15), fill=PANEL_BG, outline=col, width=2)
        en_label(d, (cx, cy), c, 13, col, anchor="mm")
    en_label(d, (gx0 + 12, gy0 + 152), "5 x 4 x 3 = 60", 17, GOLD, anchor="lm")
    readout(d, box, "P(5,3)=5!/(5-3)!=60", TEXT, 11)


def p3_pascal_panel(im, d, box, data, t):
    """杨辉三角 C(n,k)=C(n-1,k-1)+C(n-1,k)，高亮第 5 行滑动 k。"""
    gb = inner_box(box)
    frame_box(d, gb)
    gx0, gy0, gx1, gy1 = gb
    nmax = 6
    cx0 = (gx0 + gx1) / 2
    dx, dy = 46, 27
    y_top = gy0 + 14
    kcur = int(t / 4.0) % (nmax + 1)
    for n in range(nmax + 1):
        y = y_top + n * dy
        for kk in range(n + 1):
            x = cx0 + (kk - n / 2.0) * dx
            v = math.comb(n, kk)
            hl = (n == 5 and kk == kcur)
            par = (n == 4 and kk in (kcur - 1, kcur))
            col = GOLD if hl else (CYAN if par else GRID)
            r = 14 if hl else 12
            d.ellipse((x - r, y - r, x + r, y + r),
                      fill=(46, 40, 26) if hl else PANEL_BG, outline=col,
                      width=2 if (hl or par) else 1)
            en_label(d, (x, y), str(v), 11 if v < 100 else 10,
                     GOLD if hl else WHITE if par else DIMTEXT, anchor="mm")
    if 1 <= kcur <= 4:
        c = math.comb(5, kcur)
        a, b = math.comb(4, kcur - 1), math.comb(4, kcur)
        # 递推连线
        y5 = y_top + 5 * dy
        x5 = cx0 + (kcur - 2.5) * dx
        for kk in (kcur - 1, kcur):
            xp = cx0 + (kk - 2.0) * dx
            d.line([(xp, y_top + 4 * dy + 12), (x5, y5 - 14)], fill=GOLD, width=1)
        readout(d, box, "C(5,%d)=%d+%d=%d" % (kcur, a, b, c), TEXT, 11)
    else:
        readout(d, box, "C(5,%d)=%d; 两端恒为 1" % (kcur, math.comb(5, kcur)), TEXT, 11)


def p4_factor_panel(im, d, box, data, t):
    """4!=24 全排列字典序轮转 + 阶乘增长条 1!,2!,3!,4!,5!。"""
    gb = inner_box(box)
    frame_box(d, gb)
    gx0, gy0, gx1, gy1 = gb
    perms = list(itertools.permutations("ABCD"))
    idx = int(t / 1.6) % len(perms)
    cur = perms[idx]
    en_label(d, (gx0 + 12, gy0 + 11), "LEXICOGRAPHIC  %d/24" % (idx + 1), 10, CYAN, anchor="lm")
    sw, gap = 56, 12
    sx0 = gx0 + (gx1 - gx0 - 4 * sw - 3 * gap) / 2
    for j, ch in enumerate(cur):
        chip(d, sx0 + j * (sw + gap) + sw / 2, gy0 + 48, ch,
             GOLD if j == idx % 4 else CYAN, w=sw, h=34, size=16)
    # 4 x 3 x 2 x 1 = 24
    en_label(d, (gx0 + 12, gy0 + 92), "4 x 3 x 2 x 1 = 24", 14, GOLD, anchor="lm")
    # 阶乘增长条（对数高度）
    vals = [math.factorial(i) for i in range(1, 6)]
    base = gy0 + 166
    for i, v in enumerate(vals):
        bx = gx0 + 24 + i * 56
        bh = 10 + 50 * (math.log1p(v) / math.log1p(120))
        col = GOLD if i == 3 else (CYAN if i < 3 else DIMTEXT)
        d.rectangle((bx, base - bh, bx + 30, base), fill=col if i == 3 else (34, 44, 48),
                    outline=col, width=1)
        en_label(d, (bx + 15, base - bh - 9), str(v), 10, col, anchor="mm")
        en_label(d, (bx + 15, base + 12), "%d!" % (i + 1), 10, DIMTEXT, anchor="mm")
    readout(d, box, "4 个元素全排列 4!=24；0!=1", TEXT, 11)


def p5_sym_panel(im, d, box, data, t):
    """选 k 个 = 不选 n-k 个：C(5,2)=C(5,3)=10，一一配对补集。"""
    gb = inner_box(box)
    frame_box(d, gb)
    gx0, gy0, gx1, gy1 = gb
    pairs = list(itertools.combinations(range(1, 6), 2))
    idx = int(t / 3.0) % len(pairs)
    sub = pairs[idx]
    comp = tuple(x for x in range(1, 6) if x not in sub)
    en_label(d, (gx0 + 18, gy0 + 12), "CHOOSE 2", 10, GOLD, anchor="lm")
    en_label(d, (gx1 - 18, gy0 + 12), "LEAVE 3", 10, CYAN, anchor="rm")
    left_cx, right_cx = gx0 + 74, gx1 - 74
    for i, v in enumerate(range(1, 6)):
        cy = gy0 + 46 + i * 28
        inc = v in sub
        c = GOLD if inc else DIMTEXT
        d.ellipse((left_cx - 12, cy - 12, left_cx + 12, cy + 12),
                  fill=(46, 40, 26) if inc else PANEL_BG, outline=c, width=2 if inc else 1)
        en_label(d, (left_cx, cy), str(v), 11, c, anchor="mm")
        cc = CYAN if not inc else DIMTEXT
        d.ellipse((right_cx - 12, cy - 12, right_cx + 12, cy + 12),
                  fill=(24, 42, 46) if not inc else PANEL_BG, outline=cc,
                  width=2 if not inc else 1)
        en_label(d, (right_cx, cy), str(v), 11, cc, anchor="mm")
        if inc:
            arrow(d, (left_cx + 14, cy), (right_cx - 14, cy), GRID, 1, 5)
    mid = (gx0 + gx1) / 2
    en_label(d, (mid, gy0 + 94), "1-1", 12, WHITE, anchor="mm")
    # 第 5 行系数对称条 1,5,10,10,5,1
    row5 = [math.comb(5, j) for j in range(6)]
    bx0 = gx0 + 26
    for j, v in enumerate(row5):
        bx = bx0 + j * 44
        bh = 6 + 24 * v / 10.0
        col = GOLD if j == 2 else (CYAN if j == 3 else GRID)
        d.rectangle((bx, gy1 - 14 - bh, bx + 26, gy1 - 14),
                    fill=(46, 40, 26) if j == 2 else (24, 42, 46) if j == 3 else PANEL_BG,
                    outline=col, width=1)
        en_label(d, (bx + 13, gy1 - 14 - bh - 8), str(v), 9, col, anchor="mm")
    readout(d, box, "C(5,2)=C(5,3)=10; {%s} <-> {%s}" %
            (",".join(map(str, sub)), ",".join(map(str, comp))), TEXT, 10)


def p6_binom_panel(im, d, box, data, t):
    """(a+b)^4 五项系数 1,4,6,4,1 = C(4,k)，逐项高亮与柱图对应。"""
    gb = inner_box(box)
    frame_box(d, gb)
    gx0, gy0, gx1, gy1 = gb
    labels = ["a⁴", "4a³b", "6a²b²", "4ab³", "b⁴"]
    coeffs = [math.comb(4, k) for k in range(5)]
    k = int(t / 2.4) % 5
    en_label(d, (gx0 + 12, gy0 + 10), "(a+b)^4  EXPANSION", 10, CYAN, anchor="lm")
    for j, lb in enumerate(labels):
        cx = gx0 + 38 + j * 58
        cy = gy0 + 48
        chip(d, cx, cy, lb, GOLD if j == k else CYAN, w=54, h=28, size=11)
    base = gy1 - 20
    for j, v in enumerate(coeffs):
        bx = gx0 + 18 + j * 58
        bh = 10 + 66 * v / 6.0
        col = GOLD if j == k else CYAN
        d.rectangle((bx, base - bh, bx + 40, base),
                    fill=(46, 40, 26) if j == k else (34, 44, 48), outline=col, width=1)
        en_label(d, (bx + 20, base - bh - 9), str(v), 10, col, anchor="mm")
        en_label(d, (bx + 20, base + 11), "C(4,%d)" % j, 9, DIMTEXT, anchor="mm")
    readout(d, box, "系数 1,4,6,4,1; 总和 2^4=16", TEXT, 11)


def p7_multi_panel(im, d, box, data, t):
    """上：3 位码允许重复 3^3=27 vs 不可重复 P(3,3)=6；下：AABC 多重集 4!/2!=12。"""
    gb = inner_box(box)
    frame_box(d, gb)
    gx0, gy0, gx1, gy1 = gb
    digits = ["1", "2", "3"]
    step = int(t / 1.8) % 9
    en_label(d, (gx0 + 12, gy0 + 9), "REPEAT  3^3=27", 10, GOLD, anchor="lm")
    en_label(d, (gx0 + 12, gy0 + 88), "NO REPEAT  P(3,3)=6", 10, CYAN, anchor="lm")
    for row, (rep, col) in enumerate([(True, GOLD), (False, CYAN)]):
        y = gy0 + 40 + row * 79
        if rep:
            vals = [digits[(step + j) % 3] for j in range(3)]
        else:
            perm = list(itertools.permutations(digits))[step % 6]
            vals = list(perm)
        for j, v in enumerate(vals):
            cx = gx0 + 62 + j * 56
            chip(d, cx, y, v, col, w=40, h=28, size=13)
            if j < 2:
                arrow(d, (cx + 22, y), (cx + 34, y), GRID, 1, 4)
        en_label(d, (gx0 + 12, y), "x" if row == 0 else "!", 11, DIMTEXT, anchor="lm")
    # 多重集 AABC
    en_label(d, (gx0 + 12, gy1 - 56), "AABC:  4! / 2! = 12", 11, VIOLET, anchor="lm")
    ms = ["A", "A", "B", "C"]
    sw = 42
    sx0 = gx0 + 12
    for j, ch in enumerate(ms):
        chip(d, sx0 + j * (sw + 8) + sw / 2, gy1 - 26, ch,
             GOLD if j < 2 else VIOLET, w=sw, h=24, size=12)
    readout(d, box, "可重 n^k; 重复元素除以阶乘", TEXT, 11)


def p8_circle_panel(im, d, box, data, t):
    """左：5 人围圆桌旋转等价 (5-1)!=24；右：7 星 2 隔板 C(9,2)=36。"""
    gb = inner_box(box)
    frame_box(d, gb)
    gx0, gy0, gx1, gy1 = gb
    mid = (gx0 + gx1) / 2
    d.line([(mid, gy0 + 6), (mid, gy1 - 8)], fill=GRID, width=1)
    # 左：圆排列
    cx, cy, rad = gx0 + 76, gy0 + 94, 44
    d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=GRID, width=1)
    rot = 2 * math.pi * (t / 9.0) / 5.0
    for i in range(5):
        a = -math.pi / 2 + i * 2 * math.pi / 5 + rot
        px, py = cx + rad * math.cos(a), cy + rad * math.sin(a)
        d.ellipse((px - 12, py - 12, px + 12, py + 12), fill=PANEL_BG,
                  outline=GOLD if i == 0 else CYAN, width=2)
        en_label(d, (px, py), str(i + 1), 11, GOLD if i == 0 else WHITE, anchor="mm")
    en_label(d, (cx, gy0 + 12), "ROUND TABLE", 10, GOLD, anchor="mm")
    en_label(d, (cx, gy1 - 34), "5!/5 = 4! = 24", 12, GOLD, anchor="mm")
    # 右：隔板法 7 星 + 2 板
    sx0 = mid + 16
    en_label(d, (sx0 + 68, gy0 + 12), "STARS & BARS", 10, CYAN, anchor="mm")
    # 7 星 + 2 板共 9 个位置，从 9 个位置选 2 个放板：C(9,2)=36
    bars = list(itertools.combinations(range(9), 2))
    b1, b2 = bars[int(t / 2.0) % len(bars)]
    star_y = gy0 + 66
    for i in range(9):
        px = sx0 + 14 + i * 16
        if i in (b1, b2):
            d.line([(px, star_y - 22), (px, star_y + 22)], fill=GOLD, width=3)
        else:
            d.ellipse((px - 5, star_y - 5, px + 5, star_y + 5), fill=CYAN)
    # 三个盒子的球数（板可在两端，允许空盒）
    c1, c2, c3 = b1, b2 - b1 - 1, 8 - b2
    en_label(d, (sx0 + 68, star_y + 44), "(%d, %d, %d)" % (c1, c2, c3), 13, WHITE, anchor="mm")
    en_label(d, (sx0 + 68, gy1 - 34), "C(9,2) = 36", 12, CYAN, anchor="mm")
    readout(d, box, "圆排列 (n-1)!; 隔板 C(n+r-1,r-1)", TEXT, 10)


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
    TITLE_LAYER = _text_layer("排列与组合", FONT_CN, 36, WHITE)
    SUB_LAYER = _text_layer("P E R M U T A T I O N S   &   C O M B I N A T I O N S", FONT_EN, 11, DIMTEXT)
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
    "从三个元素取两个，交换次序得到六个排列；忽略次序两两合并，只剩三个组合。",
    "排列按位置依次填充，五个候选放进三个有序槽，乘法原理给出 5×4×3=60 种。",
    "杨辉三角每个内点等于肩上两数之和，组合数 C(n,k) 就这样逐层递推生长。",
    "n 个不同元素全排列是 n!；四个元素按字典序轮转，恰好走遍 24 种排法。",
    "选出 k 个与留下 n−k 个一一对应，所以 C(n,k)=C(n,n−k)，杨辉三角左右对称。",
    "二项式展开中 a^(n−k)b^k 的系数正是 C(n,k)，五个系数相加便得到 2 的 4 次方。",
    "允许重复每位独立选择得 n^k；出现相同元素时，全排列要除以重复元素的阶乘。",
    "围圆桌旋转视为同一种，五个得 4!=24；七个相同球入三盒，两道隔板给出 36 种。",
]


SPECS = [
    ("p1_order",  0, 0, 3, p1_order_panel),
    ("p2_perm",   0, 1, 3, p2_perm_panel),
    ("p3_pascal", 0, 2, 3, p3_pascal_panel),
    ("p4_factor", 1, 0, 3, p4_factor_panel),
    ("p5_sym",    1, 1, 3, p5_sym_panel),
    ("p6_binom",  1, 2, 3, p6_binom_panel),
    ("p7_multi",  2, 0, 2, p7_multi_panel),
    ("p8_circle", 2, 1, 2, p8_circle_panel),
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
    en_label(d, (W // 2, top + 116), "8 PANELS   ·   PERMUTATIONS AND COMBINATIONS", 12, DIMTEXT, anchor="mt")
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
    out = os.path.join(HERE, "pc_silent.mp4")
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
