# -*- coding: utf-8 -*-
"""
图着色 (Graph Coloring) — 风格 D 双面板教程
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.

左栏 = 图论结构：一个具体图的顶点与边，按 Welsh-Powell 贪心顺序逐点着色，
       邻接顶点不能同色；当前顶点高亮，禁止色集合动态显示。
右栏 = 解析进程：邻接矩阵 / 贪心步骤表 / 色数读数游标，与左栏同步。

固定公式链全程不动，只动顶点颜色 / 邻接矩阵高亮 / 色数读数 / 游标。无 Manim、无 LaTeX。

数学设定（轮图 W_5：中心 + 5 个外围顶点，本例色数 = 4）：
  顶点 0=中心, 1..5=外围五边形
  边：辐条 0-i (i=1..5) + 五边形 1-2-3-4-5-1
  W_5 含奇圈 C_5 → χ ≥ 3；中心与所有外围相邻 → 需第 4 色 → χ(W_5)=4
  贪心（Welsh-Powell，按度降序 0,1,2,3,4,5）恰好用 4 色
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

# 贪心着色调色板（4 色）
PALETTE = [CYAN, RED, GOLD, VIOLET]
COLOR_NAMES = ["青", "红", "金", "紫"]

import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# ---------------- 图数据：轮图 W5 ----------------
N = 6
CENTER = 0
OUTER = [1, 2, 3, 4, 5]
EDGES = [(0, i) for i in range(1, 6)] + [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1)]
ADJ = {i: set() for i in range(N)}
for _u, _v in EDGES:
    ADJ[_u].add(_v)
    ADJ[_v].add(_u)
ORDER = [0, 1, 2, 3, 4, 5]   # Welsh-Powell：中心度5，外围度3，同度按编号
DEG = {i: len(ADJ[i]) for i in range(N)}


def greedy_assign():
    """按 ORDER 贪心：取邻居已用色之外的最小色号。"""
    assign, steps = {}, []
    for v in ORDER:
        forb = sorted({assign[u] for u in ADJ[v] if u in assign})
        c = 0
        while c in forb:
            c += 1
        assign[v] = c
        steps.append((v, forb, c))
    return assign, steps


ASSIGN, STEPS = greedy_assign()
CHI = max(ASSIGN.values()) + 1
# 着色阶段：每个顶点 2.0s，起点 2.4s
T_START = 2.4
T_STEP = 2.0
T_END = T_START + T_STEP * N     # 14.4s

FORMULAS = {
    "proper": r"$c(u)\neq c(v),\quad \forall (u,v)\in E$",
    "chromatic": r"$\chi(G)=\min\{k:\ G\ \mathrm{is}\ k\mathrm{-colorable}\}$",
    "wheel": r"$\chi(W_5)=4$",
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
    TITLE = _text_layer("图着色", FONT_CN, 38, WHITE)
    SUB = _text_layer("G R A P H   C O L O R I N G", FONT_EN, 12, DIMTEXT)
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


def mix(a, b, f):
    f = max(0.0, min(1.0, f))
    return tuple(int(a[i] * (1 - f) + b[i] * f) for i in range(3))


def node_label(v):
    return "c" if v == CENTER else "v%d" % v


def state_at(t):
    """物理时间到视频时间的唯一映射：逐顶点着色。返回 (已着色字典, 当前顶点, 当前步骤序号, 进度f)。"""
    colored = {}
    cur, cur_k, f = None, -1, 0.0
    for k, v in enumerate(ORDER):
        ts = T_START + k * T_STEP
        if t >= ts:
            colored[v] = ASSIGN[v]
            if t < ts + T_STEP:
                cur, cur_k = v, k
                f = (t - ts) / min(T_STEP, 1.1)
            elif k == N - 1 and t < ts + T_STEP + 2.0:
                cur, cur_k, f = v, k, 1.0
    return colored, cur, cur_k, f


# ---------------------------------------------------------------------------
# 左栏：图结构 —— 轮图 W5，按贪心顺序逐点着色
# ---------------------------------------------------------------------------
def left_panel(im, d, box, t):
    x0, y0, x1, y1 = box
    panel_base(d, box, "① 图：轮图 W5，相邻顶点异色")

    cx, cy = x0 + 256, y0 + 350
    R = 178.0

    def M(v):
        if v == CENTER:
            return (cx, cy)
        ang = -math.pi / 2 + (v - 1) * 2 * math.pi / 5
        return (cx + R * math.cos(ang), cy + R * math.sin(ang))

    POS = {v: M(v) for v in range(N)}

    colored, cur, cur_k, f = state_at(t)

    # 边：先画所有边，辐条暗、外围环略亮；与当前顶点相关的边高亮
    for (u, v) in EDGES:
        p, q = POS[u], POS[v]
        if cur is not None and (u == cur or v == cur):
            ec, ew = (120, 128, 140), 3
        elif u == CENTER or v == CENTER:
            ec, ew = (56, 60, 68), 2
        else:
            ec, ew = (74, 80, 90), 2
        d.line([p, q], fill=ec, width=ew)

    # 顶点：未着色 = 灰；已着色 = 贪心色；当前顶点白色描边 + 外圈脉冲
    for k, v in enumerate(ORDER):
        ts = T_START + k * T_STEP
        pf = max(0.0, min(1.0, (t - ts) / 0.9)) if t >= ts else 0.0
        px, py = POS[v]
        if v in colored:
            col = mix(GREY_NODE, PALETTE[colored[v]], pf)
        else:
            col = GREY_NODE
        r = 24
        # 当前顶点：外圈虚线脉冲
        if v == cur:
            pr = 34 + 4 * math.sin(2 * math.pi * 1.2 * t)
            d.ellipse((px - pr, py - pr, px + pr, py + pr),
                      outline=WHITE, width=1)
        d.ellipse((px - r, py - r, px + r, py + r), fill=col,
                  outline=WHITE if v == cur else (104, 110, 120),
                  width=3 if v == cur else 2)
        en_text(im, d, node_label(v), (px, py), 17, WHITE, anchor="mm", bold=True)

    # 当前顶点的“禁止色”提示：邻接点已用色集合 → 高亮左栏顶部小图例
    if cur is not None:
        forb = sorted({colored[u] for u in ADJ[cur] if u in colored})
    else:
        forb = []

    # 色卡图例（底部）
    ly = y0 + 622
    d.line([(x0 + 18, ly - 14), (x1 - 18, ly - 14)], fill=GRID, width=1)
    cn_text(im, d, "颜色（色号从小到大）", (x0 + 20, ly), 16, DIMTEXT, anchor="lm")
    card_y = ly + 34
    card_w, gap = 96, 12
    for i, col in enumerate(PALETTE):
        bx = x0 + 20 + i * (card_w + gap)
        d.rounded_rectangle((bx, card_y, bx + card_w, card_y + 44), radius=7,
                            fill=col, outline=WHITE if i in forb else (70, 75, 82),
                            width=4 if i in forb else 1)
        cn_text(im, d, "色%d %s" % (i + 1, COLOR_NAMES[i]),
                (bx + card_w / 2, card_y + 22), 17, (18, 20, 23), anchor="mm")

    # 当前说明
    ny = card_y + 76
    if cur is not None:
        forbid_txt = "、".join("色%d" % (c + 1) for c in forb) if forb else "无"
        cn_text(im, d, "正在给 %s 着色：邻居已用 {%s}" % (node_label(cur), forbid_txt),
                (x0 + 20, ny), 18, WHITE, anchor="lm")
        cn_text(im, d, "→ 取最小的可用色：色%d" % (colored[cur] + 1),
                (x0 + 20, ny + 32), 18, PALETTE[colored[cur]], anchor="lm")
    else:
        cn_text(im, d, " Welsh–Powell：按度降序 0 → 5 逐点着色",
                (x0 + 20, ny), 18, TEXT, anchor="lm")

    # 结论行
    cy2 = y0 + 856
    d.line([(x0 + 18, cy2 - 14), (x1 - 18, cy2 - 14)], fill=GRID, width=1)
    cn_text(im, d, "五边形 C5 是奇圈：至少 3 色", (x0 + 20, cy2 + 6), 18, GOLD, anchor="lm")
    cn_text(im, d, "中心与 5 点全相邻：再需第 4 色", (x0 + 20, cy2 + 40), 18, VIOLET, anchor="lm")


# ---------------------------------------------------------------------------
# 右栏：解析 —— 邻接矩阵 / 贪心步骤表 / 色数读数游标
# ---------------------------------------------------------------------------
def draw_adj_matrix(im, d, box, colored, cur):
    """邻接矩阵 6×6：行列表头着顶点色，1 单元高亮，当前顶点行列游标。"""
    mx0, my0, mx1, my1 = box
    cell = 44
    lab = 30
    gx = mx0 + lab + 12
    gy = my0 + lab + 14
    # 列标签
    for c in range(N):
        col = PALETTE[colored[c]] if c in colored else GREY_NODE
        en_text(im, d, node_label(c), (gx + c * cell + cell / 2, my0 + 12), 15,
                col, anchor="mm", bold=True)
    # 行标签
    for r in range(N):
        col = PALETTE[colored[r]] if r in colored else GREY_NODE
        en_text(im, d, node_label(r), (mx0 + lab / 2, gy + r * cell + cell / 2), 15,
                col, anchor="mm", bold=True)
    # 当前行/列底色游标
    if cur is not None:
        d.rectangle((gx + cur * cell, gy - 2, gx + (cur + 1) * cell, gy + N * cell),
                    fill=(30, 34, 40))
        d.rectangle((gx - 2, gy + cur * cell, gx + N * cell, gy + (cur + 1) * cell),
                    fill=(30, 34, 40))
    # 网格与 1 值
    for r in range(N):
        for c in range(N):
            ax = gx + c * cell
            ay = gy + r * cell
            d.rectangle((ax, ay, ax + cell - 2, ay + cell - 2),
                        fill=(26, 29, 34), outline=GRID, width=1)
            if r == c:
                d.line([(ax + 8, ay + 8), (ax + cell - 10, ay + cell - 10)],
                       fill=(90, 96, 104), width=1)
            elif (r, c) in EDGES or (c, r) in EDGES:
                hot = (cur is not None and (r == cur or c == cur))
                d.ellipse((ax + cell / 2 - 5, ay + cell / 2 - 5,
                           ax + cell / 2 + 5, ay + cell / 2 + 5),
                          fill=CYAN if not hot else GOLD)
    cn_text(im, d, "邻接矩阵 A：金色点 = 该行顶点不能与列顶点同色",
            (mx0 + 4, gy + N * cell + 16), 16, DIMTEXT, anchor="lm")


def right_panel(im, d, box, t):
    x0, y0, x1, y1 = box
    panel_base(d, box, "② 解析：矩阵 · 步骤 · 色数")

    colored, cur, cur_k, f = state_at(t)

    # --- 1) 邻接矩阵 ---
    cn_text(im, d, "邻接矩阵 A（行列表头随着色变色）", (x0 + 22, y0 + 74), 17, TEXT, anchor="lm")
    draw_adj_matrix(im, d, (x0 + 22, y0 + 100, x1 - 22, y0 + 400), colored, cur)

    # --- 2) 贪心步骤表 ---
    ty = y0 + 452
    d.line([(x0 + 18, ty - 16), (x1 - 18, ty - 16)], fill=GRID, width=1)
    cn_text(im, d, "Welsh–Powell 贪心步骤（按度降序）", (x0 + 22, ty), 17, TEXT, anchor="lm")
    hdr_y = ty + 34
    for col, txt in ((x0 + 26, "顶点"), (x0 + 130, "邻居已用色"), (x0 + 330, "分配")):
        cn_text(im, d, txt, (col, hdr_y), 15, DIMTEXT, anchor="lm")

    row0 = hdr_y + 26
    rowh = 30
    for k, (v, forb, c) in enumerate(STEPS):
        ry = row0 + k * rowh
        done = v in colored
        if v == cur:
            d.rounded_rectangle((x0 + 18, ry - 3, x1 - 18, ry + rowh - 5),
                                radius=5, fill=(34, 38, 44))
            d.polygon([(x0 + 24, ry + 10), (x0 + 34, ry + 5), (x0 + 34, ry + 15)], fill=WHITE)
        vcol = PALETTE[ASSIGN[v]] if done else GREY_NODE
        en_text(im, d, "%s(度%d)" % (node_label(v), DEG[v]), (x0 + 48, ry + 12), 16,
                vcol, anchor="lm", bold=True)
        forb_txt = "{" + ",".join("色%d" % (x + 1) for x in forb) + "}" if forb else "{—}"
        cn_text(im, d, forb_txt, (x0 + 150, ry + 12), 16,
                TEXT if done else DIMTEXT, anchor="lm")
        if done:
            d.rounded_rectangle((x0 + 330, ry + 1, x0 + 380, ry + 25), radius=5,
                                fill=PALETTE[c])
            cn_text(im, d, "色%d" % (c + 1), (x0 + 355, ry + 13), 15,
                    (18, 20, 23), anchor="mm")
        else:
            cn_text(im, d, "…", (x0 + 355, ry + 13), 18, DIMTEXT, anchor="mm")

    # --- 3) 色数读数游标 ---
    ry0 = row0 + N * rowh + 18
    d.line([(x0 + 18, ry0 - 6), (x1 - 18, ry0 - 6)], fill=GRID, width=1)
    used = len(set(colored.values())) if colored else 0
    cn_text(im, d, "已用颜色数 k", (x0 + 24, ry0 + 12), 18, TEXT, anchor="lm")
    d.rounded_rectangle((x0 + 24, ry0 + 44, x1 - 24, ry0 + 108), radius=8,
                        fill=(28, 31, 36), outline=GRID, width=1)
    en_text(im, d, "k = %d" % used, (x0 + 50, ry0 + 76), 34,
            PALETTE[min(used - 1, 3)] if used else DIMTEXT, anchor="lm", bold=True)
    # 游标：k 进度条（0..4）
    bar_x0, bar_x1 = x0 + 200, x1 - 50
    d.line([(bar_x0, ry0 + 76), (bar_x1, ry0 + 76)], fill=GRID, width=4)
    for i in range(4):
        bx = bar_x0 + (bar_x1 - bar_x0) * (i + 1) / 4
        d.ellipse((bx - 4, ry0 + 72, bx + 4, ry0 + 80), fill=PALETTE[i])
    if used > 0:
        hx = bar_x0 + (bar_x1 - bar_x0) * used / 4
        d.polygon([(hx, ry0 + 60), (hx - 8, ry0 + 50), (hx + 8, ry0 + 50)], fill=WHITE)

    # 结论
    cz = ry0 + 132
    d.line([(x0 + 18, cz - 10), (x1 - 18, cz - 10)], fill=GRID, width=1)
    cn_text(im, d, "奇圈 C5 则 χ ≥ 3；中心占第 4 色 则 χ = 4",
            (x0 + 24, cz + 6), 18, WHITE, anchor="lm")
    cn_text(im, d, "贪心给出上界 4，奇圈给出下界 3 —— 相互收紧",
            (x0 + 24, cz + 40), 16, DIMTEXT, anchor="lm")
    cn_text(im, d, "若把中心去掉：C5 只需 3 色",
            (x0 + 24, cz + 62), 16, GOLD, anchor="lm")


CAPTIONS = [
    "图着色：给每个顶点涂一种颜色，要求由边相连的顶点颜色不同；色数 χ(G) 是所需的最少颜色数。",
    "轮图 W5：外围五边形 C5 是奇圈，至少 3 色；中心的顶点与五个外围都相邻，只能再取第 4 色。",
    "按度降序贪心着色：邻接矩阵的高亮点告诉你哪些颜色被邻居占用，取最小可用色，最终恰好用 4 色。",
]


def render_frame(data, idx):
    t = idx / FPS
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.4)
    paste_faded(im, TITLE, W // 2, 78, fade)
    paste_faded(im, SUB, W // 2, 124, fade)
    w, h = WATER.size
    paste_faded(im, WATER, W - 20 - w // 2, 78, fade)

    # 固定公式链
    fy = 150
    d.line([(20, fy + 66), (W - 20, fy + 66)], fill=GRID, width=1)
    paste_fit(im, formula_img("proper"), (24, fy + 6), 320, 52)
    paste_fit(im, formula_img("chromatic"), (360, fy + 6), 470, 52)
    paste_fit(im, formula_img("wheel"), (850, fy + 6), 190, 52)
    cn_text(im, d, "固定公式链 · 只动顶点颜色 / 矩阵高亮 / 色数读数",
            (W // 2, fy + 80), 15, DIMTEXT, anchor="mt")

    MARGIN, GUTTER = 20, 16
    pw = (W - 2 * MARGIN - GUTTER) // 2
    left = (MARGIN, 246, MARGIN + pw, 1180)
    right = (MARGIN + pw + GUTTER, 246, W - MARGIN, 1180)
    left_panel(im, d, left, t)
    right_panel(im, d, right, t)

    top = 1194
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((MARGIN, top + 14, W - MARGIN, top + 16), fill=(48, 52, 58))
    d.rectangle((MARGIN, top + 14, MARGIN + int((W - 2 * MARGIN) * idx / NFRAMES), top + 16),
                fill=CYAN)
    seg = DURATION / len(CAPTIONS)
    ci = min(int(t / seg), len(CAPTIONS) - 1)
    cn_text(im, d, CAPTIONS[ci], (W // 2, top + 34), 22, WHITE, anchor="mt")
    en_text(im, d, "GRAPH STRUCTURE  <->  ADJACENCY MATRIX & CHROMATIC NUMBER",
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
    out = os.path.join(HERE, "graph_coloring_silent.mp4")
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
