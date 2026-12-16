# -*- coding: utf-8 -*-
"""
集合运算与文氏图 (Set Operations & Venn Diagrams) — 风格 D 双面板教程
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.

左栏 = 文氏图几何：全集 U 被 A、B 两圆切成 4 个互不相交的原子区域
        R1=A−B (只在A) / R2=A∩B (交集) / R3=B−A (只在B) / R4=U−(A∪B) (都不在)
       当前集合运算高亮其覆盖的原子区域，元素点随高亮变色。
右栏 = 集合代数解析：当前表达式 + 成员表 (a,b)→是否属于 S + 区域掩码 (m1..m4) 读数游标。

固定公式链全程不动，只动区域高亮 / 表达式 / 成员表 ✓ 行 / 掩码读数。无 Manim、无 LaTeX。

数学：把 U 划分成 4 个原子区域，每个对应特征向量 (a,b)∈{0,1}^2。
      任何集合运算 = 若干原子区域的并 = 一个 4 位掩码 = 逻辑真值表的一行。
      德摩根律 (A∪B)ᶜ = Ā∩B̄ 在掩码逐位 AND/OR 下成立。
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
PANEL_BG = (22, 24, 28)
GRID = (48, 52, 58)
TEXT = (214, 219, 226)
DIMTEXT = (126, 132, 141)
CYAN = (80, 214, 224)
RED = (232, 96, 92)
GOLD = (240, 186, 84)
VIOLET = (172, 138, 226)
GREEN = (126, 214, 150)
WHITE = (238, 240, 243)
GREY_NODE = (62, 67, 74)

import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# ---------------- 数学设定 ----------------
# 元素 1..8 归属区域：1,2→R1 ; 3,4→R2 ; 5,6→R3 ; 7,8→R4
ELEM_REGION = {1: 0, 2: 0, 3: 1, 4: 1, 5: 2, 6: 2, 7: 3, 8: 3}
SET_A = frozenset([1, 2, 3, 4])
SET_B = frozenset([3, 4, 5, 6])
UNIV = frozenset(range(1, 9))
# 区域顺序 (R1,R2,R3,R4)，特征向量 (a,b)：(1,0),(1,1),(0,1),(0,0)
REGION_BITS = [(1, 0), (1, 1), (0, 1), (0, 0)]
REGION_CN = ["只在 A", "交集区", "只在 B", "都不在"]
REGION_EN = ["A only", "both", "B only", "neither"]

# 每个运算的区域掩码 (m1,m2,m3,m4)
OPS = {
    "intro":   {"cn": "全集 U 的 4 个原子区域", "expr": "partition", "mask": (0, 0, 0, 0), "en": "U = 4 disjoint atoms"},
    "A":       {"cn": "集合 A", "expr": "expr_A", "mask": (1, 1, 0, 0), "en": "Set A"},
    "B":       {"cn": "集合 B", "expr": "expr_B", "mask": (0, 1, 1, 0), "en": "Set B"},
    "union":   {"cn": "并集：A 或 B", "expr": "expr_union", "mask": (1, 1, 1, 0), "en": "Union A or B"},
    "inter":   {"cn": "交集：A 且 B", "expr": "expr_inter", "mask": (0, 1, 0, 0), "en": "Intersection A and B"},
    "diff":    {"cn": "差集：只属于 A", "expr": "expr_diff", "mask": (1, 0, 0, 0), "en": "Difference A minus B"},
    "comp":    {"cn": "补集：不属于 A", "expr": "expr_comp", "mask": (0, 0, 1, 1), "en": "Complement of A"},
    "symdiff": {"cn": "对称差：恰属其一", "expr": "expr_symdiff", "mask": (1, 0, 1, 0), "en": "Symmetric difference"},
    "outro":   {"cn": "德摩根律", "expr": "expr_demorgan", "mask": (0, 0, 0, 1), "en": "De Morgan's law"},
}

# 阶段：(key, start, end) —— phase_at 必须按结束时间 p[2] 判定
PHASES = [
    ("intro",   0.0,  2.0),
    ("A",       2.0,  4.7),
    ("B",       4.7,  7.4),
    ("union",   7.4, 10.3),
    ("inter",  10.3, 13.2),
    ("diff",   13.2, 15.9),
    ("comp",   15.9, 18.6),
    ("symdiff",18.6, 21.0),
    ("outro",  21.0, 22.0),
]

FORMULAS = {
    "partition":    r"$U=(A\setminus B)\ \sqcup\ (A\cap B)\ \sqcup\ (B\setminus A)\ \sqcup\ \overline{A\cup B}$",
    "f_anyop":      r"$\forall S:\ S=\bigcup_{i\in I}\!R_i\qquad(R_i\ \mathrm{atom})$",
    "expr_A":       r"$S=A$",
    "expr_B":       r"$S=B$",
    "expr_union":   r"$S=A\cup B$",
    "expr_inter":   r"$S=A\cap B$",
    "expr_diff":    r"$S=A\setminus B$",
    "expr_comp":    r"$S=\overline{A}$",
    "expr_symdiff": r"$S=A\triangle B$",
    "expr_demorgan":r"$\overline{A\cup B}=\overline{A}\cap\overline{B}$",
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
        p = _fname(key)
        if not os.path.exists(p) or os.path.getsize(p) < 50:
            _render_formula(tex, p, 26)


_FCACHE = {}


def formula_img(key):
    if key not in _FCACHE:
        _FCACHE[key] = Image.open(_fname(key)).convert("RGBA")
    return _FCACHE[key]


def cn_text(d, text, xy, size, fill, anchor=None, font=None):
    d.text(xy, text, font=ImageFont.truetype(font or FONT_CN, size), fill=fill, anchor=anchor)


def en_text(d, text, xy, size, fill, anchor=None, bold=False):
    d.text(xy, text, font=ImageFont.truetype(FONT_EN_B if bold else FONT_EN, size),
           fill=fill, anchor=anchor)


def paste_fit(im, img, xy, maxw, maxh, anchor="lt"):
    fw, fh = img.size
    scale = min(1.0, maxw / fw, maxh / fh)
    if scale < 1.0:
        img = img.resize((max(1, int(fw * scale)), max(1, int(fh * scale))), Image.LANCZOS)
    w, h = img.size
    x, y = xy
    if anchor == "mt":
        x -= w // 2
    elif anchor == "rt":
        x -= w
    elif anchor == "mm":
        x -= w // 2
        y -= h // 2
    im.paste(img, (int(x), int(y)), img)
    return w, h


def panel_base(d, box, header):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0, x1, y1), radius=10, fill=PANEL_BG, outline=GRID, width=1)
    d.line([(x0 + 12, y0 + 52), (x1 - 12, y0 + 52)], fill=GRID, width=1)
    cn_text(d, header, (x0 + 16, y0 + 26), 21, WHITE, anchor="lm")


def _text_layer(text, font_path, size, color):
    fnt = ImageFont.truetype(font_path, size)
    bb = ImageDraw.Draw(Image.new("RGB", (8, 8))).textbbox((0, 0), text, font=fnt)
    tw, th = bb[2] - bb[0] + 12, bb[3] - bb[1] + 12
    layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((6 - bb[0], 6 - bb[1]), text, font=fnt,
                               fill=color + (255,), anchor="lt")
    return layer


TITLE = SUB = WATER = None


def init_layers():
    global TITLE, SUB, WATER
    TITLE = _text_layer("集合运算与文氏图", FONT_CN, 38, WHITE)
    SUB = _text_layer("S E T   O P E R A T I O N S   &   V E N N   D I A G R A M S", FONT_EN, 12, DIMTEXT)
    WATER = _text_layer("AIMaker-Lab", FONT_EN, 12, (118, 124, 134))


def paste_faded(im, layer, cx, cy, fade):
    w, h = layer.size
    xy = (int(cx - w / 2), int(cy - h / 2))
    if fade >= 0.999:
        im.paste(layer, xy, layer)
    else:
        tmp = layer.copy()
        tmp.putalpha(layer.getchannel("A").point(lambda p: int(p * fade)))
        im.paste(tmp, xy, tmp)


def phase_at(t):
    for p in PHASES:
        if t < p[2]:          # 结束时间判定（切勿用 p[1]）
            return p[0]
    return PHASES[-1][0]


# ---------------- 文氏图几何 ----------------
CX, CY = 276, 620
R = 145
CA = (CX - 88, CY)
CB = (CX + 88, CY)
RX0, RY0, RX1, RY1 = 30, 455, 522, 900   # 全集矩形

# 元素点全局坐标（预计算，precheck 会验证落位正确）
ELEM_POS = {
    1: (100, 600), 2: (120, 700),          # R1
    3: (250, 580), 4: (290, 660),          # R2
    5: (430, 600), 6: (450, 700),          # R3
    7: (276, 835), 8: (100, 480),          # R4
}


def region_of_point(px, py):
    inA = (px - CA[0]) ** 2 + (py - CA[1]) ** 2 <= R * R
    inB = (px - CB[0]) ** 2 + (py - CB[1]) ** 2 <= R * R
    if inA and inB:
        return 1
    if inA:
        return 0
    if inB:
        return 2
    return 3


def verify_math():
    """返回 (ok, details)。验证区域判定、掩码↔集合运算、德摩根律。"""
    errs = []
    # 1) 元素点落位
    for e, pos in ELEM_POS.items():
        got = region_of_point(*pos)
        if got != ELEM_REGION[e]:
            errs.append("元素 %d 点落位区域 %d != 预期 %d" % (e, got, ELEM_REGION[e]))
    # 2) 掩码转元素集合
    def mask_to_set(mask):
        out = set()
        for i, bit in enumerate(mask):
            if bit:
                out |= {e for e, r in ELEM_REGION.items() if r == i}
        return frozenset(out)
    expected = {
        "A": SET_A, "B": SET_B,
        "union": SET_A | SET_B, "inter": SET_A & SET_B,
        "diff": SET_A - SET_B, "comp": UNIV - SET_A,
        "symdiff": SET_A ^ SET_B, "outro": UNIV - (SET_A | SET_B),
    }
    for key, exp in expected.items():
        got = mask_to_set(OPS[key]["mask"])
        if got != exp:
            errs.append("运算 %s 掩码集合 %s != 预期 %s" % (key, sorted(got), sorted(exp)))
    # 3) 德摩根律：Ā ∩ B̄ == (A∪B)ᶜ
    compA = UNIV - SET_A
    compB = UNIV - SET_B
    if (compA & compB) != (UNIV - (SET_A | SET_B)):
        errs.append("德摩根律元素验证失败")
    # 掩码逐位：Ā mask=(0,0,1,1), B̄ mask=(1,0,0,1), AND=(0,0,0,1)
    ma, mb = OPS["comp"]["mask"], (1, 0, 0, 1)
    if tuple(x & y for x, y in zip(ma, mb)) != OPS["outro"]["mask"]:
        errs.append("德摩根律掩码逐位验证失败")
    return (len(errs) == 0, errs)


# ---------------- 左栏：文氏图 ----------------
def left_panel(im, box, t, op):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    panel_base(d, box, "① 几何：全集 U 的 4 个原子区域")

    mask = OPS[op]["mask"]
    # 区域半透明填充（独立 RGBA layer + alpha_composite，兼容 PIL 13）
    sub = im.crop((RX0, RY0, RX1, RY1)).convert("RGBA")
    yy, xx = np.mgrid[RY0:RY1, RX0:RX1]
    inA = (xx - CA[0]) ** 2 + (yy - CA[1]) ** 2 <= R * R
    inB = (xx - CB[0]) ** 2 + (yy - CB[1]) ** 2 <= R * R
    region_masks = [inA & ~inB, inA & inB, inB & ~inA, ~(inA | inB)]
    ov = Image.new("RGBA", (RX1 - RX0, RY1 - RY0), (0, 0, 0, 0))
    ovarr = np.array(ov)
    for i, bit in enumerate(mask):
        if bit:
            ovarr[region_masks[i]] = (80, 214, 224, 74)
    ov = Image.fromarray(ovarr)
    sub = Image.alpha_composite(sub, ov)
    im.paste(sub.convert("RGB"), (RX0, RY0))
    d = ImageDraw.Draw(im)

    # 全集矩形
    d.rounded_rectangle((RX0, RY0, RX1, RY1), radius=8, outline=GRID, width=2)
    cn_text(d, "全集 U", (RX1 - 10, RY0 + 10), 17, DIMTEXT, anchor="rm")

    # 两圆描边
    d.ellipse((CA[0] - R, CA[1] - R, CA[0] + R, CA[1] + R), outline=CYAN, width=3)
    d.ellipse((CB[0] - R, CB[1] - R, CB[0] + R, CB[1] + R), outline=RED, width=3)
    en_text(d, "A", (58, 600), 30, CYAN, bold=True)
    en_text(d, "B", (470, 600), 30, RED, bold=True)

    # 区域标签
    reg_label_pos = [(96, 528), (276, 620), (462, 528), (300, 872)]
    for i, (lx, ly) in enumerate(reg_label_pos):
        on = mask[i] == 1
        col = WHITE if on else DIMTEXT
        cn_text(d, REGION_CN[i], (lx, ly), 18, col, anchor="mm", font=FONT_CN)

    # 元素点
    for e in sorted(ELEM_POS):
        px, py = ELEM_POS[e]
        reg = ELEM_REGION[e]
        on = mask[reg] == 1
        if on:
            pulse = 1.0 + 0.06 * math.sin(2 * math.pi * 1.4 * t + e)
            rr = int(12 * pulse)
            d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=CYAN, outline=WHITE, width=2)
            en_text(d, str(e), (px, py), 13, (12, 16, 20), anchor="mm", bold=True)
        else:
            d.ellipse((px - 10, py - 10, px + 10, py + 10), fill=GREY_NODE, outline=(90, 96, 104), width=1)
            en_text(d, str(e), (px, py), 12, (150, 156, 164), anchor="mm")

    # 底部区域图例
    ly = y0 + 780
    d.line([(x0 + 18, ly - 16), (x1 - 18, ly - 16)], fill=GRID, width=1)
    cn_text(d, "4 个原子区域互不相交，拼成整个 U", (x0 + 22, ly), 17, TEXT, anchor="lm")
    cn_text(d, "每块 ↔ 一个特征向量 (a,b) ↔ 真值表一行", (x0 + 22, ly + 34), 16, DIMTEXT, anchor="lm")
    cn_text(d, "当前高亮：%d / 4 块" % sum(mask), (x0 + 22, ly + 70), 17,
            CYAN if sum(mask) else DIMTEXT, anchor="lm")


# ---------------- 右栏：集合代数 / 成员表 / 掩码 ----------------
def draw_check(d, x, y, yes):
    if yes:
        d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=CYAN, outline=WHITE, width=1)
    else:
        d.ellipse((x - 7, y - 7, x + 7, y + 7), outline=(90, 96, 104), width=2)


def right_panel(im, box, t, op):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    panel_base(d, box, "② 解析：集合代数 · 成员表 · 区域掩码")
    o = OPS[op]
    mask = o["mask"]

    # 当前运算标题
    cn_text(d, o["cn"], (x0 + 22, y0 + 82), 27, WHITE, anchor="lm", font=FONT_CN)
    en_text(d, o["en"], (x1 - 22, y0 + 84), 15, DIMTEXT, anchor="rm")

    # 当前表达式（独占一行）
    d.line([(x0 + 18, y0 + 122), (x1 - 18, y0 + 122)], fill=GRID, width=1)
    paste_fit(im, formula_img(o["expr"]), (x0 + 24, y0 + 136), x1 - x0 - 48, 54)

    # 成员表
    ty = y0 + 214
    cn_text(d, "成员表：每个区域的两位编码 (a,b) 与归属判定", (x0 + 22, ty), 17, TEXT, anchor="lm")
    hdr_y = ty + 34
    for cx, txt in ((x0 + 40, "原子区域"), (x0 + 268, "a"), (x0 + 330, "b"), (x0 + 420, "属于 S?")):
        cn_text(d, txt, (cx, hdr_y), 16, DIMTEXT, anchor="lm")
    d.line([(x0 + 24, hdr_y + 26), (x1 - 24, hdr_y + 26)], fill=GRID, width=1)

    row0 = hdr_y + 32
    rowh = 52
    for i in range(4):
        ry = row0 + i * rowh
        on = mask[i] == 1
        if on:
            d.rounded_rectangle((x0 + 20, ry - 4, x1 - 20, ry + rowh - 6), radius=6, fill=(30, 40, 44))
            d.polygon([(x0 + 22, ry + 16), (x0 + 32, ry + 10), (x0 + 32, ry + 22)], fill=CYAN)
        a, b = REGION_BITS[i]
        cn_text(d, "R%d · %s" % (i + 1, REGION_CN[i]), (x0 + 48, ry + 18), 18,
                WHITE if on else TEXT, anchor="lm")
        en_text(d, str(a), (x0 + 272, ry + 18), 20, GOLD if a else DIMTEXT, anchor="lm", bold=True)
        en_text(d, str(b), (x0 + 334, ry + 18), 20, GOLD if b else DIMTEXT, anchor="lm", bold=True)
        draw_check(d, x0 + 440, ry + 18, on)

    # 掩码读数
    my = row0 + 4 * rowh + 22
    d.line([(x0 + 18, my - 8), (x1 - 18, my - 8)], fill=GRID, width=1)
    en_text(d, "region mask (m1 m2 m3 m4) =", (x0 + 24, my + 12), 17, TEXT, anchor="lm")
    bx0 = x0 + 292
    for i, bit in enumerate(mask):
        bx = bx0 + i * 46
        col = CYAN if bit else (60, 64, 70)
        d.rounded_rectangle((bx, my - 6, bx + 38, my + 36), radius=6,
                            fill=(28, 40, 44) if bit else (26, 29, 34), outline=col, width=2)
        en_text(d, str(bit), (bx + 19, my + 15), 22, col, anchor="mm", bold=True)

    # 结论区
    cz = my + 66
    d.line([(x0 + 18, cz - 8), (x1 - 18, cz - 8)], fill=GRID, width=1)
    if op == "outro":
        cn_text(d, "德摩根律：补集 = 逐位取反，交集 = 逐位 AND", (x0 + 24, cz + 8), 17, GOLD, anchor="lm")
        paste_fit(im, formula_img("expr_demorgan"), (x0 + 24, cz + 34), x1 - x0 - 48, 46)
        cn_text(d, "Ā ∩ B̄ = (A∪B)ᶜ：掩码 (0,0,1,1)&(1,0,0,1) = (0,0,0,1)",
                (x0 + 24, cz + 92), 16, DIMTEXT, anchor="lm")
    else:
        cn_text(d, "文氏图 4 块区域 = 4 位掩码 = 真值表 4 行", (x0 + 24, cz + 8), 17, WHITE, anchor="lm")
        cn_text(d, "集合运算 ≡ 选择哪些原子区域点亮", (x0 + 24, cz + 40), 16, CYAN, anchor="lm")
        cn_text(d, "并=逐位 OR · 交=逐位 AND · 补=逐位取反", (x0 + 24, cz + 70), 16, DIMTEXT, anchor="lm")
        cn_text(d, "原子区域构成布尔代数的最小项", (x0 + 24, cz + 100), 16, DIMTEXT, anchor="lm")


CAPTIONS = [
    "集合运算与文氏图：全集 U 被 A、B 两圆切成 4 块互不相交的原子区域，每块对应一个特征向量 (a,b)。",
    "并集点亮 A 或 B 覆盖的三块；交集只点亮正中的 (1,1) 区；差集 A−B 只点亮属于 A、不属于 B 的左月牙。",
    "右侧成员表与左侧高亮同步：任何集合运算都是原子区域的并；德摩根律在掩码逐位运算下自然成立。",
]


def render_frame(data, idx):
    t = idx / FPS
    op = phase_at(t)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.4)
    paste_faded(im, TITLE, W // 2, 78, fade)
    paste_faded(im, SUB, W // 2, 124, fade)
    w, h = WATER.size
    paste_faded(im, WATER, W - 20 - w // 2, 78, fade)

    # 固定公式链
    fy = 150
    paste_fit(im, formula_img("partition"), (24, fy + 2), 560, 46)
    paste_fit(im, formula_img("f_anyop"), (610, fy + 2), 440, 46)
    d.line([(20, fy + 60), (W - 20, fy + 60)], fill=GRID, width=1)
    cn_text(d, "固定公式链 · 只动区域高亮 / 表达式 / 成员表游标 / 掩码读数",
            (W // 2, fy + 66), 15, DIMTEXT, anchor="mt")

    MARGIN, GUTTER = 20, 16
    pw = (W - 2 * MARGIN - GUTTER) // 2
    left = (MARGIN, 246, MARGIN + pw, 1180)
    right = (MARGIN + pw + GUTTER, 246, W - MARGIN, 1180)
    left_panel(im, left, t, op)
    right_panel(im, right, t, op)
    d = ImageDraw.Draw(im)

    top = 1194
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((MARGIN, top + 14, W - MARGIN, top + 16), fill=(48, 52, 58))
    d.rectangle((MARGIN, top + 14, MARGIN + int((W - 2 * MARGIN) * idx / NFRAMES), top + 16), fill=CYAN)
    seg = DURATION / len(CAPTIONS)
    ci = min(int(t / seg), len(CAPTIONS) - 1)
    cn_text(d, CAPTIONS[ci], (W // 2, top + 34), 21, WHITE, anchor="mt")
    en_text(d, "VENN REGIONS  <->  MEMBERSHIP TABLE & REGION MASK",
            (W // 2, top + 82), 13, DIMTEXT, anchor="mt")
    return im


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
    out = os.path.join(HERE, "venn_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
           "-crf", "20", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for idx in range(NFRAMES):
        proc.stdin.write(render_frame(data, idx).tobytes())
        if idx % 150 == 0:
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
    elif "--verify" in sys.argv:
        ok, errs = verify_math()
        print("verify_math:", ok, errs)
    else:
        render_full()
