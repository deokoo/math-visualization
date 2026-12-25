#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""树与生成树 (Trees & Spanning Trees) —— 风格 A 经典单主题公式链

1080x1350 / 30fps / 22s = 660 frames. 自包含：numpy + PIL + matplotlib mathtext PNG。

G=(V,E)：6 个顶点 A..F、9 条带权边。固定 5 行公式链全程不动，只切换高亮：
  f1 树的定义与边数     T connected, acyclic <=> |E| = n-1
  f2 唯一路径           forall u,v in V: exists! path_T(u,v)
  f3 生成树             T subseteq G, V(T)=V(G), |E(T)|=n-1
  f4 最小生成树         w(T*) <= w(T), forall T subseteq G
  f5 矩阵树 / Cayley    tau(G)=det L^(i), tau(K_n)=n^(n-2)

主区：带权连通图 -> 树的唯一路径 -> 加边成环 -> Kruskal 最小生成树 -> 拉普拉斯余子式 -> K6 与 Cayley。
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import matplotlib as _mpl
_mpl.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import precheck as P

W, H = 1080, 1350
FPS = 30
DURATION = 22.0
NFRAMES = int(FPS * DURATION)

HERE = os.path.dirname(os.path.abspath(__file__))
FORM = os.path.join(HERE, "formulas")
os.makedirs(FORM, exist_ok=True)

# ---------------- 颜色 ----------------
BG = (16, 17, 19)
PANEL = (22, 24, 28)
GRID = (48, 52, 58)
TEXT = (214, 219, 226)
DIMTEXT = (126, 132, 141)
CYAN = (80, 214, 224)
RED = (232, 96, 92)
GOLD = (240, 186, 84)
VIOLET = (172, 138, 226)
GREEN = (126, 214, 150)
AMBER = (218, 148, 62)
WHITE = (238, 240, 243)
DIM_EDGE = (60, 65, 73)
NODE_FILL = (24, 27, 32)

_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# ---------------- 固定公式链 ----------------
FORMULAS = {
    "f1": r"$T:\ \mathrm{connected},\ \mathrm{acyclic}\ \Longleftrightarrow\ |E|=n-1$",
    "f2": r"$\forall u,v\in V:\ \exists!\,\mathrm{path}_T(u,v)$",
    "f3": r"$T\subseteq G,\ V(T)=V(G),\ |E(T)|=n-1$",
    "f4": r"$w(T^{*})\leq w(T),\qquad \forall T\subseteq G$",
    "f5": r"$\tau(G)=\det L^{(i)},\quad \tau(K_n)=n^{n-2}$",
}
FORMULA_KEYS = ["f1", "f2", "f3", "f4", "f5"]
FORMULA_CN = ["树的定义", "唯一路径", "生成树", "最小生成树", "矩阵树 / Cayley"]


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


# ---------------- 文本工具 ----------------
def cn_text(d, text, xy, size, fill, anchor=None, bold=False):
    path = "C:/Windows/Fonts/msyhbd.ttc" if (bold and os.path.exists("C:/Windows/Fonts/msyhbd.ttc")) else FONT_CN
    d.text(xy, text, font=ImageFont.truetype(path, size), fill=fill, anchor=anchor)


def en_text(d, text, xy, size, fill, anchor=None, bold=False):
    d.text(xy, text, font=ImageFont.truetype(FONT_EN_B if bold else FONT_EN, size),
           fill=fill, anchor=anchor)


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
    TITLE = _text_layer("树与生成树", FONT_CN, 46, WHITE)
    SUB = _text_layer("T R E E S   &   S P A N N I N G   T R E E S", FONT_EN, 15, CYAN)
    WATER = _text_layer("AIMaker-Lab", FONT_EN, 16, DIMTEXT)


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


def blend(c1, c2, a):
    a = min(1.0, max(0.0, a))
    return tuple(int(c1[i] * (1 - a) + c2[i] * a) for i in range(3))


def reveal_count(t, t0, t1, total):
    if t <= t0:
        return 0
    if t >= t1:
        return total
    return min(total, int((t - t0) / (t1 - t0) * total))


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
    im.paste(img, (int(x), int(y)), img)
    return w, h


# ---------------- 阶段（phase_at 必须按结束时间 p[2] 判定） ----------------
PHASES = [
    ("intro",     0.0,  2.8,  "一个连通图 G：6 个顶点、9 条带权边。生成树就是撑起全图的「骨架」。",
     "CONNECTED GRAPH · WEIGHTED EDGES"),
    ("tree",      2.8,  7.2,  "树 = 连通且无环，等价于 |E|=n-1=5；任两点恰有一条唯一路径，A 到 F 只能走 A-D-E-F。",
     "TREE = CONNECTED + ACYCLIC · UNIQUE PATH"),
    ("cycle",     7.2, 11.2,  "给树加回任意一条非树边，就恰好生成一个环：补上 C-F 得到 6 环 C-B-A-D-E-F-C；独立环数 m-n+1=4。",
     "TREE + ONE EDGE = EXACTLY ONE CYCLE"),
    ("kruskal",  11.2, 15.8,  "Kruskal 按权重从小到大选边，只要不形成环就加入：5 条青边构成最小生成树，总权重 12。",
     "KRUSKAL GREEDY · MINIMUM SPANNING TREE"),
    ("kirchhoff",15.8, 19.2,  "拉普拉斯矩阵 L=D-A 删去任意一行一列，其余子式 det L^(i)=55，正是 G 的生成树总数。",
     "MATRIX-TREE THEOREM · LAPLACIAN COFACTOR"),
    ("cayley",   19.2, 22.0,  "完全图 K6 有 6^4=1296 棵生成树（Cayley 公式），而稀疏的 G 只有 55 棵；n 点树永远恰好 n-1 条边。",
     "CAYLEY FORMULA · SKELETON OF A GRAPH"),
]
PHASE_INFO = {p[0]: p for p in PHASES}


def phase_at(t):
    for p in PHASES:
        if t < p[2]:
            return p[0]
    return PHASES[-1][0]


def phase_start_end(key):
    for p in PHASES:
        if p[0] == key:
            return p[1], p[2]
    return 0.0, DURATION


def formula_highlight(t, phase):
    if phase == "intro":
        return 2
    if phase == "tree":
        return 0 if t < 5.0 else 1
    if phase == "cycle":
        return 0
    if phase == "kruskal":
        return 3
    return 4


# ---------------- 主图绘制 ----------------
NODE_R = 21
TREE_EDGES = P.kruskal()[0]          # 5 条 MST 边
TREE_SET = {P.ekey(u, v) for u, v, _ in TREE_EDGES}
NON_TREE_EDGES = [e for e in P.EDGES if P.ekey(e[0], e[1]) not in TREE_SET]
ACCEPTED, REJECTED, MST_W = P.kruskal()
SORTED = P.SORTED_EDGES


def draw_edge(d, u, v, color, width=3, dashed=False, dash_len=11):
    x1, y1 = P.POS[u]
    x2, y2 = P.POS[v]
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    sx, sy = x1 + ux * (NODE_R + 2), y1 + uy * (NODE_R + 2)
    ex, ey = x2 - ux * (NODE_R + 2), y2 - uy * (NODE_R + 2)
    if not dashed:
        d.line([(sx, sy), (ex, ey)], fill=color, width=width)
    else:
        dist = math.hypot(ex - sx, ey - sy)
        n = int(dist / (dash_len * 1.65))
        for i in range(n + 1):
            a = i * dist / max(1, n)
            b = min(dist, a + dash_len)
            if a >= dist:
                break
            d.line([(sx + ux * a, sy + uy * a), (sx + ux * b, sy + uy * b)],
                   fill=color, width=width)


def draw_weight(d, u, v, w, color, bg=PANEL, bold=False):
    x1, y1 = P.POS[u]
    x2, y2 = P.POS[v]
    ox, oy = P.LABEL_OFF[(u, v)]
    cx, cy = (x1 + x2) / 2 + ox, (y1 + y2) / 2 + oy
    d.rounded_rectangle((cx - 15, cy - 13, cx + 15, cy + 13), radius=5,
                        fill=bg, outline=color, width=1)
    en_text(d, str(w), (cx, cy), 15, color, anchor="mm", bold=bold)


def draw_nodes(d, hi_nodes=None, gold_nodes=None):
    hi_nodes = hi_nodes or set()
    gold_nodes = gold_nodes or set()
    for v, (x, y) in P.POS.items():
        col = GOLD if v in gold_nodes else (CYAN if v in hi_nodes else (110, 118, 128))
        rr = NODE_R + (3 if (v in hi_nodes or v in gold_nodes) else 0)
        d.ellipse((x - rr - 3, y - rr - 3, x + rr + 3, y + rr + 3),
                  outline=blend(BG, col, 0.35), width=2)
        d.ellipse((x - rr, y - rr, x + rr, y + rr),
                  fill=NODE_FILL, outline=col, width=3)
        en_text(d, v, (x, y), 20, WHITE, anchor="mm", bold=True)


def draw_cut_mark(d, u, v):
    """在树边中点画一道红色截断斜杠，表示删边即断开。"""
    x1, y1 = P.POS[u]; x2, y2 = P.POS[v]
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    d.line([(cx - 11, cy - 14), (cx + 11, cy + 14)], fill=RED, width=4)
    d.line([(cx - 11, cy + 14), (cx + 11, cy - 14)], fill=RED, width=4)


def draw_traveler(d, path_nodes, prog, color=GOLD):
    """沿节点路径运动的发光圆点 + 拖尾。"""
    if len(path_nodes) < 2 or prog <= 0:
        return
    pts = [P.POS[v] for v in path_nodes]
    segs = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
            for i in range(len(pts) - 1)]
    total = sum(segs)
    target = min(1.0, prog) * total
    acc = 0.0
    for i, L in enumerate(segs):
        if target <= acc + L or i == len(segs) - 1:
            s = min(1.0, max(0.0, (target - acc) / L))
            x = pts[i][0] * (1 - s) + pts[i + 1][0] * s
            y = pts[i][1] * (1 - s) + pts[i + 1][1] * s
            for k in range(6, 0, -1):
                r = k * 2.1
                d.ellipse((x - r, y - r, x + r, y + r),
                          fill=blend(BG, color, 0.05 + (7 - k) * 0.025))
            d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=color, outline=WHITE, width=1)
            return
        acc += L


def main_graph(im, d, t, phase):
    start, end = phase_start_end(phase)
    prog = max(0.0, min(1.0, (t - start) / (end - start)))

    # 背景微网格（中灰，清晰但不抢戏）
    for gx in range(80, 1040, 60):
        d.line([(gx, 172), (gx, 632)], fill=(25, 27, 31), width=1)
    for gy in range(190, 640, 60):
        d.line([(40, gy), (1040, gy)], fill=(25, 27, 31), width=1)
    d.rounded_rectangle((40, 170, 1040, 640), radius=10, fill=None, outline=GRID, width=1)

    if phase == "intro":
        k = reveal_count(t, 0.35, 2.35, len(P.EDGES))
        for u, v, w in P.EDGES[:k]:
            draw_edge(d, u, v, (106, 116, 128), 3)
            draw_weight(d, u, v, w, TEXT)
        draw_nodes(d, hi_nodes=set(P.POS.keys()))
        return

    if phase == "tree":
        k = reveal_count(t, 3.0, 4.6, 5)
        for u, v, w in P.EDGES:
            key = P.ekey(u, v)
            is_tree_edge = key in TREE_SET
            order = [e for e in TREE_EDGES].index((u, v, w)) if is_tree_edge else 99
            if is_tree_edge and order < k:
                draw_edge(d, u, v, CYAN, 6)
                draw_weight(d, u, v, w, CYAN, bold=True)
            else:
                draw_edge(d, u, v, DIM_EDGE, 2, dashed=True)
                draw_weight(d, u, v, w, (88, 94, 102))
        # 唯一路径 A-D-E-F
        path = P.unique_path(TREE_EDGES, "A", "F")
        pset = {P.ekey(path[i], path[i + 1]) for i in range(len(path) - 1)}
        if t >= 5.0:
            for u, v, w in TREE_EDGES:
                if P.ekey(u, v) in pset:
                    draw_edge(d, u, v, GOLD, 7)
                    draw_weight(d, u, v, w, GOLD, bold=True)
            draw_traveler(d, path, (t - 5.0) / 2.0, GOLD)
            draw_nodes(d, hi_nodes=set(path), gold_nodes=set(path))
        else:
            draw_nodes(d, hi_nodes=set(P.POS.keys()))
        if t >= 6.55:
            draw_cut_mark(d, "A", "D")
        return

    if phase == "cycle":
        for u, v, w in TREE_EDGES:
            draw_edge(d, u, v, CYAN, 5)
            draw_weight(d, u, v, w, CYAN)
        for u, v, w in NON_TREE_EDGES:
            if (u, v, w) == ("C", "F", 5):
                a = smooth((t - 7.4) / 1.0)
                col = blend(DIM_EDGE, RED, a)
                draw_edge(d, u, v, col, 6 if a > 0.5 else 3, dashed=(a < 0.6))
                draw_weight(d, u, v, w, col, bold=True)
            else:
                draw_edge(d, u, v, DIM_EDGE, 2, dashed=True)
                draw_weight(d, u, v, w, (80, 86, 94))
        if t >= 8.4:
            cyc = P.find_cycle(TREE_EDGES + [("C", "F", 5)])
            cyc_closed = cyc + [cyc[0]]
            cset = {P.ekey(cyc_closed[i], cyc_closed[i + 1]) for i in range(len(cyc_closed) - 1)}
            for u, v, w in TREE_EDGES:
                if P.ekey(u, v) in cset:
                    draw_edge(d, u, v, GOLD, 7)
                    draw_weight(d, u, v, w, GOLD, bold=True)
            draw_edge(d, "C", "F", RED, 7)
            draw_weight(d, "C", "F", 5, RED, bold=True)
            draw_traveler(d, cyc_closed, (t - 8.4) / 2.5, GOLD)
            draw_nodes(d, hi_nodes=set(cyc), gold_nodes=set(cyc))
        else:
            draw_nodes(d, hi_nodes=set(P.POS.keys()))
        return

    if phase == "kruskal":
        # 9 条边按权重逐渐处理，每条约 0.46s
        k = reveal_count(t, 11.4, 15.55, len(SORTED))
        acc_set = set()
        for u, v, w in SORTED:
            key = P.ekey(u, v)
            if key in acc_set:
                continue
            par = {x: x for x in P.V}

            def find(x):
                while par[x] != x:
                    x = par[x]
                return x

            idx = [e for e in SORTED].index((u, v, w))
            if idx >= k:
                draw_edge(d, u, v, DIM_EDGE, 2, dashed=True)
                draw_weight(d, u, v, w, (80, 86, 94))
                continue
            a, b = find(u), find(v)
            if a != b:
                par[a] = b
                acc_set.add(key)
                draw_edge(d, u, v, CYAN, 6)
                draw_weight(d, u, v, w, CYAN, bold=True)
            else:
                draw_edge(d, u, v, RED, 4, dashed=True)
                draw_weight(d, u, v, w, RED)
        draw_nodes(d, hi_nodes=set(P.POS.keys()))
        return

    # kirchhoff / cayley：稳定显示 MST 骨架
    for u, v, w in P.EDGES:
        key = P.ekey(u, v)
        if key in TREE_SET:
            draw_edge(d, u, v, CYAN, 6)
            draw_weight(d, u, v, w, CYAN, bold=True)
        else:
            draw_edge(d, u, v, (62, 66, 74), 2, dashed=True)
            draw_weight(d, u, v, w, (88, 94, 102))
    if phase == "kirchhoff":
        draw_nodes(d, hi_nodes=set(P.V) - {"F"}, gold_nodes={"F"})
        # 删去 F 行列的视觉提示：F 节点画琥珀叉（在节点之上）
        x, y = P.POS["F"]
        d.line([(x - 11, y - 11), (x + 11, y + 11)], fill=AMBER, width=3)
        d.line([(x - 11, y + 11), (x + 11, y - 11)], fill=AMBER, width=3)
    else:
        draw_nodes(d, hi_nodes=set(P.V))
    return


# ---------------- 左下：拉普拉斯矩阵 ----------------
def laplacian_panel(im, d, t, phase):
    x0, y0, x1, y1 = 40, 652, 424, 924
    d.rounded_rectangle((x0, y0, x1, y1), radius=10, fill=PANEL, outline=GRID, width=1)
    d.line([(x0 + 10, y0 + 38), (x1 - 10, y0 + 38)], fill=GRID, width=1)
    cn_text(d, "拉普拉斯矩阵 L = D - A", (x0 + 14, y0 + 19), 17, WHITE, anchor="lm")

    L = P.laplacian()
    cell, gap = 29, 3
    ox = x0 + 74
    oy = y0 + 54
    active = phase in ("kirchhoff", "cayley")
    for j, v in enumerate(P.V):
        en_text(d, v, (ox + j * (cell + gap) + cell // 2, oy - 11), 12,
                CYAN if active else DIMTEXT, anchor="mm", bold=True)
    for i, v in enumerate(P.V):
        en_text(d, v, (ox - 14, oy + i * (cell + gap) + cell // 2), 12,
                CYAN if active else DIMTEXT, anchor="mm", bold=True)
    for i in range(P.N):
        for j in range(P.N):
            x = ox + j * (cell + gap)
            y = oy + i * (cell + gap)
            val = int(L[i, j])
            delete_f = (i == 5 or j == 5)
            if active and delete_f:
                bg = (26, 24, 24)
                col = (96, 82, 72)
                border = (60, 52, 46)
            else:
                bg = (28, 31, 36) if active else (24, 26, 30)
                col = (CYAN if val > 0 else (RED if val < 0 else DIMTEXT)) if active else (120, 126, 134)
                border = (58, 62, 70) if active else (40, 44, 50)
            d.rounded_rectangle((x, y, x + cell, y + cell), radius=4,
                                fill=bg, outline=border, width=1)
            en_text(d, str(val), (x + cell // 2, y + cell // 2 - 1), 13, col,
                    anchor="mm", bold=(active and val > 0))
    if phase == "kirchhoff":
        # 琥珀框圈出 5x5 主余子式（删 F 行列）
        d.rectangle((ox - 3, oy - 3, ox + 5 * (cell + gap) - gap + 3,
                     oy + 5 * (cell + gap) - gap + 3), outline=AMBER, width=2)
        cn_text(d, "删去 F 行列 → 5x5 余子式", (x0 + 14, y1 - 18), 14, AMBER, anchor="lm")
    elif phase == "cayley":
        cn_text(d, "det L^(i) = 55  =  tau(G)", (x0 + 14, y1 - 18), 14, GOLD, anchor="lm")
    else:
        cn_text(d, "对角 = 度数；相邻 = -1；行和 = 0", (x0 + 14, y1 - 18), 13, DIMTEXT, anchor="lm")


# ---------------- 右下：阶段信息卡 ----------------
def _badge(d, x, y, label, col, w=140):
    d.rounded_rectangle((x, y, x + w, y + 30), radius=6,
                        fill=blend(BG, col, 0.14), outline=col, width=1)
    cn_text(d, label, (x + w // 2, y + 15), 15, col, anchor="mm")


def info_panel(im, d, t, phase):
    x0, y0, x1, y1 = 442, 652, 1040, 924
    start, end = phase_start_end(phase)
    prog = max(0.0, min(1.0, (t - start) / (end - start)))
    d.rounded_rectangle((x0, y0, x1, y1), radius=10, fill=PANEL, outline=GRID, width=1)
    d.line([(x0 + 10, y0 + 38), (x1 - 10, y0 + 38)], fill=GRID, width=1)

    if phase == "intro":
        cn_text(d, "G = (V, E)  ·  带权连通图", (x0 + 16, y0 + 19), 17, WHITE, anchor="lm")
        en_text(d, "n = |V| = 6", (x0 + 26, y0 + 66), 22, CYAN, bold=True)
        en_text(d, "m = |E| = 9", (x0 + 250, y0 + 66), 22, GOLD, bold=True)
        _badge(d, x0 + 450, y0 + 52, "连通 connected", GREEN, 130)
        cn_text(d, "生成树 T：取 G 的部分边，", (x0 + 26, y0 + 116), 18, TEXT, anchor="lm")
        cn_text(d, "保留全部 n 个顶点，且 T 本身是一棵树。", (x0 + 26, y0 + 148), 18, TEXT, anchor="lm")
        cn_text(d, "树边画青色；非树边画暗灰虚线；边上数字是权重。", (x0 + 26, y0 + 188), 16, DIMTEXT, anchor="lm")
        cn_text(d, "问题：怎样用最少的边撑起全图？有多少种撑法？", (x0 + 26, y0 + 224), 16, AMBER, anchor="lm")
        return

    if phase == "tree":
        cn_text(d, "树的等价刻画  ·  T 是 G 的一棵生成树", (x0 + 16, y0 + 19), 17, WHITE, anchor="lm")
        _badge(d, x0 + 20, y0 + 54, "|E(T)| = 5 = n-1", CYAN, 178)
        _badge(d, x0 + 210, y0 + 54, "连通", GREEN, 96)
        _badge(d, x0 + 318, y0 + 54, "无环", GREEN, 96)
        cn_text(d, "删去 T 中任意一条边，图立刻断开（最小连通）", (x0 + 22, y0 + 108), 16, TEXT, anchor="lm")
        cn_text(d, "T 中 A 到 F 的唯一路径：", (x0 + 22, y0 + 144), 17, GOLD, anchor="lm")
        en_text(d, "A  -  D  -  E  -  F", (x0 + 280, y0 + 144), 20, GOLD, bold=True)
        cn_text(d, "A-D-E-F 是唯一通路，绕不出第二条路", (x0 + 22, y0 + 180), 15, DIMTEXT, anchor="lm")
        if t >= 6.55:
            cn_text(d, "红色叉号：去掉 A-D 后 A、B、C 与 D、E、F 分家", (x0 + 22, y0 + 220), 16, RED, anchor="lm")
        else:
            cn_text(d, "5 条边恰好把 6 个顶点连成一体，一条不多一条不少", (x0 + 22, y0 + 220), 15, DIMTEXT, anchor="lm")
        return

    if phase == "cycle":
        cn_text(d, "树 + 一条非树边 = 恰好一个环", (x0 + 16, y0 + 19), 17, WHITE, anchor="lm")
        _badge(d, x0 + 20, y0 + 54, "补边 C-F (w=5)", RED, 168)
        _badge(d, x0 + 200, y0 + 54, "环长 = 6", GOLD, 118)
        _badge(d, x0 + 330, y0 + 54, "m-n+1 = 4", VIOLET, 132)
        cn_text(d, "唯一回路（金色）：", (x0 + 22, y0 + 112), 17, GOLD, anchor="lm")
        en_text(d, "C - B - A - D - E - F - C", (x0 + 22, y0 + 144), 20, GOLD, bold=True)
        cn_text(d, "环上删任一边又退回一棵树；", (x0 + 22, y0 + 182), 16, TEXT, anchor="lm")
        cn_text(d, "树是「极大无环」：再加任何一条边必成环。", (x0 + 22, y0 + 214), 16, TEXT, anchor="lm")
        return

    if phase == "kruskal":
        cn_text(d, "Kruskal 贪心 · 按权重升序（共 9 条边）", (x0 + 16, y0 + 19), 17, WHITE, anchor="lm")
        k = reveal_count(t, 11.4, 15.55, len(SORTED))
        acc_w = 0
        par = {x: x for x in P.V}

        def find(x):
            while par[x] != x:
                x = par[x]
            return x

        decisions = []
        for e in SORTED:
            u, v, w = e
            a, b = find(u), find(v)
            ok = a != b
            if ok:
                par[a] = b
                acc_w += w
            decisions.append((e, ok, acc_w))

        # 两列紧凑清单：每列 4~5 行
        for i, (e, ok, cw) in enumerate(decisions):
            col_i = 0 if i < 5 else 1
            row_i = i if i < 5 else i - 5
            ex = x0 + 18 + col_i * 290
            ey = y0 + 54 + row_i * 34
            shown = i < k
            if not shown:
                col = (86, 92, 100)
                en_text(d, "%s-%s  %d" % (e[0], e[1], e[2]), (ex, ey), 15, col)
                continue
            mark = "+" if ok else "x"
            col = CYAN if ok else RED
            d.rounded_rectangle((ex - 6, ey - 4, ex + 252, ey + 24), radius=4,
                                fill=blend(BG, col, 0.10 if ok else 0.08))
            en_text(d, "%s %s-%s  w=%-2d" % (mark, e[0], e[1], e[2]), (ex, ey), 15, col, bold=ok)
            if ok:
                cn_text(d, "加入  累计 " + str(cw), (ex + 142, ey + 1), 13, TEXT, anchor="lm")
            else:
                cn_text(d, "成环  跳过", (ex + 142, ey + 1), 13, RED, anchor="lm")
        d.line([(x0 + 16, y1 - 46), (x1 - 16, y1 - 46)], fill=GRID, width=1)
        cn_text(d, "最小生成树权重  w(T*) = ", (x0 + 20, y1 - 23), 17, WHITE, anchor="lm")
        en_text(d, "%d" % (decisions[min(k, 9) - 1][2] if k > 0 else 0),
                (x0 + 245, y1 - 23), 22, CYAN, anchor="lm", bold=True)
        return

    if phase == "kirchhoff":
        cn_text(d, "基尔霍夫矩阵树定理", (x0 + 16, y0 + 19), 17, WHITE, anchor="lm")
        cn_text(d, "删去第 6 行与第 6 列（F 点），得 5x5 主余子式", (x0 + 22, y0 + 62), 17, TEXT, anchor="lm")
        en_text(d, "tau(G) = det L^(F) = 55", (x0 + 22, y0 + 100), 25, GOLD, bold=True)
        d.rounded_rectangle((x0 + 20, y0 + 146, x1 - 20, y0 + 194), radius=8,
                            fill=blend(BG, GREEN, 0.12), outline=GREEN, width=1)
        cn_text(d, "全图枚举 C(9,5)=126 组，恰 55 组是无环生成树", (x0 + 34, y0 + 170), 16, GREEN, anchor="lm")
        cn_text(d, "非零特征值 lambda2 = 1.382 度量连通强度；lambda1 = 0 对应全 1 向量",
                (x0 + 22, y0 + 218), 15, DIMTEXT, anchor="lm")
        return

    # cayley
    cn_text(d, "Cayley 公式 · 完全图 K6 vs 稀疏图 G", (x0 + 16, y0 + 19), 17, WHITE, anchor="lm")
    # 画迷你 K6
    cx, cy, rr = x0 + 96, y0 + 146, 62
    kpos = {v: (cx + rr * math.cos(-math.pi / 2 + 2 * math.pi * i / 6),
                cy + rr * math.sin(-math.pi / 2 + 2 * math.pi * i / 6))
            for i, v in enumerate(P.V)}
    for u, v in itertools_combos(P.V, 2):
        d.line([kpos[u], kpos[v]], fill=(52, 56, 64), width=1)
    # 高亮 K6 中的一棵星形生成树（中心 A）
    for v in P.V[1:]:
        d.line([kpos["A"], kpos[v]], fill=CYAN, width=3)
    for v, (px, py) in kpos.items():
        d.ellipse((px - 9, py - 9, px + 9, py + 9), fill=NODE_FILL, outline=CYAN, width=2)
        en_text(d, v, (px, py), 11, WHITE, anchor="mm", bold=True)
    en_text(d, "tau(K_6) = 6^4 = 1296", (x0 + 205, y0 + 82), 22, CYAN, bold=True)
    cn_text(d, "n 个顶点的完全图有 n^(n-2) 棵生成树", (x0 + 205, y0 + 120), 16, TEXT, anchor="lm")
    en_text(d, "tau(G) = 55  <=  1296", (x0 + 205, y0 + 156), 18, GOLD, bold=True)
    cn_text(d, "边越少，可选的骨架越少；但只要是连通图，", (x0 + 205, y0 + 194), 15, DIMTEXT, anchor="lm")
    cn_text(d, "至少有一棵生成树，且每棵都恰好 n-1 条边。", (x0 + 205, y0 + 222), 15, DIMTEXT, anchor="lm")


def itertools_combos(items, k):
    import itertools
    return itertools.combinations(items, k)


# ---------------- 固定公式链 ----------------
def draw_formula_chain(im, d, hi_line):
    fy0 = 934
    row_h = 44
    for i, fk in enumerate(FORMULA_KEYS):
        fy = fy0 + i * row_h
        on = (i == hi_line)
        if on:
            d.rounded_rectangle((28, fy - 2, W - 28, fy + row_h - 4), radius=6,
                                fill=(30, 33, 38), outline=(76, 82, 90), width=1)
            d.rectangle((28, fy - 2, 33, fy + row_h - 4), fill=CYAN)
        cn_text(d, FORMULA_CN[i], (48, fy + row_h // 2 - 2), 16,
                CYAN if on else DIMTEXT, anchor="lm")
        paste_fit(im, formula_img(fk), (206, fy + 4), W - 232, row_h - 10)
        if i < len(FORMULA_KEYS) - 1:
            d.line([(206, fy + row_h - 3), (W - 36, fy + row_h - 3)],
                   fill=(30, 33, 38), width=1)


def _wrap_cn(d, text, size, maxw):
    fnt = ImageFont.truetype(FONT_CN, size)
    lines, cur = [], ""
    for ch in text:
        t = cur + ch
        if ImageDraw.Draw(Image.new("RGB", (8, 8))).textlength(t, font=fnt) > maxw and cur:
            lines.append(cur)
            cur = ch
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


# ---------------- 单帧 ----------------
def render_frame(idx):
    t = idx / FPS
    phase = phase_at(t)
    _, _, _, cap, en_cap = PHASE_INFO[phase]
    fade = min(1.0, t / 1.3)

    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    paste_faded(im, TITLE, W // 2, 42, fade)
    paste_faded(im, SUB, W // 2, 90, fade)
    ww, wh = WATER.size
    paste_faded(im, WATER, W - 14 - ww // 2, 42, fade)

    # 顶部图例条
    d.rounded_rectangle((40, 120, 1040, 158), radius=7, fill=PANEL, outline=GRID, width=1)
    en_text(d, "G = (V,E)   n = 6   m = 9", (56, 139), 15, WHITE, anchor="lm", bold=True)
    d.ellipse((332, 133, 344, 145), fill=CYAN)
    cn_text(d, "树边 T", (352, 139), 14, CYAN, anchor="lm")
    d.line([(452, 139), (478, 139)], fill=RED, width=3)
    cn_text(d, "非树边 / 跳过", (486, 139), 14, RED, anchor="lm")
    d.ellipse((652, 133, 664, 145), fill=GOLD)
    cn_text(d, "唯一路径 / 环", (672, 139), 14, GOLD, anchor="lm")
    cn_text(d, "边上数字 = 权重", (840, 139), 14, DIMTEXT, anchor="lm")

    main_graph(im, d, t, phase)
    laplacian_panel(im, d, t, phase)
    info_panel(im, d, t, phase)
    draw_formula_chain(im, d, formula_highlight(t, phase))

    # 底部讲述 + 进度条
    top = 1192
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((40, top + 12, W - 40, top + 14), fill=(48, 52, 58))
    d.rectangle((40, top + 12, 40 + int((W - 80) * idx / NFRAMES), top + 14), fill=CYAN)
    lines = _wrap_cn(d, cap, 19, W - 80)
    yy = top + 34
    for ln in lines[:2]:
        cn_text(d, ln, (W // 2, yy), 19, WHITE, anchor="mt")
        yy += 28
    en_text(d, en_cap, (W // 2, top + 98), 12, DIMTEXT, anchor="mt")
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
    out = os.path.join(HERE, "st_silent.mp4")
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
    ensure_formulas()
    init_layers()
    if "--preview" in sys.argv:
        render_preview()
    elif "--verify" in sys.argv:
        raise SystemExit(0 if P.main() else 1)
    else:
        render_full()
