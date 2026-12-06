# -*- coding: utf-8 -*-
"""
基与坐标变换 (Basis and Coordinate Change) — 风格 D 双面板教程
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.

左栏 = 几何：同一个箭头 v，青色标准坐标分解 + 金色新基坐标分解 + 斜格单位胞。
右栏 = 代数：基矩阵 P 与 P^-1、实时坐标读数游标、方格/斜格对照小图。
固定公式链全程不动，只动向量 / 分解 / 读数 / 游标。无 Manim、无 LaTeX。

数学设定：
  E = {e1=(1,0), e2=(0,1)}
  B = {b1=(2,1), b2=(-1,1)}
  P = [b1 b2] = [[2,-1],[1,1]], det P = 3, P^-1 = (1/3)[[1,1],[-1,2]]
  x = P [v]_B,  [v]_B = P^-1 x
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
WHITE = (238, 240, 243)

import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

B1 = np.array([2.0, 1.0])
B2 = np.array([-1.0, 1.0])
P = np.column_stack([B1, B2])                     # [[2,-1],[1,1]]
PINV = np.array([[1.0, 1.0], [-1.0, 2.0]]) / 3.0
DET_P = 3.0

FORMULAS = {
    "decomp": r"$v=c_1 b_1+c_2 b_2$",
    "forward": r"$x=P\,[v]_B,\quad P=[b_1\ b_2]$",
    "inverse": r"$[v]_B=P^{-1}x$",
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


_FCACHE = {}


def formula_img(key):
    if key not in _FCACHE:
        _FCACHE[key] = Image.open(_fname(key)).convert("RGBA")
    return _FCACHE[key]


def cn_text(im, d, text, xy, size, fill, anchor=None, font=None):
    d.text(xy, text, font=ImageFont.truetype(font or FONT_CN, size), fill=fill, anchor=anchor)


def en_text(im, d, text, xy, size, fill, anchor=None, bold=False):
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


def dashed(d, p0, p1, color, width=1, dash=7, gap=5):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    n = int(L / (dash + gap)) + 1
    for i in range(n):
        s = i * (dash + gap)
        e = min(s + dash, L)
        if s >= L:
            break
        d.line([(x0 + dx * s / L, y0 + dy * s / L),
                (x0 + dx * e / L, y0 + dy * e / L)], fill=color, width=width)


def arrow(d, p0, p1, color, width=3, head=11):
    x0, y0 = p0
    x1, y1 = p1
    d.line([(x0, y0), (x1, y1)], fill=color, width=width)
    ang = math.atan2(y1 - y0, x1 - x0)
    a1 = ang + math.pi * 0.83
    a2 = ang - math.pi * 0.83
    d.polygon([(x1, y1),
               (x1 + head * math.cos(a1), y1 + head * math.sin(a1)),
               (x1 + head * math.cos(a2), y1 + head * math.sin(a2))], fill=color)


def panel_base(d, box, header):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0, x1, y1), radius=10, fill=PANEL_BG, outline=GRID, width=1)
    d.line([(x0 + 12, y0 + 52), (x1 - 12, y0 + 52)], fill=GRID, width=1)
    cn_text(None, d, header, (x0 + 16, y0 + 26), 22, WHITE, anchor="lm")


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
    TITLE = _text_layer("基与坐标变换", FONT_CN, 38, WHITE)
    SUB = _text_layer("B A S I S   A N D   C O O R D I N A T E   C H A N G E", FONT_EN, 12, DIMTEXT)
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


def current_state(t):
    """物理时间到视频时间的唯一映射：箭头缓慢转一圈。"""
    theta = 0.55 + 2.0 * math.pi * (t / DURATION)
    x = 2.4 * np.array([math.cos(theta), math.sin(theta)])
    c = PINV @ x
    return x, c


# ---------------------------------------------------------------------------
# 左栏：几何 —— 同一向量 v 的两种分解
# ---------------------------------------------------------------------------
def left_panel(im, d, box, t):
    x0, y0, x1, y1 = box
    panel_base(d, box, "① 几何：同一个箭头，两套坐标")

    cx, cy = x0 + 256, y0 + 340
    S = 64.0

    def M(pt):
        return (cx + float(pt[0]) * S, cy - float(pt[1]) * S)

    # 绘图区边界（用于预检）
    px0, px1 = cx - 3.6 * S, cx + 3.6 * S
    py0, py1 = cy - 3.2 * S, cy + 3.2 * S

    # 方格网格 + 坐标轴
    for gx in range(-3, 4):
        px = cx + gx * S
        d.line([(px, py0), (px, py1)], fill=GRID, width=1)
    for gy in range(-3, 4):
        py = cy - gy * S
        d.line([(px0, py), (px1, py)], fill=GRID, width=1)
    d.line([(px0, cy), (px1, cy)], fill=(96, 102, 110), width=1)
    d.line([(cx, py0), (cx, py1)], fill=(96, 102, 110), width=1)

    # 新基的单位平行四边形（B 的“一格”）
    cell = [M(np.array([0.0, 0.0])), M(B1), M(B1 + B2), M(B2)]
    d.polygon(cell, fill=(36, 33, 27))
    for i in range(4):
        dashed(d, cell[i], cell[(i + 1) % 4], (116, 94, 55), width=1, dash=6, gap=5)

    # 标准基 e1, e2（青，短箭头）
    arrow(d, M([0, 0]), M([1, 0]), CYAN, width=2, head=8)
    arrow(d, M([0, 0]), M([0, 1]), CYAN, width=2, head=8)
    en_text(im, d, "e1", M([1, -0.18]), 14, CYAN)
    en_text(im, d, "e2", M([-0.32, 1]), 14, CYAN)

    # 新基 b1(2,1) / b2(-1,1)
    arrow(d, M([0, 0]), M(B1), GOLD, width=3, head=10)
    arrow(d, M([0, 0]), M(B2), VIOLET, width=3, head=10)
    en_text(im, d, "b1", (M(B1)[0] + 7, M(B1)[1] - 3), 15, GOLD, bold=True)
    en_text(im, d, "b2", (M(B2)[0] - 24, M(B2)[1] - 12), 15, VIOLET, bold=True)

    x, c = current_state(t)

    # 标准分解：O -> (x,0) -> v（青虚线）
    p_mid_e = M([x[0], 0.0])
    p_v = M(x)
    dashed(d, M([0, 0]), p_mid_e, CYAN, width=2, dash=8, gap=5)
    dashed(d, p_mid_e, p_v, CYAN, width=2, dash=8, gap=5)
    d.ellipse((p_mid_e[0] - 4, p_mid_e[1] - 4, p_mid_e[0] + 4, p_mid_e[1] + 4), fill=CYAN)

    # 新基分解：O -> c1*b1 -> v（金虚线）
    p_mid_b = M(c[0] * B1)
    dashed(d, M([0, 0]), p_mid_b, GOLD, width=2, dash=8, gap=5)
    dashed(d, p_mid_b, p_v, GOLD, width=2, dash=8, gap=5)
    d.ellipse((p_mid_b[0] - 4, p_mid_b[1] - 4, p_mid_b[0] + 4, p_mid_b[1] + 4), fill=GOLD)

    # 同一个向量 v（白）
    arrow(d, M([0, 0]), p_v, WHITE, width=4, head=12)
    d.ellipse((p_v[0] - 6, p_v[1] - 6, p_v[0] + 6, p_v[1] + 6), fill=RED, outline=WHITE, width=1)
    en_text(im, d, "v", (p_v[0] + 10, p_v[1] - 8), 17, WHITE, bold=True)

    # 图例 + 读数
    ly = y0 + 610
    d.line([(x0 + 18, ly - 10), (x1 - 18, ly - 10)], fill=GRID, width=1)
    d.line([(x0 + 20, ly + 8), (x0 + 48, ly + 8)], fill=CYAN, width=2)
    cn_text(im, d, "青虚线：标准基下的分量", (x0 + 58, ly), 17, TEXT, anchor="lm")
    d.line([(x0 + 20, ly + 42), (x0 + 48, ly + 42)], fill=GOLD, width=2)
    cn_text(im, d, "金虚线：新基下的分量", (x0 + 58, ly + 34), 17, TEXT, anchor="lm")
    d.line([(x0 + 20, ly + 76), (x0 + 48, ly + 76)], fill=(116, 94, 55), width=2)
    cn_text(im, d, "暗金斜格：新基的一格（面积 3）", (x0 + 58, ly + 68), 17, TEXT, anchor="lm")
    cn_text(im, d, "箭头 v 始终没动，变的只是分解方式", (x0 + 20, ly + 116), 18, WHITE, anchor="lm")


# ---------------------------------------------------------------------------
# 右栏工具：矩阵 / 小坐标图
# ---------------------------------------------------------------------------
def draw_matrix(im, d, x, y, vals, col_colors, cellw=50, cellh=34, scalar=None):
    """x,y: 矩阵左上角（含方括号）；返回右边界。"""
    left = x + (44 if scalar else 0)
    if scalar:
        en_text(im, d, scalar, (x + 2, y + 28), 22, WHITE)
    right = left + 2 * cellw + 16
    top, bot = y - 2, y + 2 * cellh + 4
    for bx, sgn in ((left, 1), (right, -1)):
        d.line([(bx + 10 * sgn, top), (bx, top), (bx, bot), (bx + 10 * sgn, bot)],
               fill=WHITE, width=2)
    for row in range(2):
        for col in range(2):
            en_text(im, d, "%d" % vals[row][col],
                    (left + 12 + col * cellw, y + 4 + row * cellh),
                    22, col_colors[col], anchor="lt", bold=True)
    return right


def mini_e(im, d, box, x, c):
    mx0, my0, mx1, my1 = box
    mw, mh = mx1 - mx0, my1 - my0
    mini = Image.new("RGB", (mw, mh), (26, 28, 33))
    dd = ImageDraw.Draw(mini)
    ccx, ccy = mw / 2, mh / 2
    s = 32.0

    def Q(pt):
        return (ccx + float(pt[0]) * s, ccy - float(pt[1]) * s)

    for g in range(-3, 4):
        px, py = Q([g, 0])[0], Q([0, g])[1]
        dd.line([(px, 0), (px, mh)], fill=GRID, width=1)
        dd.line([(0, py), (mw, py)], fill=GRID, width=1)
    dd.line([(0, ccy), (mw, ccy)], fill=(96, 102, 110), width=1)
    dd.line([(ccx, 0), (ccx, mh)], fill=(96, 102, 110), width=1)
    q = Q(x)
    dashed(dd, (ccx, ccy), (q[0], ccy), CYAN, width=1, dash=5, gap=4)
    dashed(dd, (q[0], ccy), q, CYAN, width=1, dash=5, gap=4)
    dd.ellipse((q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6), fill=RED, outline=WHITE, width=1)
    cn_text(None, dd, "E：方格", (10, 8), 16, WHITE)
    en_text(None, dd, "( %.2f , %.2f )" % (x[0], x[1]), (10, mh - 26), 15, CYAN)
    im.paste(mini, (mx0, my0))


def mini_b(im, d, box, x, c):
    mx0, my0, mx1, my1 = box
    mw, mh = mx1 - mx0, my1 - my0
    mini = Image.new("RGB", (mw, mh), (26, 28, 33))
    dd = ImageDraw.Draw(mini)
    ccx, ccy = mw / 2, mh / 2
    s = 32.0

    def Q(pt):
        return (ccx + float(pt[0]) * s, ccy - float(pt[1]) * s)

    # 斜格：c1 = k（平行 b2）与 c2 = k（平行 b1）
    for k in range(-4, 5):
        p0 = Q(k * B1 - 6 * B2)
        p1 = Q(k * B1 + 6 * B2)
        dd.line([p0, p1], fill=(66, 58, 44), width=1)
        q0 = Q(-6 * B1 + k * B2)
        q1 = Q(6 * B1 + k * B2)
        dd.line([q0, q1], fill=(66, 58, 44), width=1)
    dd.line([(0, ccy), (mw, ccy)], fill=(96, 102, 110), width=1)
    dd.line([(ccx, 0), (ccx, mh)], fill=(96, 102, 110), width=1)
    pm = Q(c[0] * B1)
    q = Q(x)
    dashed(dd, (ccx, ccy), pm, GOLD, width=1, dash=5, gap=4)
    dashed(dd, pm, q, GOLD, width=1, dash=5, gap=4)
    dd.ellipse((q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6), fill=RED, outline=WHITE, width=1)
    cn_text(None, dd, "B：斜格", (10, 8), 16, WHITE)
    en_text(None, dd, "[ %.2f , %.2f ]" % (c[0], c[1]), (10, mh - 26), 15, GOLD)
    im.paste(mini, (mx0, my0))


# ---------------------------------------------------------------------------
# 右栏：代数 —— P / P^-1 / 读数游标 / 方格与斜格
# ---------------------------------------------------------------------------
def right_panel(im, d, box, t):
    x0, y0, x1, y1 = box
    panel_base(d, box, "② 代数：矩阵 P 是坐标翻译器")

    # 基矩阵
    en_text(im, d, "P =", (x0 + 26, y0 + 106), 21, WHITE, bold=True)
    draw_matrix(im, d, x0 + 78, y0 + 108, [[2, -1], [1, 1]], [GOLD, VIOLET], cellw=48)
    en_text(im, d, "b1", (x0 + 108, y0 + 76), 15, GOLD, anchor="mt", bold=True)
    en_text(im, d, "b2", (x0 + 156, y0 + 76), 15, VIOLET, anchor="mt", bold=True)

    en_text(im, d, "P⁻¹ =", (x0 + 242, y0 + 106), 21, WHITE, bold=True)
    draw_matrix(im, d, x0 + 322, y0 + 108, [[1, 1], [-1, 2]], [WHITE, WHITE],
                cellw=48, scalar="1/3")
    cn_text(im, d, "P 的两列 = 新基向量写在标准坐标里", (x0 + 26, y0 + 190), 17, GOLD)

    x, c = current_state(t)
    back = P @ c

    # 读数框 + 移动游标
    rx0, ry0, rx1, ry1 = x0 + 26, y0 + 220, x1 - 26, y0 + 344
    d.rounded_rectangle((rx0, ry0, rx1, ry1), radius=8, fill=(28, 31, 36), outline=GRID, width=1)
    cursor = int(t / 3.6) % 3
    row_y = [ry0 + 11, ry0 + 45, ry0 + 79]
    colors = [CYAN, GOLD, WHITE]
    labels = [
        "标准坐标  x = ( %+.2f , %+.2f )" % (x[0], x[1]),
        "新基坐标  [v]_B = ( %+.2f , %+.2f )" % (c[0], c[1]),
        "回代校验  P[v]_B = ( %+.2f , %+.2f )" % (back[0], back[1]),
    ]
    d.rounded_rectangle((rx0 + 4, row_y[cursor] - 4, rx1 - 4, row_y[cursor] + 30),
                        radius=5, fill=(38, 42, 48))
    d.polygon([(rx0 + 10, row_y[cursor] + 8), (rx0 + 20, row_y[cursor] + 3),
               (rx0 + 20, row_y[cursor] + 13)], fill=colors[cursor])
    for i in range(3):
        cn_text(im, d, labels[i], (rx0 + 30, row_y[i]), 17, colors[i])

    # 方格 / 斜格对照
    mini_e(im, d, (x0 + 26, y0 + 360, x0 + 244, y0 + 590), x, c)
    mini_b(im, d, (x0 + 268, y0 + 360, x0 + 486, y0 + 590), x, c)
    cn_text(im, d, "同一个红点：方格读数 ≠ 斜格读数", (x0 + 26, y0 + 604), 17, TEXT)

    # 结论
    d.line([(x0 + 18, y0 + 644), (x1 - 18, y0 + 644)], fill=GRID, width=1)
    cn_text(im, d, "x = P [v]_B；[v]_B = P⁻¹ x", (x0 + 26, y0 + 664), 20, WHITE)
    cn_text(im, d, "det P = 3：单位方格变成面积 3 的斜格", (x0 + 26, y0 + 706), 17, DIMTEXT)
    cn_text(im, d, "向量没动，换的只是量它的尺子", (x0 + 26, y0 + 742), 18, CYAN)

    # 底部三步链：把“乘 P / 乘 P⁻¹”的往返关系再画一遍
    d.line([(x0 + 18, y0 + 784), (x1 - 18, y0 + 784)], fill=GRID, width=1)
    box_y, box_h = y0 + 800, 44
    for bx, bw, lab, col in ((x0 + 28, 118, "[v]_B", GOLD),
                             (x0 + 202, 96, "x", CYAN),
                             (x0 + 362, 118, "[v]_B", GOLD)):
        d.rounded_rectangle((bx, box_y, bx + bw, box_y + box_h), radius=6,
                            fill=(30, 33, 38), outline=col, width=1)
        en_text(im, d, lab, (bx + bw / 2, box_y + 22), 19, col, anchor="mm", bold=True)
    arrow(d, (x0 + 148, box_y + 22), (x0 + 198, box_y + 22), WHITE, width=2, head=8)
    arrow(d, (x0 + 300, box_y + 22), (x0 + 358, box_y + 22), WHITE, width=2, head=8)
    en_text(im, d, "P", (x0 + 173, box_y - 18), 16, WHITE, anchor="mt", bold=True)
    en_text(im, d, "P^-1", (x0 + 329, box_y - 18), 16, WHITE, anchor="mt", bold=True)
    cn_text(im, d, "乘 P 换到标准坐标，乘 P⁻¹ 换回新基坐标",
            (x0 + 26, y0 + 862), 17, DIMTEXT)


CAPTIONS = [
    "先看几何：同一个白色箭头 v，青虚线是它在标准基下的分解，金虚线是它在新基下的分解。",
    "把新基向量 b1、b2 写成矩阵 P 的两列，P 就把「新基坐标」翻译成「标准坐标」：x = P[v]_B。",
    "反过来用 P⁻¹ 把标准坐标翻回新基坐标。红点没动，只是方格的读数换成了斜格的读数。",
]


def render_frame(data, idx):
    t = idx / FPS
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.4)
    paste_faded(im, TITLE, W // 2, 46, fade)
    paste_faded(im, SUB, W // 2, 92, fade)
    w, h = WATER.size
    paste_faded(im, WATER, W - 20 - w // 2, 46, fade)

    # 固定公式链
    fy = 118
    d.line([(20, fy + 66), (W - 20, fy + 66)], fill=GRID, width=1)
    paste_fit(im, formula_img("decomp"), (24, fy + 6), 300, 52)
    paste_fit(im, formula_img("forward"), (340, fy + 6), 450, 52)
    paste_fit(im, formula_img("inverse"), (810, fy + 6), 200, 52)
    cn_text(im, d, "固定公式链 · 只动向量 / 分解 / 读数 / 游标", (W // 2, fy + 80),
            15, DIMTEXT, anchor="mt")

    MARGIN, GUTTER = 20, 16
    pw = (W - 2 * MARGIN - GUTTER) // 2
    left = (MARGIN, 214, MARGIN + pw, 1148)
    right = (MARGIN + pw + GUTTER, 214, W - MARGIN, 1148)
    left_panel(im, d, left, t)
    right_panel(im, d, right, t)

    top = 1162
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((MARGIN, top + 14, W - MARGIN, top + 16), fill=(48, 52, 58))
    d.rectangle((MARGIN, top + 14, MARGIN + int((W - 2 * MARGIN) * idx / NFRAMES), top + 16),
                fill=CYAN)
    seg = DURATION / len(CAPTIONS)
    ci = min(int(t / seg), len(CAPTIONS) - 1)
    cn_text(im, d, CAPTIONS[ci], (W // 2, top + 34), 22, WHITE, anchor="mt")
    en_text(im, d, "GEOMETRY  <->  CHANGE-OF-BASIS MATRIX", (W // 2, top + 82),
            13, DIMTEXT, anchor="mt")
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
    out = os.path.join(HERE, "basis_silent.mp4")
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
    else:
        render_full()
