# -*- coding: utf-8 -*-
"""
平面图与欧拉公式 (Planar Graphs & Euler's Formula) — 风格 D 双面板教程
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.

左栏 = 图论几何：立方体图 Q3 平面嵌入 → 逐面计数 → 对偶图（八面体）→ 面长不等式 → K5 / K3,3 交叉。
右栏 = 图论解析：V/E/F 计数表 · V-E+F=2 · 对偶 V*=F, F*=V · E<=3V-6 / E<=2V-4 · 非平面反证。

固定公式链全程不动，只动面高亮 / 计数表 / 对偶连线 / 判定。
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
import matplotlib as _mpl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import precheck as P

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
AMBER = (218, 148, 62)
WHITE = (238, 240, 243)
GREY_NODE = (62, 67, 74)

_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# 阶段：(key, start, end) —— phase_at 必须按结束时间 p[2] 判定
PHASES = [
    ("intro",  0.0,  2.8),
    ("faces",  2.8,  7.0),
    ("dual",   7.0, 11.2),
    ("bound", 11.2, 15.4),
    ("k5",    15.4, 18.8),
    ("k33",   18.8, 22.0),
]
PHASE_INFO = {
    "intro": {"cn": "一个平面图，数出三样东西", "en": "COUNT VERTICES, EDGES AND FACES",
              "cap": "平面图能在平面上画出来且边不交叉；别忘最外面那一整块外部面。"},
    "faces": {"cn": "逐面点亮：F = 6", "en": "FACE BY FACE · OUTER FACE INCLUDED",
              "cap": "立方体图有 8 个顶点、12 条边、6 个面（含外部面），V-E+F = 8-12+6 = 2。"},
    "dual":  {"cn": "对偶图：面变顶点", "en": "DUAL GRAPH · FACES BECOME VERTICES",
              "cap": "在每个面放一个点、跨每条边连一条线：6 个面变成 6 点，V* 与 F 互换，E* 不变，仍是 2。"},
    "bound": {"cn": "每面至少 3 条边 → 边数上界", "en": "2E = SUM OF FACE LENGTHS >= 3F",
              "cap": "每条边贴着两个面，所以 2E 至少 3F，推出 E <= 3V-6；无三角形时更强：E <= 2V-4。"},
    "k5":    {"cn": "K5 为何画不平面", "en": "K5 IS NON-PLANAR · 10 > 3*5-6",
              "cap": "五个点两两相连有 10 条边，超过平面图上界 3V-6 = 9，矛盾，所以 K5 必交叉。"},
    "k33":   {"cn": "K3,3 为何也画不平面", "en": "K3,3 IS NON-PLANAR · 9 > 2*6-4",
              "cap": "K3,3 是二分图没有三角形，每面至少 4 边，上界降到 2V-4 = 8，而它有 9 条边。"},
}

FORMULAS = {
    "euler": r"$V-E+F=2$",
    "tri":   r"$E\leq 3V-6$",
    "quad":  r"$E\leq 2V-4$",
    "dual":  r"$V^*=F,\quad E^*=E,\quad F^*=V$",
    "deuler": r"$2E=\sum \mathrm{len}(f)\geq 3F$",
    "k5":    r"$K_5:\ 10>3\cdot 5-6=9$",
    "k33":   r"$K_{3,3}:\ 9>2\cdot 6-4=8$",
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
        x -= w // 2; y -= h // 2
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
    TITLE = _text_layer("平面图与欧拉公式", FONT_CN, 38, WHITE)
    SUB = _text_layer("P L A N A R   G R A P H S   &   E U L E R ' S   F O R M U L A", FONT_EN, 12, DIMTEXT)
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
        if t < p[2]:
            return p[0]
    return PHASES[-1][0]


def phase_start_end(key):
    for p in PHASES:
        if p[0] == key:
            return p[1], p[2]
    return 0.0, DURATION


# ---------------- 左栏绘制 ----------------
FACE_COLORS = {
    "f0": (218, 148, 62),
    "f1": (80, 214, 224),
    "f2": (126, 214, 150),
    "f3": (172, 138, 226),
    "f4": (232, 96, 92),
    "f5": (240, 186, 84),
}
FACE_CENTER = {
    "f0": (276, 348), "f1": (276, 430), "f2": (407, 580),
    "f3": (276, 730), "f4": (145, 580), "f5": (276, 580),
}


def draw_face_fills(im, faces, alpha=52, outer_alpha=0):
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for name, face in faces:
        if name == "f0":
            if outer_alpha > 0:
                # 外部面用图区外框淡琥珀带标示
                od.rectangle((64, 316, 488, 812), outline=FACE_COLORS["f0"] + (outer_alpha + 60,), width=2)
            continue
        pts = [P.Q3_POS[v] for v in face]
        od.polygon(pts, fill=FACE_COLORS[name] + (alpha,))
    return Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")


def draw_graph(d, pos, edges, high_edges=None, high_verts=None,
               edge_col=(76, 82, 90), width=3, node_r=13, label_col=(200, 206, 214),
               show_deg=False, dim=False):
    high_edges = high_edges or set()
    high_verts = high_verts or set()
    ec = (56, 60, 66) if dim else edge_col
    nc = (50, 54, 60) if dim else GREY_NODE
    for u, v in edges:
        x1, y1 = pos[u]; x2, y2 = pos[v]
        on = P.ekey(u, v) in high_edges
        d.line([(x1, y1), (x2, y2)], fill=CYAN if on else ec, width=5 if on else width)
    for v, (x, y) in pos.items():
        hi = v in high_verts
        rr = node_r + (2 if hi else 0)
        col = GOLD if hi else nc
        d.ellipse((x - rr, y - rr, x + rr, y + rr),
                  fill=col, outline=(110, 116, 124) if dim else (WHITE if hi else (100, 106, 114)), width=2)
        fs = 14 if node_r >= 12 else 11
        en_text(d, v, (x, y), fs, (14, 18, 22) if hi else (label_col if not dim else (120, 126, 134)),
                anchor="mm", bold=True)
        if show_deg:
            deg = sum(1 for a, b in edges if a == v or b == v)
            en_text(d, "d=%d" % deg, (x, y + 26), 11, DIMTEXT if not dim else (80, 84, 90), anchor="mm")


def left_panel(im, box, t, phase):
    x0, y0, x1, y1 = box
    start, end = phase_start_end(phase)
    prog = max(0.0, min(1.0, (t - start) / (end - start)))
    d = ImageDraw.Draw(im)
    panel_base(d, box, "① 几何：平面嵌入与面")

    if phase == "intro":
        im = draw_face_fills(im, P.Q3_FACES, alpha=26)
        d = ImageDraw.Draw(im)
        draw_graph(d, P.Q3_POS, P.Q3_EDGES, show_deg=False)
        cn_text(d, "8 个顶点 · 12 条边 · 边不交叉", (x0 + 26, 858), 18, TEXT, anchor="lm")
        cn_text(d, "这些边把平面切成 6 块区域", (x0 + 26, 898), 18, CYAN, anchor="lm")
        cn_text(d, "5 块在方形内部，还有 1 块在外面", (x0 + 26, 940), 16, DIMTEXT, anchor="lm")
        d.line([(x0 + 20, 986), (x1 - 20, 986)], fill=GRID, width=1)
        cn_text(d, "外部面也是面，最容易漏数", (x0 + 26, 1020), 18, GOLD, anchor="lm")
        cn_text(d, "平面图：可画在平面上且边仅在端点相交", (x0 + 26, 1064), 15, DIMTEXT, anchor="lm")
        return im

    if phase == "faces":
        n = len(P.Q3_FACES)
        k = min(n, int(prog * (n + 0.6)) + 1)
        shown = P.Q3_FACES[:k]
        outer_alpha = 90 if any(nm == "f0" for nm, _ in shown) else 0
        im = draw_face_fills(im, P.Q3_FACES, alpha=0, outer_alpha=outer_alpha)
        overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        for name, face in shown:
            if name == "f0":
                continue
            od.polygon([P.Q3_POS[v] for v in face], fill=FACE_COLORS[name] + (68,))
        im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
        d = ImageDraw.Draw(im)
        draw_graph(d, P.Q3_POS, P.Q3_EDGES)
        for name, _ in shown:
            cx, cy = FACE_CENTER[name]
            col = FACE_COLORS[name]
            rr = 18
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(24, 26, 30), outline=col, width=2)
            en_text(d, name, (cx, cy), 12, col, anchor="mm", bold=True)
        if any(nm == "f0" for nm, _ in shown):
            d.rounded_rectangle((x0 + 22, 322, x0 + 128, 350), radius=5,
                                fill=(44, 34, 22), outline=GOLD, width=1)
            cn_text(d, "f0 外部面", (x0 + 30, 336), 13, GOLD, anchor="lm")
        d.line([(x0 + 20, 858), (x1 - 20, 858)], fill=GRID, width=1)
        cn_text(d, "逐块点亮：%d / 6 个面" % k, (x0 + 26, 888), 19, CYAN, anchor="lm")
        cn_text(d, "内面 5 块 + 外部面 1 块 = 6", (x0 + 26, 930), 16, TEXT, anchor="lm")
        cn_text(d, "每条边恰好贴着两个面", (x0 + 26, 972), 16, DIMTEXT, anchor="lm")
        cn_text(d, "面边界长度之和 = 2E = 24", (x0 + 26, 1012), 16, GOLD, anchor="lm")
        return im

    if phase == "dual":
        # 原图淡化，面心成为对偶顶点
        im = draw_face_fills(im, P.Q3_FACES, alpha=18)
        d = ImageDraw.Draw(im)
        draw_graph(d, P.Q3_POS, P.Q3_EDGES, dim=True, width=2, node_r=10)
        k = min(len(P.DUAL_EDGES), int(prog * (len(P.DUAL_EDGES) + 2)) + 2)
        hi = {P.ekey(u, v) for u, v in P.DUAL_EDGES[:k]}
        for u, v in P.DUAL_EDGES[:k]:
            x1_, y1_ = P.DUAL_POS[u]; x2_, y2_ = P.DUAL_POS[v]
            on = P.ekey(u, v) in hi
            d.line([(x1_, y1_), (x2_, y2_)], fill=AMBER, width=3)
        for name, (cx, cy) in P.DUAL_POS.items():
            rr = 18
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(46, 34, 20), outline=GOLD, width=3)
            en_text(d, name, (cx, cy), 12, GOLD, anchor="mm", bold=True)
        d.line([(x0 + 20, 858), (x1 - 20, 858)], fill=GRID, width=1)
        cn_text(d, "每个面心变成一个对偶顶点", (x0 + 26, 888), 18, GOLD, anchor="lm")
        cn_text(d, "跨过每条原边连一条对偶边", (x0 + 26, 928), 16, TEXT, anchor="lm")
        cn_text(d, "得到八面体图：6 点、12 边、8 面", (x0 + 26, 968), 16, CYAN, anchor="lm")
        cn_text(d, "V 与 F 互换，E 不变，2 仍成立", (x0 + 26, 1008), 16, DIMTEXT, anchor="lm")
        return im

    if phase == "bound":
        im = draw_face_fills(im, P.Q3_FACES, alpha=48)
        d = ImageDraw.Draw(im)
        draw_graph(d, P.Q3_POS, P.Q3_EDGES)
        for name, face in P.Q3_FACES:
            if name == "f0":
                continue
            cx, cy = FACE_CENTER[name]
            cn_text(d, "4 边", (cx, cy), 16, WHITE, anchor="mm")
        d.rounded_rectangle((x0 + 28, 326, x0 + 230, 358), radius=6,
                            fill=(28, 40, 34), outline=GREEN, width=1)
        cn_text(d, "无三角形 · 每面至少 4 边", (x0 + 38, 342), 14, GREEN, anchor="lm")
        d.line([(x0 + 20, 858), (x1 - 20, 858)], fill=GRID, width=1)
        cn_text(d, "立方体图 6 个面全是四边形", (x0 + 26, 888), 18, TEXT, anchor="lm")
        cn_text(d, "2E 不小于 4F → E 不超过 2V-4", (x0 + 26, 930), 17, GOLD, anchor="lm")
        cn_text(d, "12 <= 2×8-4 = 12，恰好取等", (x0 + 26, 972), 17, GREEN, anchor="lm")
        cn_text(d, "若含三角面，上界放宽为 3V-6", (x0 + 26, 1012), 16, DIMTEXT, anchor="lm")
        return im

    if phase == "k5":
        # 五角形 + 五角星，中心 5 个交叉点
        d.rounded_rectangle((x0 + 24, 330, x1 - 24, 820), radius=8,
                            fill=(28, 22, 24), outline=(90, 50, 50), width=1)
        for u, v in P.K5_EDGES:
            x1_, y1_ = P.K5_POS[u]; x2_, y2_ = P.K5_POS[v]
            diag = abs(ord(u) - ord(v)) % 5 in (2, 3)
            d.line([(x1_, y1_), (x2_, y2_)],
                   fill=(196, 82, 78) if diag else (100, 108, 118), width=3 if diag else 4)
        for v, (cx, cy) in P.K5_POS.items():
            rr = 15
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=GOLD, outline=WHITE, width=2)
            en_text(d, v, (cx, cy), 14, (14, 18, 22), anchor="mm", bold=True)
        # 标出中心交叉
        cn_text(d, "交叉点不是顶点", (x0 + 26, 848), 17, RED, anchor="lm")
        d.line([(x0 + 20, 886), (x1 - 20, 886)], fill=GRID, width=1)
        cn_text(d, "5 个点两两相连 = 10 条边", (x0 + 26, 916), 18, TEXT, anchor="lm")
        cn_text(d, "平面图最多 3V-6 = 9 条边", (x0 + 26, 958), 18, GOLD, anchor="lm")
        cn_text(d, "10 > 9 → 无论怎么画必有交叉", (x0 + 26, 1000), 17, RED, anchor="lm")
        return im

    if phase == "k33":
        d.rounded_rectangle((x0 + 24, 330, x1 - 24, 820), radius=8,
                            fill=(28, 22, 24), outline=(90, 50, 50), width=1)
        for u, v in P.K33_EDGES:
            x1_, y1_ = P.K33_POS[u]; x2_, y2_ = P.K33_POS[v]
            d.line([(x1_, y1_), (x2_, y2_)], fill=(112, 118, 128), width=3)
        for v, (cx, cy) in P.K33_POS.items():
            col = GOLD if v in "abc" else CYAN
            rr = 15
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col, outline=WHITE, width=2)
            en_text(d, v, (cx, cy), 14, (14, 18, 22), anchor="mm", bold=True)
        cn_text(d, "左 3 点 · 右 3 点 · 9 条跨边", (x0 + 26, 848), 17, TEXT, anchor="lm")
        d.line([(x0 + 20, 886), (x1 - 20, 886)], fill=GRID, width=1)
        cn_text(d, "二分图 → 无三角形 → 每面至少 4 边", (x0 + 26, 916), 16, TEXT, anchor="lm")
        cn_text(d, "平面图最多 2V-4 = 8 条边", (x0 + 26, 958), 18, GOLD, anchor="lm")
        cn_text(d, "9 > 8 → K3,3 也非平面", (x0 + 26, 1000), 17, RED, anchor="lm")
        return im
    return im


# ---------------- 右栏绘制 ----------------
def badge(d, x, y, text, col, w=150):
    d.rounded_rectangle((x, y, x + w, y + 40), radius=8,
                        fill=(26, 42, 34) if col == GREEN else (46, 28, 28) if col == RED else (40, 36, 26),
                        outline=col, width=2)
    cn_text(d, text, (x + w // 2, y + 20), 17, col, anchor="mm")


def count_table(d, x0, x1, y0, vals, hi_rows):
    """V / E / F / V-E+F 四行计数表。"""
    labels = [("V  顶点数", vals[0]), ("E  边数", vals[1]),
              ("F  面数(含外部面)", vals[2]), ("V - E + F", vals[3])]
    for i, (lab, val) in enumerate(labels):
        ry = y0 + i * 56
        on = i in hi_rows
        d.rounded_rectangle((x0 + 20, ry - 4, x1 - 20, ry + 46), radius=6,
                            fill=(30, 36, 42) if on else (26, 28, 33),
                            outline=CYAN if on else GRID, width=1 if on else 1)
        cn_text(d, lab, (x0 + 34, ry + 21), 16, WHITE if on else DIMTEXT, anchor="lm")
        en_text(d, val, (x1 - 38, ry + 21), 21,
                GREEN if (i == 3 and val == "2") else (GOLD if on else TEXT), anchor="rm", bold=True)


def right_panel(im, box, t, phase):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    panel_base(d, box, "② 解析：计数 · 推导 · 判定")
    info = PHASE_INFO[phase]
    cn_text(d, info["cn"], (x0 + 22, y0 + 80), 24, WHITE, anchor="lm")
    en_text(d, info["en"], (x1 - 22, y0 + 108), 11, DIMTEXT, anchor="rm")
    d.line([(x0 + 18, y0 + 122), (x1 - 18, y0 + 122)], fill=GRID, width=1)

    if phase == "intro":
        cn_text(d, "欧拉公式适用于连通平面图", (x0 + 24, y0 + 154), 17, TEXT, anchor="lm")
        paste_fit(im, formula_img("euler"), (x0 + 24, y0 + 194), x1 - x0 - 48, 62)
        d.line([(x0 + 18, y0 + 276), (x1 - 18, y0 + 276)], fill=GRID, width=1)
        cn_text(d, "三个量必须数对", (x0 + 24, y0 + 298), 18, GOLD, anchor="lm")
        rows = [("V", "顶点 · 线的交点/端点", CYAN),
                ("E", "边 · 连接两点的线段", VIOLET),
                ("F", "面 · 被边切出的区域，含外部面", GREEN)]
        for i, (k, desc, col) in enumerate(rows):
            ry = y0 + 344 + i * 64
            d.rounded_rectangle((x0 + 22, ry - 8, x1 - 22, ry + 44), radius=6,
                                fill=(26, 29, 34), outline=col, width=1)
            en_text(d, k, (x0 + 40, ry + 18), 22, col, anchor="lm", bold=True)
            cn_text(d, desc, (x0 + 82, ry + 18), 15, TEXT, anchor="lm")
        cn_text(d, "先数面，再验证 V - E + F", (x0 + 24, y0 + 578), 17, DIMTEXT, anchor="lm")
        return

    if phase == "faces":
        start, end = phase_start_end(phase)
        prog = max(0.0, min(1.0, (t - start) / (end - start)))
        k = min(6, int(prog * 6.6) + 1)
        vals = ["8", "12", str(k), "2" if k == 6 else str(8 - 12 + k)]
        hi = {0, 1, 2} if k < 6 else {0, 1, 2, 3}
        count_table(d, x0, x1, y0 + 150, vals, hi)
        by = y0 + 404
        d.line([(x0 + 18, by - 10), (x1 - 18, by - 10)], fill=GRID, width=1)
        cn_text(d, "欧拉公式检验", (x0 + 24, by + 6), 17, DIMTEXT, anchor="lm")
        if k == 6:
            badge(d, x0 + 30, by + 40, "V-E+F = 2", GREEN, w=200)
            cn_text(d, "连通平面图恒成立", (x0 + 30, by + 96), 16, GREEN, anchor="lm")
            cn_text(d, "8 - 12 + 6 = 2", (x0 + 30, by + 134), 20, WHITE, anchor="lm")
        else:
            badge(d, x0 + 30, by + 40, "数面中 %d/6" % k, GOLD, w=200)
            cn_text(d, "漏掉外部面就会算成 1", (x0 + 30, by + 96), 16, RED, anchor="lm")
            cn_text(d, "8 - 12 + %d = %d" % (k, 8 - 12 + k), (x0 + 30, by + 134), 20, TEXT, anchor="lm")
        cn_text(d, "对任意连通平面图都成立", (x0 + 24, by + 190), 16, DIMTEXT, anchor="lm")
        return

    if phase == "dual":
        cn_text(d, "面变成顶点，边跨过原边", (x0 + 24, y0 + 152), 18, GOLD, anchor="lm")
        paste_fit(im, formula_img("dual"), (x0 + 24, y0 + 192), x1 - x0 - 48, 56)
        d.line([(x0 + 18, y0 + 268), (x1 - 18, y0 + 268)], fill=GRID, width=1)
        rows = [("原图 Q3", "8", "12", "6", CYAN),
                ("对偶图 Q3*", "6", "12", "8", GOLD)]
        cx = [x0 + 30, x0 + 190, x0 + 300, x0 + 410]
        for j, h in enumerate(["图", "V", "E", "F"]):
            if j == 0:
                cn_text(d, h, (cx[j], y0 + 296), 15, DIMTEXT, anchor="lm")
            else:
                en_text(d, h, (cx[j], y0 + 296), 15, DIMTEXT, anchor="lm", bold=True)
        d.line([(x0 + 24, y0 + 322), (x1 - 24, y0 + 322)], fill=GRID, width=1)
        for i, (nm, v, e, f, col) in enumerate(rows):
            ry = y0 + 336 + i * 62
            d.rounded_rectangle((x0 + 22, ry - 6, x1 - 22, ry + 46), radius=6,
                                fill=(26, 29, 34), outline=col, width=1)
            cn_text(d, nm, (cx[0], ry + 20), 16, col, anchor="lm")
            for j, val in enumerate((v, e, f)):
                en_text(d, val, (cx[j + 1], ry + 20), 20, WHITE, anchor="lm", bold=True)
        by = y0 + 490
        d.line([(x0 + 18, by - 8), (x1 - 18, by - 8)], fill=GRID, width=1)
        cn_text(d, "6 - 12 + 8 = 2", (x0 + 26, by + 16), 22, GREEN, anchor="lm")
        cn_text(d, "对偶一次，公式不变；做两次回到原图", (x0 + 26, by + 64), 16, TEXT, anchor="lm")
        cn_text(d, "立方体图 与 八面体图互为对偶", (x0 + 26, by + 106), 17, GOLD, anchor="lm")
        return

    if phase == "bound":
        cn_text(d, "握手定理（面版）", (x0 + 24, y0 + 150), 18, TEXT, anchor="lm")
        paste_fit(im, formula_img("deuler"), (x0 + 24, y0 + 188), x1 - x0 - 48, 56)
        d.line([(x0 + 18, y0 + 262), (x1 - 18, y0 + 262)], fill=GRID, width=1)
        steps = [
            ("每面 >= 3 边", "2E >= 3F", "一般平面图"),
            ("代入 F = 2 - V + E", "E <= 3V - 6", "V >= 3"),
            ("无三角形：每面 >= 4 边", "E <= 2V - 4", "更强上界"),
        ]
        for i, (cn, en, tag) in enumerate(steps):
            sy = y0 + 284 + i * 92
            d.rounded_rectangle((x0 + 22, sy - 8, x1 - 22, sy + 70), radius=6,
                                fill=(26, 29, 34), outline=[CYAN, GOLD, GREEN][i], width=1)
            cn_text(d, cn, (x0 + 34, sy + 10), 15, DIMTEXT, anchor="lm")
            en_text(d, en, (x0 + 34, sy + 38), 20, [CYAN, GOLD, GREEN][i], anchor="lm", bold=True)
            cn_text(d, tag, (x1 - 34, sy + 38), 13, DIMTEXT, anchor="rm")
        by = y0 + 572
        cn_text(d, "立方体图 Q3：12 <= 2×8-4 = 12（取等）", (x0 + 26, by), 16, GREEN, anchor="lm")
        cn_text(d, "轮图 W4：8 <= 3×5-6 = 9", (x0 + 26, by + 42), 16, TEXT, anchor="lm")
        return

    if phase in ("k5", "k33"):
        is_k5 = phase == "k5"
        key = "k5" if is_k5 else "k33"
        cn_text(d, "反证：假设它是平面图", (x0 + 24, y0 + 152), 18, TEXT, anchor="lm")
        paste_fit(im, formula_img(key), (x0 + 24, y0 + 192), x1 - x0 - 48, 56)
        d.line([(x0 + 18, y0 + 268), (x1 - 18, y0 + 268)], fill=GRID, width=1)
        vals = (["5", "10", "3×5-6 = 9", "10 > 9"] if is_k5
                else ["6", "9", "2×6-4 = 8", "9 > 8"])
        labels = ["V 顶点数", "E 边数", "上界", "矛盾"]
        for i, (lab, val) in enumerate(zip(labels, vals)):
            ry = y0 + 288 + i * 66
            col = RED if i == 3 else (GOLD if i == 2 else TEXT)
            d.rounded_rectangle((x0 + 22, ry - 6, x1 - 22, ry + 48), radius=6,
                                fill=(44, 28, 28) if i == 3 else (26, 29, 34),
                                outline=RED if i == 3 else GRID, width=1)
            cn_text(d, lab, (x0 + 36, ry + 20), 16, DIMTEXT, anchor="lm")
            en_text(d, val, (x1 - 34, ry + 20), 19, col, anchor="rm", bold=True)
        by = y0 + 570
        badge(d, x0 + 28, by, "非平面", RED, w=160)
        cn_text(d, "假设导致不等式矛盾", (x0 + 210, by + 20), 16, RED, anchor="lm")
        cn_text(d, "K5 与 K3,3 是两大非平面障碍", (x0 + 26, by + 62), 16, DIMTEXT, anchor="lm")
        cn_text(d, "库拉托夫斯基定理：含其细分即非平面", (x0 + 26, by + 100), 15, DIMTEXT, anchor="lm")


CAPTIONS = [PHASE_INFO[p]["cap"] for p, _, _ in PHASES]


def _wrap_cn(d, text, size, maxw):
    fnt = ImageFont.truetype(FONT_CN, size)
    lines, cur = [], ""
    for ch in text:
        t = cur + ch
        if ImageDraw.Draw(Image.new("RGB", (8, 8))).textlength(t, font=fnt) > maxw and cur:
            lines.append(cur); cur = ch
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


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
    paste_fit(im, formula_img("euler"), (24, fy + 2), 300, 46)
    paste_fit(im, formula_img("tri"), (350, fy + 2), 300, 46)
    paste_fit(im, formula_img("quad"), (680, fy + 2), 376, 46)
    d.line([(20, fy + 60), (W - 20, fy + 60)], fill=GRID, width=1)
    cn_text(d, "固定公式链 · 只动面高亮 / 计数表 / 对偶连线 / 判定",
            (W // 2, fy + 66), 15, DIMTEXT, anchor="mt")

    MARGIN, GUTTER = 20, 16
    pw = (W - 2 * MARGIN - GUTTER) // 2
    left = (MARGIN, 246, MARGIN + pw, 1180)
    right = (MARGIN + pw + GUTTER, 246, W - MARGIN, 1180)
    im = left_panel(im, left, t, phase)
    d = ImageDraw.Draw(im)
    right_panel(im, right, t, phase)
    d = ImageDraw.Draw(im)

    top = 1194
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((MARGIN, top + 14, W - MARGIN, top + 16), fill=(48, 52, 58))
    d.rectangle((MARGIN, top + 14, MARGIN + int((W - 2 * MARGIN) * idx / NFRAMES), top + 16), fill=CYAN)
    lines = _wrap_cn(d, PHASE_INFO[phase]["cap"], 19, W - 60)
    yy = top + 34
    for ln in lines[:2]:
        cn_text(d, ln, (W // 2, yy), 19, WHITE, anchor="mt")
        yy += 28
    en_text(d, "PLANAR EMBEDDING   <->   EULER'S FORMULA   <->   NON-PLANARITY",
            (W // 2, top + 98), 12, DIMTEXT, anchor="mt")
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
    out = os.path.join(HERE, "pl_silent.mp4")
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
        P.main()
    else:
        render_full()
