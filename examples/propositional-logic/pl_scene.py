#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""命题逻辑与真值表 (Propositional Logic & Truth Tables) —— 风格 B 离散豁免版

离散主题遇 B：保留 B 的暗底质感 / 青红边缘 / 琥珀临界线 / 极简排版 / 缓慢平滑运动，
主体换成该主题的离散几何图示（布尔方格、真值表逐列生长、蕴含唯一假临界行、
德摩根逐行比对、主析取范式极小项），不套连续曲面。

核心内容（p, q 两个原子命题，4 种真值指派）：
  - 5 个联结词：¬p, p∧q, p∨q, p→q, p↔q
  - 蕴含唯一假：p→q ≡ ¬p∨q ≡ ¬q→¬p（逆否等价）
  - 德摩根律：¬(p∧q) ≡ ¬p∨¬q；¬(p∨q) ≡ ¬p∧¬q（逐行比对）
  - F=(p→q)∧(p∨q) ≡ q，主析取范式 (¬p∧q)∨(p∧q) = Σm(1,3)，可满足式
1080×1350 / 30fps / 22s，纯 numpy + PIL 逐帧，无 Manim、无 LaTeX。
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import matplotlib as _mpl
_mpl.use("Agg")
import matplotlib.pyplot as plt

W, H = 1080, 1350
FPS = 30
DURATION = 22.0
NFRAMES = int(FPS * DURATION)

HERE = os.path.dirname(os.path.abspath(__file__))
FORM = os.path.join(HERE, "formulas")
os.makedirs(FORM, exist_ok=True)

# ---------------- 颜色（风格 B 暗底质感）----------------
BG = (18, 17, 16)
GRID = (70, 68, 64)
GRID_DIM = (48, 47, 45)
TEXT = (232, 228, 218)
DIM = (120, 118, 112)
CYAN = (78, 214, 200)
CYAN_DIM = (44, 120, 116)
RED = (234, 104, 88)
RED_DIM = (126, 62, 56)
AMBER = (224, 156, 88)
WHITE = (240, 238, 232)

_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")
FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

CN_F = {}
EN_F = {}
TITLE = SUB = WATER = None

# ---------------- 数学：真值函数 ----------------
def truth(p, q):
    """返回 ¬p, p∧q, p∨q, p→q, p↔q 的布尔元组。"""
    return (not p, p and q, p or q, (not p) or q, p == q)


ASSIGN = [(False, False), (False, True), (True, False), (True, True)]
ROWS = [(p, q, *truth(p, q)) for p, q in ASSIGN]

FORMULAS = {
    "f0": r"$p,q\in\{\mathrm{T},\mathrm{F}\}\quad\Longrightarrow\quad 2^2=4\ \mathrm{assignments}$",
    "f1": r"$\neg p\qquad p\wedge q\qquad p\vee q\qquad p\to q\qquad p\leftrightarrow q$",
    "f2": r"$p\to q\ \Longleftrightarrow\ \neg p\vee q\ \Longleftrightarrow\ \neg q\to\neg p$",
    "f3": r"$\neg(p\wedge q)\ \Longleftrightarrow\ \neg p\vee\neg q$",
    "f4": r"$\neg(p\vee q)\ \Longleftrightarrow\ \neg p\wedge\neg q$",
    "f5": r"$F=(p\to q)\wedge(p\vee q)\ \Longleftrightarrow\ \Sigma m(1,3)\ \equiv\ q$",
    # 表头与徽章小图
    "h0": r"$p$", "h1": r"$q$", "h2": r"$\neg p$", "h3": r"$p\wedge q$",
    "h4": r"$p\vee q$", "h5": r"$p\to q$", "h6": r"$p\leftrightarrow q$",
    "h7": r"$\neg p\vee q$", "h8": r"$\neg q\to\neg p$",
    "h9": r"$\neg(p\wedge q)$", "h10": r"$\neg p\vee\neg q$",
    "h11": r"$\neg(p\vee q)$", "h12": r"$\neg p\wedge\neg q$",
    "h13": r"$p\vee q$", "h14": r"$F$",
    "b1": r"$p\to q\ :\ \mathrm{only}\ (\mathrm{T},\mathrm{F})\ \mathrm{is}\ \mathrm{False}$",
    "b2": r"$F=(\neg p\wedge q)\vee(p\wedge q)\ \equiv\ q$",
    "m1": r"$m_1=\neg p\wedge q$",
    "m3": r"$m_3=p\wedge q$",
}


def fonts():
    if not CN_F:
        for px in (46, 30, 24, 22, 21, 20, 19, 18, 17, 15):
            CN_F[px] = ImageFont.truetype(FONT_CN, px)
        for px in (26, 22, 21, 19, 18, 17, 16, 15, 14, 13, 12):
            EN_F[px] = ImageFont.truetype(FONT_EN, px)
        EN_F["26b"] = ImageFont.truetype(FONT_EN_B, 26)


def cn(d, xy, text, px, color, anchor="mm"):
    d.text(xy, text, font=CN_F[px], fill=(*color, 255), anchor=anchor)


def en(d, xy, text, px, color, anchor="mm", bold=False):
    f = EN_F["26b"] if (bold and px == 26) else EN_F[px]
    d.text(xy, text, font=f, fill=(*color, 255), anchor=anchor)


def smooth(x):
    x = float(np.clip(x, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


def blend(c1, c2, a):
    a = float(np.clip(a, 0.0, 1.0))
    return tuple(int(c1[i] * (1 - a) + c2[i] * a) for i in range(3))


def reveal_count(t, t0, t1, total):
    if t <= t0:
        return 0
    if t >= t1:
        return total
    return min(total, int((t - t0) / (t1 - t0) * total) + 1)


def _text_layer(text, font_path, size, color):
    f = ImageFont.truetype(font_path, size)
    bb = ImageDraw.Draw(Image.new("RGB", (8, 8))).textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0] + 12, bb[3] - bb[1] + 12
    layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((6 - bb[0], 6 - bb[1]), text, font=f,
                               fill=(*color, 255), anchor="lt")
    return layer


def init_layers():
    global TITLE, SUB, WATER
    TITLE = _text_layer("命题逻辑与真值表", FONT_CN, 46, WHITE)
    SUB = _text_layer("P R O P O S I T I O N A L   L O G I C   /   T R U T H   T A B L E S",
                      FONT_EN, 15, CYAN)
    WATER = _text_layer("AIMaker-Lab", FONT_EN, 16, DIM)


def paste_faded(im, layer, cx, cy, fade):
    w, h = layer.size
    xy = (int(cx - w / 2), int(cy - h / 2))
    if fade >= 0.999:
        im.paste(layer, xy, layer)
    else:
        tmp = layer.copy()
        tmp.putalpha(layer.getchannel("A").point(lambda p: int(p * fade)))
        im.paste(tmp, xy, tmp)


# ---------------- 公式渲染 ----------------
def _render_formula(tex, path, size=26):
    fig = plt.figure(figsize=(0.01, 0.01), dpi=320)
    fig.text(0, 0, tex, fontsize=size, color="white", va="bottom", ha="left")
    fig.canvas.draw()
    bbox = fig.get_tightbbox(fig.canvas.get_renderer())
    fig.set_size_inches(bbox.width / 320 + 0.06, bbox.height / 320 + 0.06)
    fig.texts[0].set_position((0.02, 0.02))
    fig.savefig(path, dpi=320, bbox_inches="tight", pad_inches=0.02, transparent=True)
    plt.close(fig)


def ensure_formulas():
    for k, tex in FORMULAS.items():
        p = os.path.join(FORM, k + ".png")
        if not os.path.exists(p):
            _render_formula(tex, p)


_FIMG = {}


def formula_img(key):
    if key not in _FIMG:
        im = Image.open(os.path.join(FORM, key + ".png")).convert("RGBA")
        a = im.getchannel("A")
        solid = Image.new("RGBA", im.size, (*TEXT, 255))
        solid.putalpha(a)
        _FIMG[key] = solid
    return _FIMG[key]


def draw_formula(im, d, key, cy=186, maxh=42, maxw=None, color=None):
    img = formula_img(key)
    if color is not None:
        a = img.getchannel("A")
        img = Image.new("RGBA", img.size, (*color, 255))
        img.putalpha(a)
    fw, fh = img.size
    maxw = maxw or (W - 220)
    sc = min(1.0, maxw / fw, maxh / fh)
    if sc < 1.0:
        img = img.resize((max(1, int(fw * sc)), max(1, int(fh * sc))), Image.LANCZOS)
    x = (W - img.size[0]) // 2
    y = int(cy - img.size[1] / 2)
    im.paste(img, (x, y), img)
    return img.size


def formula_in_box(im, key, cx, cy, maxw, maxh, color=None):
    img = formula_img(key)
    if color is not None:
        a = img.getchannel("A")
        img = Image.new("RGBA", img.size, (*color, 255))
        img.putalpha(a)
    fw, fh = img.size
    sc = min(1.0, maxw / fw, maxh / fh)
    if sc < 1.0:
        img = img.resize((max(1, int(fw * sc)), max(1, int(fh * sc))), Image.LANCZOS)
    im.paste(img, (int(cx - img.size[0] / 2), int(cy - img.size[1] / 2)), img)
    return img.size


def rule(im, d, y, color=AMBER, width=2):
    d.line([(90, y), (W - 90, y)], fill=color, width=width)


def badge(d, im, x, y, text, w=340, h=54, fkey=None, col=CYAN):
    d.rounded_rectangle((x - w // 2, y - h // 2, x + w // 2, y + h // 2),
                        radius=10, fill=blend(BG, col, 0.12), outline=col, width=2)
    if fkey:
        formula_in_box(im, fkey, x, y, w - 32, h - 14, col)
    else:
        cn(d, (x, y), text, 21, col)


def cell(d, x, y, w, h, val, border=None, alpha=1.0, label=None, font_px=20):
    """真值表单元格：T 青 / F 红 / None 暗格。"""
    if val is None:
        d.rounded_rectangle((x, y, x + w, y + h), radius=6,
                            fill=blend(BG, GRID_DIM, 0.35 * alpha),
                            outline=blend(BG, GRID, alpha), width=1)
        return
    col = CYAN if val else RED
    fill = blend(BG, CYAN if val else RED, (0.22 if val else 0.16) * alpha)
    d.rounded_rectangle((x + 2, y + 2, x + w - 2, y + h - 2), radius=7,
                        fill=fill, outline=border or col, width=2)
    txt = "T" if val else "F"
    en(d, (x + w / 2, y + h / 2), txt, font_px, blend(BG, col, alpha), bold=True)
    if label:
        en(d, (x + w / 2, y + h / 2 - font_px - 6), label, 13, DIM)


def check_mark(d, x, y, ok=True, r=13):
    col = CYAN if ok else RED
    if ok:
        d.line([(x - r, y + 1), (x - r * 0.25, y + r * 0.7), (x + r, y - r * 0.8)],
               fill=col, width=3)
    else:
        d.line([(x - r * 0.7, y - r * 0.7), (x + r * 0.7, y + r * 0.7)], fill=col, width=3)
        d.line([(x + r * 0.7, y - r * 0.7), (x - r * 0.7, y + r * 0.7)], fill=col, width=3)


# ---------------- 时间线 ----------------
PHASES = [
    (0.0, 4.2,  "intro",       "两个原子命题 p、q 各有真/假两种取值，布尔方格四个顶点对应四种真值指派，也就是真值表的四行。", "f0"),
    (4.2, 8.4,  "connectives", "五个联结词逐列生长：否定、合取、析取、条件与双条件；每个单元格由 p、q 的取值唯一决定。", "f1"),
    (8.4, 12.6, "implication", "条件命题 p 推 q 只在「前件真、后件假」这一行取假；它等价于「非 p 或 q」，也等价于逆否命题。", "f2"),
    (12.6, 17.2,"demorgan",    "德摩根律逐行核验：否定合取等于析取否定，否定析取等于合取否定；四行结果完全一致。", "f3"),
    (17.2, 22.0,"dnf",         "读取真值为真的行，把每行的极小项相加就得到主析取范式；例式真假兼备，是可满足式且化简为 q。", "f5"),
]
STAGES = ["01 / BOOLEAN SQUARE", "02 / FIVE CONNECTIVES", "03 / IMPLICATION",
          "04 / DE MORGAN LAWS", "05 / DNF & CLASSIFICATION"]


def phase_at(t):
    for lo, hi, key, cap, fk in PHASES:
        if lo <= t < hi:   # 按结束时间判定（隐藏 bug 警示：不可写成 p[1]）
            return key, cap, fk
    return PHASES[-1][2], PHASES[-1][3], PHASES[-1][4]


# ---------------- 分镜图示 ----------------
def draw_intro(im, d, t):
    en(d, (W // 2, 292), "p  /  q   :   4  truth  assignments", 19, CYAN, bold=True)
    corners = {0: (330, 860), 1: (330, 440), 2: (750, 860), 3: (750, 440)}
    # 布尔方格四边与对角线（极细中灰）
    d.line([(330, 440), (750, 440)], fill=GRID, width=2)
    d.line([(330, 860), (750, 860)], fill=GRID, width=2)
    d.line([(330, 440), (330, 860)], fill=GRID, width=2)
    d.line([(750, 440), (750, 860)], fill=GRID, width=2)
    d.line([(330, 860), (750, 440)], fill=GRID_DIM, width=1)
    d.line([(330, 440), (750, 860)], fill=GRID_DIM, width=1)
    en(d, (330, 962), "p = F", 16, DIM)
    en(d, (750, 962), "p = T", 16, DIM)
    en(d, (252, 440), "q = T", 16, DIM)
    en(d, (252, 860), "q = F", 16, DIM)
    # 琥珀扫描线缓慢推进
    sx = 290 + 500 * smooth((t - 0.9) / 2.6)
    d.line([(sx, 395), (sx, 905)], fill=blend(BG, AMBER, 0.55), width=1)
    k = reveal_count(t, 1.0, 3.4, 4)
    for i in range(4):
        x, y = corners[i]
        p, q = ASSIGN[i]
        if i < k:
            d.ellipse((x - 34, y - 34, x + 34, y + 34),
                      fill=blend(BG, CYAN, 0.20), outline=CYAN, width=3)
            en(d, (x, y), "(%s,%s)" % ("T" if p else "F", "T" if q else "F"), 15, WHITE, bold=True)
            en(d, (x, y + 56), "row %d" % (i + 1), 13, AMBER)
        else:
            d.ellipse((x - 30, y - 30, x + 30, y + 30), outline=GRID, width=2)
    rule(im, d, 986)
    cn(d, (W // 2, 1024), "四个顶点对应真值表的四行", 21, WHITE)
    badge(d, im, W // 2, 1102, "", w=340, h=54, col=AMBER)
    en(d, (W // 2, 1102), "2^2 = 4  ROWS", 21, AMBER, bold=True)


def draw_connectives(im, d, t):
    x0, y0, colw, rowh, hh = 50, 330, 140, 100, 72
    keys = ["h0", "h1", "h2", "h3", "h4", "h5", "h6"]
    ncols = reveal_count(t, 4.5, 7.8, 7)
    for c in range(7):
        hx = x0 + c * colw
        active = c < ncols
        border = AMBER if (c == ncols - 1 and ncols < 7) else (GRID if active else GRID_DIM)
        d.rounded_rectangle((hx + 2, y0 + 2, hx + colw - 2, y0 + hh - 2), radius=6,
                            fill=blend(BG, AMBER, 0.12) if active else BG,
                            outline=border, width=2)
        if active:
            formula_in_box(im, keys[c], hx + colw / 2, y0 + hh / 2,
                           colw - 14, hh - 22, AMBER if c == ncols - 1 else CYAN)
        for r, row in enumerate(ROWS):
            ry = y0 + hh + r * rowh
            val = row[c] if c < ncols else None
            cell(d, hx, ry, colw, rowh - 6, val,
                 border=AMBER if (c == 5 and r == 2 and c < ncols) else None,
                 alpha=1.0 if active else 0.25, font_px=22)
    # 琥珀逐列扫描线
    sx = int(np.clip(x0 + ncols * colw, x0, x0 + 7 * colw))
    d.line([(sx, y0 - 10), (sx, y0 + hh + 4 * rowh)], fill=AMBER, width=2)
    d.polygon([(sx - 7, y0 - 10), (sx + 7, y0 - 10), (sx, y0 + 3)], fill=AMBER)
    rule(im, d, 858)
    cn(d, (W // 2, 898), "逐列生成：条件命题 p 推 q 仅有一格为假", 20, WHITE)
    badge(d, im, W // 2, 995, "", w=820, h=58, fkey="b1", col=AMBER)


def draw_implication(im, d, t):
    x0, y0, colw, rowh, hh = 70, 330, 170, 95, 78
    keys = ["h0", "h1", "h5", "h7", "h8"]
    nrows = reveal_count(t, 8.6, 10.7, 4)
    # 琥珀临界行（p=T, q=F，索引 2）
    band = smooth((t - 9.6) / 0.6)
    if band > 0.01:
        d.rounded_rectangle((x0 - 6, y0 + hh + 2 * rowh + 2,
                             x0 + 5 * colw + 6, y0 + hh + 3 * rowh - 4),
                            radius=8, fill=blend(BG, AMBER, 0.10 * band),
                            outline=blend(BG, AMBER, band), width=2)
    for c in range(5):
        hx = x0 + c * colw
        d.rounded_rectangle((hx + 2, y0 + 2, hx + colw - 2, y0 + hh - 2), radius=6,
                            fill=blend(BG, AMBER, 0.10), outline=GRID, width=1)
        formula_in_box(im, keys[c], hx + colw / 2, y0 + hh / 2, colw - 12, hh - 20, CYAN)
    for r, (p, q, np_, pq, p_or_q, p_imp_q, p_iff_q) in enumerate(ROWS):
        ry = y0 + hh + r * rowh
        vals = [p, q, p_imp_q, (not p) or q, q or (not p)]
        for c, v in enumerate(vals):
            cell(d, x0 + c * colw, ry, colw, rowh - 6,
                 v if r < nrows else None,
                 border=AMBER if (r == 2 and c == 2) else None,
                 alpha=1.0 if r < nrows else 0.18, font_px=21)
        if r < nrows and vals[2] == vals[3] == vals[4]:
            check_mark(d, x0 + 5 * colw + 42, ry + (rowh - 6) / 2, True, 12)
    rule(im, d, 856)
    cn(d, (W // 2, 896), "唯一假行：前件真、后件假；前件为假时条件自动成立", 19, WHITE)
    badge(d, im, W // 2, 995, "", w=820, h=58, fkey="f2", col=CYAN)


def _dm_block(im, d, t, y_head, t0, t1, law):
    """德摩根律单块：p, q, 左侧结果, 右侧结果, 逐行核验。"""
    xs = [140, 320, 505, 690]
    rowh, hh = 62, 62
    en(d, (90, y_head - 22),
       "DE MORGAN I" if law == 1 else "DE MORGAN II", 14, AMBER, anchor="lm")
    keys = ["h0", "h1", "h9", "h10"] if law == 1 else ["h0", "h1", "h11", "h12"]
    for c, k in enumerate(keys):
        d.rounded_rectangle((xs[c] - 72, y_head, xs[c] + 72, y_head + hh), radius=6,
                            fill=blend(BG, AMBER, 0.10), outline=GRID, width=1)
        formula_in_box(im, k, xs[c], y_head + hh / 2, 132, hh - 16, CYAN)
    n = reveal_count(t, t0, t1, 4)
    for r, (p, q, np_, pq, p_or_q, p_imp_q, p_iff_q) in enumerate(ROWS):
        ry = y_head + hh + 6 + r * rowh
        if law == 1:
            left, right = not (p and q), (not p) or (not q)
        else:
            left, right = not (p or q), (not p) and (not q)
        for c, v in enumerate([p, q, left, right]):
            cell(d, xs[c] - 72, ry, 144, rowh - 6, v if r < n else None,
                 alpha=1.0 if r < n else 0.18, font_px=18)
        if r < n:
            a = smooth((t - (t0 + (t1 - t0) * (r + 0.5) / 4)) / 0.35)
            d.line([(xs[2] + 78, ry + (rowh - 6) / 2),
                    (xs[3] - 78, ry + (rowh - 6) / 2)],
                   fill=blend(BG, AMBER, a), width=2)
            check_mark(d, 858, ry + (rowh - 6) / 2, left == right, 12)


def draw_demorgan(im, d, t):
    _dm_block(im, d, t, 320, 12.9, 14.6, 1)
    d.line([(90, 676), (W - 90, 676)], fill=GRID_DIM, width=1)
    _dm_block(im, d, t, 748, 15.0, 16.7, 2)
    rule(im, d, 1096)
    cn(d, (W // 2, 1132), "否定穿过联结词时，合取与析取互换", 21, CYAN)


def draw_dnf(im, d, t):
    x0, y0, colw, rowh, hh = 70, 320, 170, 90, 74
    keys = ["h0", "h1", "h5", "h13", "h14"]
    n = reveal_count(t, 17.5, 19.3, 4)
    for c, k in enumerate(keys):
        hx = x0 + c * colw
        d.rounded_rectangle((hx + 2, y0 + 2, hx + colw - 2, y0 + hh - 2), radius=6,
                            fill=blend(BG, AMBER, 0.10), outline=GRID, width=1)
        formula_in_box(im, k, hx + colw / 2, y0 + hh / 2, colw - 12, hh - 18, CYAN)
    for r, (p, q, np_, pq, p_or_q, p_imp_q, p_iff_q) in enumerate(ROWS):
        ry = y0 + hh + r * rowh
        fval = p_imp_q and p_or_q
        if r in (1, 3) and t >= 18.5:
            a = smooth((t - 18.5) / 0.5)
            d.rounded_rectangle((x0 - 6, ry + 2, x0 + 5 * colw + 6, ry + rowh - 4),
                                radius=8, fill=blend(BG, AMBER, 0.10 * a),
                                outline=blend(BG, AMBER, a), width=2)
        vals = [p, q, p_imp_q, p_or_q, fval]
        for c, v in enumerate(vals):
            cell(d, x0 + c * colw, ry, colw, rowh - 6, v if r < n else None,
                 alpha=1.0 if r < n else 0.18, font_px=21)
        if r < n and fval:
            en(d, (x0 + 5 * colw + 42, ry + (rowh - 6) / 2), "m%d" % r, 15, AMBER, bold=True)
    rule(im, d, 790)
    cn(d, (W // 2, 826), "取真值为 T 的行，把对应的极小项相加", 20, WHITE)
    # 两个极小项徽章
    d.rounded_rectangle((150, 868, 500, 930), radius=10,
                        fill=blend(BG, CYAN, 0.12), outline=CYAN, width=2)
    formula_in_box(im, "m1", 325, 899, 310, 46, CYAN)
    d.rounded_rectangle((580, 868, 930, 930), radius=10,
                        fill=blend(BG, CYAN, 0.12), outline=CYAN, width=2)
    formula_in_box(im, "m3", 755, 899, 310, 46, CYAN)
    # 分类三选一
    for cx, label, col in [(230, "重言式", DIM), (540, "矛盾式", DIM), (850, "可满足式", CYAN)]:
        d.rounded_rectangle((cx - 105, 964, cx + 105, 1014), radius=8,
                            fill=blend(BG, col, 0.14), outline=col, width=2)
        cn(d, (cx, 989), label, 19, col if col == CYAN else TEXT)
    badge(d, im, W // 2, 1092, "", w=850, h=58, fkey="b2", col=AMBER)


# ---------------- 帧 ----------------
def render_frame(idx):
    t = idx / FPS
    key, cap, fk = phase_at(t)
    fade = min(1.0, t / 1.2)

    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    paste_faded(im, TITLE, W // 2, 46, fade)
    paste_faded(im, SUB, W // 2, 92, fade)
    ww, wh = WATER.size
    paste_faded(im, WATER, W - 18 - ww // 2, 46, fade)

    si = ["intro", "connectives", "implication", "demorgan", "dnf"].index(key)
    en(d, (90, 140), STAGES[si], 15, AMBER, anchor="lm")
    if key == "demorgan" and t >= 15.0:
        fk = "f4"
    draw_formula(im, d, fk, cy=190, maxh=42)
    d.line([(90, 246), (W - 90, 246)], fill=GRID_DIM, width=1)

    if key == "intro":
        draw_intro(im, d, t)
    elif key == "connectives":
        draw_connectives(im, d, t)
    elif key == "implication":
        draw_implication(im, d, t)
    elif key == "demorgan":
        draw_demorgan(im, d, t)
    else:
        draw_dnf(im, d, t)

    top = 1192
    d.rectangle((0, top, W, H), fill=(22, 21, 20))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((40, top + 14, W - 40, top + 16), fill=(56, 54, 50))
    d.rectangle((40, top + 14, 40 + int((W - 80) * idx / NFRAMES), top + 16), fill=AMBER)
    cn(d, (W // 2, top + 40), cap, 19, WHITE)
    en(d, (W // 2, top + 84), "CONNECTIVES  /  IMPLICATION  /  DE MORGAN  /  DNF", 12, DIM)
    return im


def render_preview():
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i * (NFRAMES - 1) / 20)
        render_frame(idx).resize((W // 2, H // 2), Image.LANCZOS).save(
            os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21 ->", out)


def render_full():
    ensure_formulas()
    init_layers()
    out = os.path.join(HERE, "pl_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-preset", "veryfast", "-crf", "20", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for idx in range(NFRAMES):
        proc.stdin.write(render_frame(idx).tobytes())
        if idx % 150 == 0:
            print("frame", idx, flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError("ffmpeg failed: %s" % rc)
    print("rendered", out, os.path.getsize(out))


if __name__ == "__main__":
    fonts()
    ensure_formulas()
    init_layers()
    if "--preview" in sys.argv:
        render_preview()
    elif "--frame" in sys.argv:
        i = int(sys.argv[sys.argv.index("--frame") + 1])
        render_frame(i).save(os.path.join(HERE, "hd_%04d.png" % i))
        print("saved hd frame", i)
    else:
        render_full()
