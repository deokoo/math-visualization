# -*- coding: utf-8 -*-
"""
欧拉图与哈密顿图 (Eulerian & Hamiltonian Graphs) — 风格 D 双面板教程
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.

左栏 = 图论几何：蝴蝶图 A（两三角形共顶点）与轮图 W4（正方形+中心），逐边/逐顶点高亮走法。
右栏 = 图论解析：度数表 · 奇偶判定 · 走法序列 · 结论。

固定公式链全程不动，只动高亮边 / 顶点 / 度数表 / 判定 / 序列。
数学核心：欧拉看边（每边恰好一次，全偶度判定）；哈密顿看点（每点恰好一次，无简单判定）。
二者互不蕴含：A 有欧拉无哈密顿，W4 有哈密顿无欧拉，C5 两者兼具。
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

# ---------------- 图数据 ----------------
G_A = {
    "label": "蝴蝶图 A",
    "pos": {"C": (276, 600), "A": (150, 470), "B": (150, 730), "D": (402, 470), "E": (402, 730)},
    "edges": [("C", "A"), ("A", "B"), ("B", "C"), ("C", "D"), ("D", "E"), ("E", "C")],
    "deg": {"C": 4, "A": 2, "B": 2, "D": 2, "E": 2},
    "euler_seq": ["C", "A", "B", "C", "D", "E", "C"],
    "euler_edges": [("C", "A"), ("A", "B"), ("B", "C"), ("C", "D"), ("D", "E"), ("E", "C")],
    "euler_yes": True, "ham_yes": False,
}
G_B = {
    "label": "轮图 W4",
    "pos": {"O": (276, 600), "1": (276, 420), "2": (432, 600), "3": (276, 780), "4": (120, 600)},
    "edges": [("O", "1"), ("O", "2"), ("O", "3"), ("O", "4"),
              ("1", "2"), ("2", "3"), ("3", "4"), ("4", "1")],
    "deg": {"O": 4, "1": 3, "2": 3, "3": 3, "4": 3},
    "ham_seq": ["O", "1", "2", "3", "4", "O"],
    "ham_edges": [("O", "1"), ("1", "2"), ("2", "3"), ("3", "4"), ("4", "O")],
    "euler_yes": False, "ham_yes": True,
}
G_C = {
    "label": "五边形 C5",
    "pos": {"1": (276, 470), "2": (399, 580), "3": (351, 720), "4": (201, 720), "5": (153, 580)},
    "edges": [("1", "2"), ("2", "3"), ("3", "4"), ("4", "5"), ("5", "1")],
    "deg": {"1": 2, "2": 2, "3": 2, "4": 2, "5": 2},
    "euler_yes": True, "ham_yes": True,
}

# 阶段：(key, start, end) —— phase_at 必须按结束时间 p[2] 判定
PHASES = [
    ("intro",      0.0,  2.6),
    ("euler_walk", 2.6,  6.4),
    ("euler_fail", 6.4, 10.2),
    ("ham_walk",  10.2, 14.2),
    ("ham_fail",  14.2, 18.0),
    ("contrast",  18.0, 22.0),
]
PHASE_INFO = {
    "intro":      {"graph": "A", "mode": "intro",      "cn": "两条不同的路", "en": "TWO DIFFERENT QUESTIONS"},
    "euler_walk": {"graph": "A", "mode": "euler_walk", "cn": "欧拉回路：一笔画", "en": "EULER CIRCUIT · EVERY EDGE ONCE"},
    "euler_fail": {"graph": "B", "mode": "odd",        "cn": "欧拉回路失效", "en": "EULER CIRCUIT FAILS · ODD DEGREES"},
    "ham_walk":   {"graph": "B", "mode": "ham_walk",   "cn": "哈密顿回路：遍历每点", "en": "HAMILTONIAN · EVERY VERTEX ONCE"},
    "ham_fail":   {"graph": "A", "mode": "cut",        "cn": "哈密顿回路失效", "en": "HAMILTONIAN FAILS · CUT VERTEX"},
    "contrast":   {"graph": "both", "mode": "contrast", "cn": "互不蕴含", "en": "NEITHER IMPLIES THE OTHER"},
}

FORMULAS = {
    "euler_crit": r"$\mathrm{Euler}:\ \mathrm{deg}(v)\equiv 0\ (\mathrm{mod}\ 2),\ \forall v\in V$",
    "ham_crit":   r"$\mathrm{Hamilton}:\ v_1 v_2\cdots v_n v_1,\ v_i\ \mathrm{distinct}$",
    "euler_seq":  r"$C\to A\to B\to C\to D\to E\to C$",
    "ham_seq":    r"$O\to 1\to 2\to 3\to 4\to O$",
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
    TITLE = _text_layer("欧拉图与哈密顿图", FONT_CN, 38, WHITE)
    SUB = _text_layer("E U L E R I A N   &   H A M I L T O N I A N   G R A P H S", FONT_EN, 12, DIMTEXT)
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


def phase_start_end(key):
    for p in PHASES:
        if p[0] == key:
            return p[1], p[2]
    return 0.0, DURATION


# ---------------- 数学验证 ----------------
def _ekey(u, v):
    return frozenset((u, v))


def _is_connected(G):
    verts = list(G["pos"])
    adj = {v: set() for v in verts}
    for u, v in G["edges"]:
        adj[u].add(v); adj[v].add(u)
    seen = {verts[0]}
    stack = [verts[0]]
    while stack:
        u = stack.pop()
        for w in adj[u]:
            if w not in seen:
                seen.add(w); stack.append(w)
    return len(seen) == len(verts)


def _has_euler_circuit(G):
    if not _is_connected(G):
        return False
    return all(d % 2 == 0 for d in G["deg"].values())


def _has_hamilton_circuit(G):
    verts = list(G["pos"])
    start = verts[0]
    eset = {_ekey(u, v) for u, v in G["edges"]}
    for perm in itertools.permutations([v for v in verts if v != start]):
        cyc = [start] + list(perm)
        if all(_ekey(cyc[i], cyc[(i + 1) % len(cyc)]) in eset for i in range(len(cyc))):
            return True
    return False


def verify_math():
    """返回 (ok, details)。验证欧拉/哈密顿判定、走法序列、握手定理、割点。"""
    errs = []
    # 1) 度数与握手定理
    for G in (G_A, G_B, G_C):
        calc = {v: 0 for v in G["pos"]}
        for u, v in G["edges"]:
            calc[u] += 1; calc[v] += 1
        if calc != G["deg"]:
            errs.append("%s 度数表不符: %s vs %s" % (G["label"], calc, G["deg"]))
        if sum(G["deg"].values()) != 2 * len(G["edges"]):
            errs.append("%s 握手定理失败" % G["label"])
    # 2) 欧拉判定
    if not _has_euler_circuit(G_A):
        errs.append("蝴蝶图 A 应有欧拉回路")
    if _has_euler_circuit(G_B):
        errs.append("轮图 W4 不应有欧拉回路（4 奇度点）")
    if not _has_euler_circuit(G_C):
        errs.append("五边形 C5 应有欧拉回路")
    # 3) 哈密顿判定
    if _has_hamilton_circuit(G_A):
        errs.append("蝴蝶图 A 不应有哈密顿回路（割点 C）")
    if not _has_hamilton_circuit(G_B):
        errs.append("轮图 W4 应有哈密顿回路")
    if not _has_hamilton_circuit(G_C):
        errs.append("五边形 C5 应有哈密顿回路")
    # 4) 欧拉回路序列：覆盖每边恰好一次且闭合
    eset_A = {_ekey(u, v) for u, v in G_A["edges"]}
    seq = G_A["euler_seq"]
    used = [_ekey(seq[i], seq[i + 1]) for i in range(len(seq) - 1)]
    if seq[0] != seq[-1]:
        errs.append("欧拉回路序列未闭合")
    if len(used) != len(eset_A) or set(used) != eset_A:
        errs.append("欧拉回路序列未覆盖每边恰好一次")
    # 5) 哈密顿回路序列：每点恰好一次（除首尾）且闭合
    hseq = G_B["ham_seq"]
    inner = hseq[:-1]
    if hseq[0] != hseq[-1]:
        errs.append("哈密顿回路序列未闭合")
    if len(set(inner)) != len(G_B["pos"]) or set(inner) != set(G_B["pos"]):
        errs.append("哈密顿回路序列未遍历每点恰好一次")
    heset = {_ekey(u, v) for u, v in G_B["edges"]}
    if not all(_ekey(hseq[i], hseq[i + 1]) in heset for i in range(len(hseq) - 1)):
        errs.append("哈密顿回路序列含不存在的边")
    # 6) 蝴蝶图 C 是割点
    adj = {v: set() for v in G_A["pos"]}
    for u, v in G_A["edges"]:
        adj[u].add(v); adj[v].add(u)
    rest = [v for v in G_A["pos"] if v != "C"]
    rseen = {rest[0]}; st = [rest[0]]
    while st:
        u = st.pop()
        for w in adj[u] - {"C"}:
            if w not in rseen:
                rseen.add(w); st.append(w)
    if len(rseen) == len(rest):
        errs.append("蝴蝶图 C 不是割点（错误）")
    return (len(errs) == 0, errs)


# ---------------- 左栏：图论几何 ----------------
def draw_graph(d, G, pos=None, high_edges=None, high_verts=None,
               odd_red=False, pulse=0.0, walk_cur=None, scale=1.0, origin=None):
    """绘制一个图。high_edges/high_verts 为高亮集合；walk_cur 为当前顶点脉冲。"""
    pos = pos or G["pos"]
    high_edges = high_edges or set()
    high_verts = high_verts or set()
    if origin is None:
        P = {v: (float(x), float(y)) for v, (x, y) in pos.items()}
    else:
        ox, oy = origin
        P = {v: (ox + (x - ox) * scale, oy + (y - oy) * scale) for v, (x, y) in pos.items()}
    deg = G["deg"]
    # 边
    for u, v in G["edges"]:
        x1, y1 = P[u]; x2, y2 = P[v]
        on = _ekey(u, v) in high_edges
        d.line([(x1, y1), (x2, y2)], fill=CYAN if on else (70, 76, 84), width=5 if on else 3)
    # 顶点
    for v, (x, y) in P.items():
        odd = deg[v] % 2 == 1
        is_hi = v in high_verts or v == walk_cur
        if odd and odd_red:
            rr = 15 + (3 if is_hi else 0)
            col = RED
        elif is_hi:
            rr = 15
            col = GOLD
        else:
            rr = 13
            col = GREY_NODE
        if v == walk_cur:
            pr = 21 + 4 * math.sin(pulse)
            d.ellipse((x - pr, y - pr, x + pr, y + pr), outline=CYAN, width=2)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=col, outline=WHITE if is_hi else (100, 106, 114), width=2)
        fs = 15 if scale > 0.7 else 11
        en_text(d, v, (x, y), fs, (14, 18, 22) if is_hi or (odd and odd_red) else (200, 206, 214), anchor="mm", bold=True)
        if scale > 0.7:
            en_text(d, "d=%d" % deg[v], (x, y + 25), 12, RED if odd else DIMTEXT, anchor="mm")


def left_panel(im, box, t, phase):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    panel_base(d, box, "① 几何：图与走法")
    info = PHASE_INFO[phase]
    mode = info["mode"]
    pulse = 4 * math.pi * t

    if mode == "contrast":
        # 三个小图竖排
        for gi, (G, cy) in enumerate([(G_A, 470), (G_B, 730), (G_C, 990)]):
            cn_text(d, "%s  %s" % (G["label"], "欧拉有/哈密顿无" if gi == 0 else
                                   ("欧拉无/哈密顿有" if gi == 1 else "两者兼具")),
                    (x0 + 26, cy - 118), 16, [CYAN, VIOLET, GREEN][gi], anchor="lm")
            scale = 0.42
            ox, oy = 276, 600
            P = {v: (276 + (x - ox) * scale, cy + (y - oy) * scale) for v, (x, y) in G["pos"].items()}
            draw_graph(d, G, pos=P, scale=scale,
                       high_edges={_ekey(u, v) for u, v in G["edges"]},
                       high_verts=set(G["pos"]))
        return

    G = G_A if info["graph"] == "A" else G_B
    start, end = phase_start_end(phase)
    prog = max(0.0, min(1.0, (t - start) / (end - start)))

    high_edges = set()
    high_verts = set()
    walk_cur = None
    odd_red = False

    if mode == "euler_walk":
        seq = G["euler_seq"]
        n = len(seq) - 1
        k = int(prog * n + 1e-6)
        k = min(k, n)
        high_edges = {_ekey(seq[i], seq[i + 1]) for i in range(k)}
        high_verts = set(seq[:k + 1])
        walk_cur = seq[k] if k < len(seq) else seq[-1]
    elif mode == "ham_walk":
        seq = G["ham_seq"]
        n = len(seq) - 1
        k = int(prog * n + 1e-6)
        k = min(k, n)
        high_edges = {_ekey(seq[i], seq[i + 1]) for i in range(k)}
        high_verts = set(seq[:k + 1])
        walk_cur = seq[k] if k < len(seq) else seq[-1]
    elif mode == "odd":
        odd_red = True
        high_verts = {v for v, dd in G["deg"].items() if dd % 2 == 1}
    elif mode == "cut":
        high_verts = {"C"}
        high_edges = {_ekey(u, v) for u, v in G["edges"]}
        odd_red = False

    draw_graph(d, G, high_edges=high_edges, high_verts=high_verts,
               odd_red=odd_red, pulse=pulse, walk_cur=walk_cur)

    # 图下方说明
    ly = 900
    d.line([(x0 + 18, ly - 12), (x1 - 18, ly - 12)], fill=GRID, width=1)
    if mode == "intro":
        cn_text(d, "欧拉问：能否每条边恰好走一次？", (x0 + 24, ly + 6), 17, TEXT, anchor="lm")
        cn_text(d, "哈密顿问：能否每个顶点恰好走一次？", (x0 + 24, ly + 40), 17, TEXT, anchor="lm")
        cn_text(d, "两个问题看似相似，答案却互不蕴含。", (x0 + 24, ly + 78), 16, DIMTEXT, anchor="lm")
    elif mode == "euler_walk":
        cn_text(d, "沿 C-A-B-C-D-E-C 回到起点：", (x0 + 24, ly + 6), 17, TEXT, anchor="lm")
        cn_text(d, "6 条边每条恰好走一次。", (x0 + 24, ly + 40), 18, CYAN, anchor="lm")
        cn_text(d, "全部顶点度数为偶 → 欧拉回路成立。", (x0 + 24, ly + 78), 16, DIMTEXT, anchor="lm")
    elif mode == "ham_walk":
        cn_text(d, "沿 O-1-2-3-4-O 回到起点：", (x0 + 24, ly + 6), 17, TEXT, anchor="lm")
        cn_text(d, "5 个顶点每个恰好走一次。", (x0 + 24, ly + 40), 18, VIOLET, anchor="lm")
        cn_text(d, "中心 O 也在回路中，顶点不重复。", (x0 + 24, ly + 78), 16, DIMTEXT, anchor="lm")
    elif mode == "odd":
        cn_text(d, "顶点 1、2、3、4 的度数都是 3（奇）。", (x0 + 24, ly + 6), 17, RED, anchor="lm")
        cn_text(d, "奇度顶点有 4 个 → 无法一笔画。", (x0 + 24, ly + 40), 18, TEXT, anchor="lm")
        cn_text(d, "欧拉回路要求奇度顶点为 0 个。", (x0 + 24, ly + 78), 16, DIMTEXT, anchor="lm")
    elif mode == "cut":
        cn_text(d, "中心 C 是割点：去掉它图分成两半。", (x0 + 24, ly + 6), 17, RED, anchor="lm")
        cn_text(d, "任何遍历都要两次穿过 C。", (x0 + 24, ly + 40), 18, TEXT, anchor="lm")
        cn_text(d, "顶点必然重复 → 无哈密顿回路。", (x0 + 24, ly + 78), 16, DIMTEXT, anchor="lm")


# ---------------- 右栏：图论解析 ----------------
def draw_badge(d, x, y, yes, label):
    col = GREEN if yes else RED
    d.rounded_rectangle((x, y, x + 150, y + 40), radius=8, fill=(26, 42, 34) if yes else (46, 28, 28), outline=col, width=2)
    cn_text(d, label, (x + 75, y + 20), 18, col, anchor="mm")


def right_panel(im, box, t, phase):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    panel_base(d, box, "② 解析：度数表 · 判定 · 走法")
    info = PHASE_INFO[phase]
    mode = info["mode"]

    if mode == "contrast":
        cn_text(d, "两个问题互不蕴含", (x0 + 22, y0 + 80), 26, WHITE, anchor="lm", font=FONT_CN)
        en_text(d, "NEITHER IMPLIES THE OTHER", (x1 - 22, y0 + 108), 12, DIMTEXT, anchor="rm")
        d.line([(x0 + 18, y0 + 122), (x1 - 18, y0 + 122)], fill=GRID, width=1)
        # 对照矩阵
        hy = y0 + 160
        cols = [x0 + 30, x0 + 210, x0 + 350]
        for cx, txt in ((cols[0], "图"), (cols[1], "欧拉回路"), (cols[2], "哈密顿回路")):
            cn_text(d, txt, (cx, hy), 18, DIMTEXT, anchor="lm")
        d.line([(x0 + 24, hy + 26), (x1 - 24, hy + 26)], fill=GRID, width=1)
        rows = [(G_A["label"], True, False, CYAN), (G_B["label"], False, True, VIOLET), (G_C["label"], True, True, GREEN)]
        for i, (name, e, h, col) in enumerate(rows):
            ry = hy + 44 + i * 84
            d.rounded_rectangle((x0 + 22, ry - 8, x1 - 22, ry + 62), radius=8, fill=(26, 29, 34))
            cn_text(d, name, (cols[0], ry + 24), 19, col, anchor="lm")
            draw_badge(d, cols[1], ry + 4, e, "有" if e else "无")
            draw_badge(d, cols[2], ry + 4, h, "有" if h else "无")
        cy = hy + 330
        cn_text(d, "欧拉看边 → 度数可判定（多项式）", (x0 + 24, cy), 17, CYAN, anchor="lm")
        cn_text(d, "哈密顿看点 → 无简单判定（NP-完全）", (x0 + 24, cy + 40), 17, VIOLET, anchor="lm")
        cn_text(d, "结构不同，不可互推。", (x0 + 24, cy + 84), 18, WHITE, anchor="lm")
        return

    G = G_A if info["graph"] == "A" else G_B
    cn_text(d, info["cn"], (x0 + 22, y0 + 80), 26, WHITE, anchor="lm", font=FONT_CN)
    en_text(d, info["en"], (x1 - 22, y0 + 108), 12, DIMTEXT, anchor="rm")
    d.line([(x0 + 18, y0 + 122), (x1 - 18, y0 + 122)], fill=GRID, width=1)

    # 度数表
    ty = y0 + 150
    cn_text(d, "度数表：每个顶点连出的边数", (x0 + 22, ty), 17, TEXT, anchor="lm")
    hdr = ty + 32
    for cx, txt in ((x0 + 40, "顶点"), (x0 + 175, "度数"), (x0 + 300, "奇偶")):
        cn_text(d, txt, (cx, hdr), 16, DIMTEXT, anchor="lm")
    d.line([(x0 + 24, hdr + 24), (x1 - 24, hdr + 24)], fill=GRID, width=1)
    odd_phase = mode == "odd"
    hi_v = {"C"} if mode == "cut" else set()
    row0 = hdr + 30
    rowh = 50
    for i, v in enumerate(G["pos"]):
        ry = row0 + i * rowh
        dd = G["deg"][v]
        odd = dd % 2 == 1
        mark = odd_phase and odd
        if mark or v in hi_v:
            d.rounded_rectangle((x0 + 20, ry - 4, x1 - 20, ry + rowh - 6), radius=6, fill=(44, 30, 30) if mark else (40, 36, 26))
        en_text(d, v, (x0 + 44, ry + 16), 20, WHITE, anchor="lm", bold=True)
        en_text(d, str(dd), (x0 + 180, ry + 16), 20, RED if odd else GOLD, anchor="lm", bold=True)
        cn_text(d, "奇" if odd else "偶", (x0 + 304, ry + 16), 18, RED if odd else GREEN, anchor="lm")

    # 判定区
    jy = row0 + len(G["pos"]) * rowh + 16
    d.line([(x0 + 18, jy - 6), (x1 - 18, jy - 6)], fill=GRID, width=1)
    cn_text(d, "判定", (x0 + 24, jy + 10), 17, DIMTEXT, anchor="lm")
    by = jy + 34
    show_euler = mode in ("euler_walk", "odd", "intro")
    show_ham = mode in ("ham_walk", "cut", "intro")
    if mode == "intro":
        draw_badge(d, x0 + 30, by, True, "欧拉?")
        draw_badge(d, x0 + 210, by, False, "哈密顿?")
        cn_text(d, "待判定", (x0 + 30, by + 52), 16, DIMTEXT, anchor="lm")
    elif mode == "euler_walk":
        draw_badge(d, x0 + 30, by, True, "欧拉：有")
        cn_text(d, "全偶度且连通 → 欧拉回路成立", (x0 + 30, by + 52), 16, GREEN, anchor="lm")
    elif mode == "odd":
        draw_badge(d, x0 + 30, by, False, "欧拉：无")
        cn_text(d, "4 个奇度顶点 → 欧拉回路不成立", (x0 + 30, by + 52), 16, RED, anchor="lm")
    elif mode == "ham_walk":
        draw_badge(d, x0 + 30, by, True, "哈密顿：有")
        cn_text(d, "每点恰好一次 → 哈密顿回路成立", (x0 + 30, by + 52), 16, GREEN, anchor="lm")
    elif mode == "cut":
        draw_badge(d, x0 + 30, by, False, "哈密顿：无")
        cn_text(d, "割点 C 必重复 → 哈密顿回路不成立", (x0 + 30, by + 52), 16, RED, anchor="lm")

    # 走法序列
    sy = by + 92
    d.line([(x0 + 18, sy - 6), (x1 - 18, sy - 6)], fill=GRID, width=1)
    cn_text(d, "走法序列", (x0 + 24, sy + 8), 16, DIMTEXT, anchor="lm")
    if mode == "euler_walk":
        paste_fit(im, formula_img("euler_seq"), (x0 + 24, sy + 34), x1 - x0 - 48, 50)
    elif mode == "ham_walk":
        paste_fit(im, formula_img("ham_seq"), (x0 + 24, sy + 34), x1 - x0 - 48, 50)
    elif mode in ("odd", "cut"):
        cn_text(d, "无满足条件的回路", (x0 + 24, sy + 40), 18, RED, anchor="lm")
    else:
        cn_text(d, "两类回路的定义不同", (x0 + 24, sy + 40), 17, TEXT, anchor="lm")


CAPTIONS = [
    "欧拉问一笔画：每条边恰好走一次；哈密顿问遍历：每个顶点恰好走一次。",
    "蝴蝶图全为偶度顶点，沿 C-A-B-C-D-E-C 一笔画回起点，欧拉回路成立。",
    "轮图 W4 有 4 个奇度顶点，一笔画不可能，欧拉回路不成立。",
    "哈密顿回路要求每点恰好一次；轮图沿 O-1-2-3-4-O 遍历五点回到起点。",
    "蝴蝶图中心 C 是割点，任何遍历须两次穿过它，顶点必重复，无哈密顿回路。",
    "欧拉与哈密顿互不蕴含：蝴蝶图有欧拉无哈密顿，轮图相反，五边形环两者兼具。",
]


def render_frame(data, idx):
    t = idx / FPS
    phase = phase_at(t)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.4)
    paste_faded(im, TITLE, W // 2, 78, fade)
    paste_faded(im, SUB, W // 2, 124, fade)
    w, h = WATER.size
    paste_faded(im, WATER, W - 20 - w // 2, 78, fade)

    # 固定公式链
    fy = 150
    paste_fit(im, formula_img("euler_crit"), (24, fy + 2), 540, 46)
    paste_fit(im, formula_img("ham_crit"), (590, fy + 2), 470, 46)
    d.line([(20, fy + 60), (W - 20, fy + 60)], fill=GRID, width=1)
    cn_text(d, "固定公式链 · 只动高亮边 / 度数表 / 判定 / 走法序列",
            (W // 2, fy + 66), 15, DIMTEXT, anchor="mt")

    MARGIN, GUTTER = 20, 16
    pw = (W - 2 * MARGIN - GUTTER) // 2
    left = (MARGIN, 246, MARGIN + pw, 1180)
    right = (MARGIN + pw + GUTTER, 246, W - MARGIN, 1180)
    left_panel(im, left, t, phase)
    right_panel(im, right, t, phase)
    d = ImageDraw.Draw(im)

    top = 1194
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((MARGIN, top + 14, W - MARGIN, top + 16), fill=(48, 52, 58))
    d.rectangle((MARGIN, top + 14, MARGIN + int((W - 2 * MARGIN) * idx / NFRAMES), top + 16), fill=CYAN)
    ci = min(int(t / (DURATION / len(CAPTIONS))), len(CAPTIONS) - 1)
    cn_text(d, CAPTIONS[ci], (W // 2, top + 34), 20, WHITE, anchor="mt")
    en_text(d, "EULER (EDGES)   <->   HAMILTON (VERTICES)",
            (W // 2, top + 82), 13, DIMTEXT, anchor="mt")
    return im


def render_preview():
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i * (NFRAMES - 1) / 20)
        render_frame(None, idx).resize((W // 2, H // 2), Image.LANCZOS).save(
            os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21", out)


def render_full():
    ensure_formulas()
    init_layers()
    out = os.path.join(HERE, "euler_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
           "-crf", "20", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for idx in range(NFRAMES):
        proc.stdin.write(render_frame(None, idx).tobytes())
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
