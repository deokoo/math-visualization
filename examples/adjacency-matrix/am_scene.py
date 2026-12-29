#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""邻接矩阵 (Adjacency Matrix) —— 风格 B 离散豁免版

离散主题遇 B：保留 B 的暗底质感 / 青红边缘 / 琥珀临界线 / 极简排版 / 缓慢平滑运动，
画面主体换成该主题的离散几何图示（五顶点图 ↔ 5×5 矩阵逐格点亮、行和=度数、
A² 两步走法、A³ 迹数三角形、有向图不对称），不套连续曲面。

图 G：5 点 6 边（五边形外圈 1-2-3-4-5-1 + 弦 1-3），唯一三角形 1-2-3。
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

# ---------------- 数学对象 ----------------
N = 5
EDGES = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1), (1, 3)]
DEDGES = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1), (3, 1)]
A = np.zeros((N, N), dtype=int)
for _u, _v in EDGES:
    A[_u - 1, _v - 1] = A[_v - 1, _u - 1] = 1
D = np.zeros((N, N), dtype=int)
for _u, _v in DEDGES:
    D[_u - 1, _v - 1] = 1
A2 = A @ A
A3 = A2 @ A

FORMULAS = {
    "f0": r"$a_{ij}=1\ \Longleftrightarrow\ (v_i,v_j)\in E\qquad (i\neq j)$",
    "f1": r"$d(v_i)=\sum_{j}a_{ij},\qquad \sum_{i,j}a_{ij}=2|E|$",
    "f2": r"$(A^2)_{ij}=\sum_{k}a_{ik}a_{kj}$",
    "f3": r"$\mathrm{tr}(A^3)=6\ \Longrightarrow\ 1\ \mathrm{triangle}$",
    "f4": r"$d^{+}(v_i)=\sum_{j}a_{ij},\qquad d^{-}(v_j)=\sum_{i}a_{ij}$",
    "b0": r"$A=A^{\mathrm{T}},\qquad a_{ii}=0$",
    "b1": r"$\sum_{i,j}a_{ij}=2|E|=12$",
    "b2": r"$(A^2)_{14}=2\ :\ 1\to3\to4,\quad 1\to5\to4$",
    "b3": r"$\mathrm{tr}(A^3)=2+2+2=6=6\times 1$",
    "b4": r"$A\neq A^{\mathrm{T}},\qquad \sum_{i,j}a_{ij}=|E|=6$",
}

# 布局常量
GX, GY, GR = 283, 626, 158
MX, MY, CELL, GAP = 600, 440, 66, 7
LPANEL = (54, 290, 512, 1010)
RPANEL = (532, 290, 1026, 1010)
VPOS = []
for _k in range(5):
    _ang = np.deg2rad(-90 + 72 * _k)
    VPOS.append((int(GX + GR * np.cos(_ang)), int(GY + GR * np.sin(_ang))))


def fonts():
    if not CN_F:
        for px in (46, 26, 23, 21, 20, 19, 18, 17, 16, 15, 14):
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
    TITLE = _text_layer("邻接矩阵", FONT_CN, 46, WHITE)
    SUB = _text_layer("A D J A C E N C Y   M A T R I X   /   G R A P H   S T R U C T U R E",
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
        solid = Image.new("RGBA", im.size, (*TEXT, 255))
        solid.putalpha(im.getchannel("A"))
        _FIMG[key] = solid
    return _FIMG[key]


def formula_in_box(im, key, cx, cy, maxw, maxh, color=None):
    img = formula_img(key)
    if color is not None:
        solid = Image.new("RGBA", img.size, (*color, 255))
        solid.putalpha(img.getchannel("A"))
        img = solid
    fw, fh = img.size
    sc = min(1.0, maxw / fw, maxh / fh)
    if sc < 1.0:
        img = img.resize((max(1, int(fw * sc)), max(1, int(fh * sc))), Image.LANCZOS)
    im.paste(img, (int(cx - img.size[0] / 2), int(cy - img.size[1] / 2)), img)
    return img.size


def draw_formula(im, key, cy=190, maxh=42, maxw=None, color=None):
    maxw = maxw or (W - 220)
    return formula_in_box(im, key, W // 2, cy, maxw, maxh, color)


# ---------------- 通用绘制 ----------------
def bg_texture(im, d, t):
    """风格 B 暗底质感：极淡点阵 + 缓慢琥珀扫描线。"""
    for x in range(36, W, 36):
        for y in range(120, 1190, 36):
            d.point((x, y), fill=(30, 29, 27))
    sx = 54 + 972 * smooth(((t * 0.16) % 1.0))
    d.line([(sx, 286), (sx, 1012)], fill=blend(BG, AMBER, 0.18), width=1)


def panels(d, directed=False):
    for box in (LPANEL, RPANEL):
        d.rounded_rectangle(box, radius=10, fill=blend(BG, (26, 25, 23), 0.7),
                            outline=GRID_DIM, width=1)
    en(d, (LPANEL[0] + 22, 312), "DIGRAPH  D   /   5 VERTICES" if directed else "GRAPH  G   /   5 VERTICES",
       14, CYAN, anchor="lm")
    en(d, (RPANEL[0] + 22, 312), "ADJACENCY  MATRIX  D" if directed else "ADJACENCY  MATRIX",
       14, CYAN, anchor="lm")
    d.line([(LPANEL[0] + 18, 336), (LPANEL[2] - 18, 336)], fill=GRID_DIM, width=1)
    d.line([(RPANEL[0] + 18, 336), (RPANEL[2] - 18, 336)], fill=GRID_DIM, width=1)


def arrow_head(d, p1, p2, frac=0.56, color=AMBER, size=10):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    L = float(np.hypot(dx, dy)) + 1e-9
    ux, uy = dx / L, dy / L
    px, py = x1 + dx * frac, y1 + dy * frac
    nx, ny = -uy, ux
    tip = (px + ux * size * 0.55, py + uy * size * 0.55)
    b1 = (px - ux * size * 0.6 + nx * size * 0.55, py - uy * size * 0.6 + ny * size * 0.55)
    b2 = (px - ux * size * 0.6 - nx * size * 0.55, py - uy * size * 0.6 - ny * size * 0.55)
    d.polygon([tip, b1, b2], fill=color)


def draw_graph(d, t, shown=None, bright=None, v_hi=(), paths=(), triangle=False,
               directed=False, chord_red=False):
    """画五点图；shown/bright 为 1-indexed 边集合，paths 为顶点序列列表。"""
    shown = set(shown or [])
    bright = set(bright or [])
    v_hi = set(v_hi)

    if triangle:
        poly = [VPOS[0], VPOS[1], VPOS[2]]
        d.polygon(poly, fill=blend(BG, AMBER, 0.16))

    # 底边
    all_edges = DEDGES if directed else EDGES
    for u, v in all_edges:
        p1, p2 = VPOS[u - 1], VPOS[v - 1]
        is_red = directed and chord_red and (u, v) == (3, 1)
        col = RED if is_red else (CYAN if (u, v) in bright else GRID)
        if (u, v) in shown or bright or directed:
            if (u, v) in bright or directed:
                d.line([p1, p2], fill=blend(BG, col, 0.20), width=8)
            d.line([p1, p2], fill=col, width=3 if ((u, v) in bright or directed) else 2)
            if directed:
                arrow_head(d, p1, p2, 0.58, col, 11)
        else:
            d.line([p1, p2], fill=GRID_DIM, width=1)

    # 两步路径 / 闭合三步走法
    for pi, path in enumerate(paths):
        a0 = smooth((t - (8.9 + pi * 1.15)) / 0.55)
        if a0 <= 0.01:
            continue
        col = blend(BG, AMBER, a0)
        for k in range(len(path) - 1):
            p1, p2 = VPOS[path[k] - 1], VPOS[path[k + 1] - 1]
            d.line([p1, p2], fill=blend(BG, AMBER, 0.18 * a0), width=11)
            d.line([p1, p2], fill=col, width=4)
            arrow_head(d, p1, p2, 0.52, col, 11)

    # 顶点
    for i, (x, y) in enumerate(VPOS, start=1):
        if i in v_hi:
            d.ellipse((x - 36, y - 36, x + 36, y + 36),
                      fill=blend(BG, AMBER, 0.14), outline=blend(BG, AMBER, 0.55), width=1)
        col = AMBER if i in v_hi else CYAN
        d.ellipse((x - 27, y - 27, x + 27, y + 27),
                  fill=BG, outline=col, width=3 if i in v_hi else 2)
        en(d, (x, y), str(i), 26, WHITE, bold=True)


def draw_matrix(im, d, mat, row_hi=(), col_hi=(), cell_hi=(), red_cells=(),
                row_sum=True, col_sum=None, show_vals=True, binary=False,
                diag_hi=False):
    """画 5×5 矩阵；cell_hi 琥珀框、red_cells 红框。"""
    row_hi, col_hi = set(row_hi), set(col_hi)
    cell_hi, red_cells = set(cell_hi), set(red_cells)
    span = 5 * CELL + 4 * GAP
    for j in range(5):
        cx = MX + j * (CELL + GAP) + CELL / 2
        col = AMBER if j in col_hi else CYAN
        en(d, (cx, MY - 28), str(j + 1), 18, col, bold=False)
    # 行和 / 列和表头
    if row_sum:
        en(d, (MX + span + 34, MY - 28), "SUM", 13, DIM)
    if col_sum is not None:
        en(d, (MX - 34, MY + span + 28), "IN", 13, DIM)

    for i in range(5):
        ry = MY + i * (CELL + GAP)
        if i in row_hi:
            d.rounded_rectangle((MX - 44, ry - 4, MX + span + 66, ry + CELL + 4),
                                radius=8, fill=blend(BG, AMBER, 0.09),
                                outline=blend(BG, AMBER, 0.55), width=1)
        en(d, (MX - 32, ry + CELL / 2), str(i + 1), 18, AMBER if i in row_hi else CYAN)
        for j in range(5):
            cx = MX + j * (CELL + GAP)
            val = int(mat[i, j])
            pos = (i + 1, j + 1)
            is_hi = pos in cell_hi
            is_red = pos in red_cells
            active = val > 0
            if binary:
                base = CYAN if active else RED
                fill = blend(BG, base, 0.24 if active else 0.055)
                outline = AMBER if is_hi else (RED if is_red else (base if active else blend(BG, RED_DIM, 0.45)))
            else:
                k = min(1.0, val / 6.0)
                base = CYAN if active else RED
                fill = blend(BG, base, 0.09 + 0.22 * k if active else 0.045)
                outline = AMBER if is_hi else (RED if is_red else (base if active else blend(BG, RED_DIM, 0.40)))
            if diag_hi and i == j:
                fill = blend(BG, AMBER, 0.22)
                outline = AMBER
            d.rounded_rectangle((cx + 1, ry + 1, cx + CELL - 1, ry + CELL - 1),
                                radius=6, fill=fill, outline=outline,
                                width=3 if (is_hi or is_red or (diag_hi and i == j)) else 1)
            if show_vals:
                tc = AMBER if (is_hi or (diag_hi and i == j)) else (WHITE if active else blend(BG, DIM, 0.65))
                en(d, (cx + CELL / 2, ry + CELL / 2), str(val), 26, tc, bold=True)
        if row_sum:
            s = int(mat[i].sum())
            en(d, (MX + span + 34, ry + CELL / 2), str(s), 22,
               AMBER if i in row_hi else TEXT, bold=True)
    if col_sum is not None:
        for j in range(5):
            cx = MX + j * (CELL + GAP) + CELL / 2
            en(d, (cx, MY + span + 28), str(int(col_sum[j])), 22, RED, bold=True)


def card(d, im, x1, y1, x2, y2, lines, accent=CYAN):
    d.rounded_rectangle((x1, y1, x2, y2), radius=8,
                        fill=blend(BG, accent, 0.06), outline=blend(BG, accent, 0.45), width=1)
    n = len(lines)
    for k, (txt, col, px) in enumerate(lines):
        cy = y1 + (y2 - y1) * (k + 1) / (n + 1)
        cn(d, ((x1 + x2) / 2, cy), txt, px, col)


def rule(d, y, color=AMBER, width=1):
    d.line([(90, y), (W - 90, y)], fill=color, width=width)


def bottom_band(im, d, fkey, note, col=AMBER):
    d.rounded_rectangle((54, 1034, 1026, 1168), radius=10,
                        fill=blend(BG, col, 0.07), outline=blend(BG, col, 0.50), width=1)
    formula_in_box(im, fkey, W // 2, 1084, 900, 52, col)
    d.line([(110, 1118), (W - 110, 1118)], fill=GRID_DIM, width=1)
    cn(d, (W // 2, 1144), note, 20, TEXT)


# ---------------- 时间线 ----------------
PHASES = [
    (0.0, 4.2,  "intro",     "无向图的每一条边，在邻接矩阵里同时点亮对称的两个 1；对角线全为 0，表示没有自环。", "f0", "b0", "无向图对应对称的 0-1 矩阵"),
    (4.2, 8.4,  "degree",    "第 i 行的元素之和恰好是顶点 v_i 的度数；每条边贡献两个 1，所以全表之和等于边数的两倍。", "f1", "b1", "每条边被两端的行各数一次"),
    (8.4, 13.0, "walks",     "矩阵平方 A^2 的第 (i,j) 格，正好是从 v_i 到 v_j 的长度为 2 的走法总数；对角元回到度数。", "f2", "b2", "矩阵乘法把两步路径数直接算出来"),
    (13.0, 17.4,"triangles", "三次幂 A^3 的对角元统计闭合三步走法；一个三角形贡献 6 条，因此迹等于 6 倍三角形个数。", "f3", "b3", "闭合三步走法数出唯一的三角形"),
    (17.4, 22.0,"directed",  "改成有向图后矩阵不再对称：行和是出度、列和是入度，每条有向边只在全表里记一次。", "f4", "b4", "箭头方向决定行与列，总和等于边数"),
]
STAGES = ["01 / EDGE TO ENTRY", "02 / ROW SUM = DEGREE", "03 / A SQUARED : 2-WALKS",
          "04 / TRACE A CUBED : TRIANGLES", "05 / DIRECTED : ASYMMETRY"]


def phase_at(t):
    for lo, hi, key, cap, fk, bk, note in PHASES:
        if lo <= t < hi:   # 必须按结束时间判定（隐藏 bug 警示）
            return key, cap, fk, bk, note
    p = PHASES[-1]
    return p[2], p[3], p[4], p[5], p[6]


# ---------------- 分镜 ----------------
def draw_intro(im, d, t):
    k = reveal_count(t, 0.7, 3.5, 6)
    shown = EDGES[:k]
    hi_cells = set()
    for u, v in shown:
        hi_cells.add((u, v))
        hi_cells.add((v, u))
    draw_graph(d, t, shown=shown, bright=shown)
    draw_matrix(im, d, A, cell_hi=hi_cells, row_sum=False, binary=True)
    card(d, im, 566, 862, 1000, 980, [
        ("已点亮边数  %d / 6" % k, AMBER, 20),
        ("对称：a(i,j) = a(j,i)", CYAN, 19),
        ("无自环：主对角线全为 0", TEXT, 19),
    ])
    en(d, (283, 876), "EDGE  (u,v)   <-->   TWO ENTRIES", 15, CYAN)
    cn(d, (283, 926), "每条边在矩阵里成对出现", 20, WHITE)
    cn(d, (283, 968), "青色亮格 = 相邻；暗红格 = 不相邻", 17, DIM)


def draw_degree(im, d, t):
    hi = min(4, max(0, int((t - 4.35) / 0.78)))
    inc = [e for e in EDGES if hi + 1 in e]
    draw_graph(d, t, shown=EDGES, bright=inc, v_hi={hi + 1})
    draw_matrix(im, d, A, row_hi={hi}, row_sum=True, binary=True)
    # 度数小柱图
    bx0, by_bot = 150, 950
    degs = [int(A[i].sum()) for i in range(5)]
    for i, deg in enumerate(degs):
        x = bx0 + i * 66
        h = 12 + 16 * deg
        col = AMBER if i == hi else CYAN_DIM
        d.rounded_rectangle((x, by_bot - h, x + 38, by_bot), radius=4,
                            fill=blend(BG, col, 0.28), outline=col, width=1)
        en(d, (x + 19, 968), str(i + 1), 14, AMBER if i == hi else DIM)
        en(d, (x + 19, by_bot - h - 12), str(deg), 15, col)
    cn(d, (283, 992), "行和 = 顶点的度（柱高）", 17, WHITE)
    card(d, im, 566, 862, 1000, 980, [
        ("第 %d 行之和 = d(v%d) = %d" % (hi + 1, hi + 1, degs[hi]), AMBER, 20),
        ("各行和：3, 2, 3, 2, 2", CYAN, 19),
        ("全表之和 12 = 2 × 6 条边", TEXT, 19),
    ])


def draw_walks(im, d, t):
    paths = [[1, 3, 4], [1, 5, 4]]
    draw_graph(d, t, shown=EDGES, bright=[], v_hi={1, 4}, paths=paths)
    draw_matrix(im, d, A2, cell_hi={(1, 4)}, red_cells={(1, 5)}, row_sum=False)
    en(d, (283, 876), "A^2  [1,4] = 2   /   A^2  [1,5] = 0", 16, AMBER)
    cn(d, (283, 926), "两步路径：1-3-4 与 1-5-4", 19, WHITE)
    cn(d, (283, 968), "1 与 5 相邻，却没有共同邻居", 17, DIM)
    card(d, im, 566, 862, 1000, 980, [
        ("(A^2)[1,4] = 2 条两步走法", AMBER, 20),
        ("(A^2)[1,5] = 0：只数恰好两步", RED, 19),
        ("对角元 (A^2)[i,i] = 度数", CYAN, 19),
    ])


def draw_triangles(im, d, t):
    draw_graph(d, t, shown=EDGES, bright=[(1, 2), (2, 3), (1, 3)],
               v_hi={1, 2, 3}, paths=[[1, 2, 3, 1]], triangle=True)
    draw_matrix(im, d, A3, row_sum=False, diag_hi=True)
    en(d, (283, 876), "UNIQUE TRIANGLE  :  1 - 2 - 3", 16, AMBER)
    cn(d, (283, 926), "三角形 1-2-3 贡献 6 条闭合三步走法", 18, WHITE)
    cn(d, (283, 968), "其余两点不在任何三角形中", 17, DIM)
    card(d, im, 566, 862, 1000, 980, [
        ("A^3 对角元：2, 2, 2, 0, 0", AMBER, 20),
        ("迹 tr(A^3) = 2+2+2 = 6", CYAN, 19),
        ("6 = 6 × 1 个三角形", TEXT, 19),
    ])


def draw_directed(im, d, t):
    draw_graph(d, t, directed=True, chord_red=True, v_hi={3})
    mism = set()
    for i in range(5):
        for j in range(5):
            if D[i, j] != D[j, i]:
                mism.add((i + 1, j + 1))
    draw_matrix(im, d, D, row_sum=True, col_sum=D.sum(axis=0),
                red_cells=mism, binary=True)
    en(d, (283, 876), "1->2->3->4->5->1   +   3->1", 16, AMBER)
    cn(d, (283, 926), "有向三角形 1->2->3->1", 19, WHITE)
    cn(d, (283, 968), "红色格标出矩阵的不对称位置", 17, RED)
    card(d, im, 566, 862, 1000, 980, [
        ("行和（出度）：1, 1, 2, 1, 1", CYAN, 20),
        ("列和（入度）：2, 1, 1, 1, 1", RED, 19),
        ("全表之和 = 6 = |E|（非 2|E|）", AMBER, 19),
    ])


def render_frame(idx):
    t = idx / FPS
    key, cap, fk, bk, note = phase_at(t)
    fade = min(1.0, t / 1.2)

    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    bg_texture(im, d, t)
    panels(d, directed=(key == "directed"))

    paste_faded(im, TITLE, W // 2, 46, fade)
    paste_faded(im, SUB, W // 2, 92, fade)
    ww, wh = WATER.size
    paste_faded(im, WATER, W - 18 - ww // 2, 46, fade)

    si = ["intro", "degree", "walks", "triangles", "directed"].index(key)
    en(d, (90, 140), STAGES[si], 15, AMBER, anchor="lm")
    draw_formula(im, fk, cy=190, maxh=42)
    d.line([(90, 246), (W - 90, 246)], fill=GRID_DIM, width=1)

    if key == "intro":
        draw_intro(im, d, t)
    elif key == "degree":
        draw_degree(im, d, t)
    elif key == "walks":
        draw_walks(im, d, t)
    elif key == "triangles":
        draw_triangles(im, d, t)
    else:
        draw_directed(im, d, t)

    bottom_band(im, d, bk, note)

    top = 1192
    d.rectangle((0, top, W, H), fill=(22, 21, 20))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((40, top + 14, W - 40, top + 16), fill=(56, 54, 50))
    d.rectangle((40, top + 14, 40 + int((W - 80) * idx / NFRAMES), top + 16), fill=AMBER)
    cn(d, (W // 2, top + 40), cap, 19, WHITE)
    en(d, (W // 2, top + 84), "EDGES  /  DEGREES  /  WALKS  /  TRIANGLES  /  DIRECTION", 12, DIM)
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
    out = os.path.join(HERE, "am_silent.mp4")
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
