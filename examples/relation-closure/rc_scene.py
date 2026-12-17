#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""关系闭包 (Relation Closure) —— 风格 A 经典单主题公式链

A={1,2,3,4}, R={(1,2),(2,3),(3,1),(2,4)}：
  1→2→3→1 构成一个有向环，2→4 指向汇点 4。
  r(R)=R∪Δ          自反闭包：每个结点补一个自环
  s(R)=R∪R⁻¹        对称闭包：每条边补一条反向边
  t(R)=R∪R²∪R³∪…   传递闭包：有路即连边（汇点 4 出不去）
  M_{R⁺}=M∨M²∨M³∨…  Warshall 布尔可达矩阵

画面固定 5 行公式链，只切换高亮；主区画有向图加布尔矩阵同步点亮。
1080×1350 / 30fps / 22s，numpy+PIL 逐帧，无 Manim、无 LaTeX。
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
CYAN = (74, 214, 200)     # 基关系 R 的边
RED = (232, 96, 82)       # 对称闭包：反向边
GOLD = (240, 186, 84)     # 自反闭包：自环
VIOLET = (172, 138, 226)  # 传递闭包：新增可达边
GREEN = (116, 214, 140)   # 性质满足
WHITE = (238, 240, 243)

_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# ---------------- 数学 ----------------
N = 4
BASE_EDGES = [(1, 2), (2, 3), (3, 1), (2, 4)]
LOOPS = [(1, 1), (2, 2), (3, 3), (4, 4)]
SYM_EDGES = [(2, 1), (3, 2), (1, 3), (4, 2)]
# 传递闭包相对 R 新增的边（R⁺ 里除基边外全部）
TRANS_NEW = [(1, 1), (2, 2), (3, 3), (1, 3), (1, 4), (2, 1), (3, 2), (3, 4)]
RPLUS = sorted(set(BASE_EDGES) | set(TRANS_NEW))


def bool_matmul(A, B):
    n = len(A)
    C = [[0] * n for _ in range(n)]
    for i in range(n):
        for k in range(n):
            if A[i][k]:
                for j in range(n):
                    if B[k][j]:
                        C[i][j] = 1
    return C


def mat_of(edges):
    M = [[0] * N for _ in range(N)]
    for i, j in edges:
        M[i - 1][j - 1] = 1
    return M


def transitive_closure(edges):
    """返回 R⁺ 的边集合（布尔矩阵幂到不动点）。"""
    M = mat_of(edges)
    P = [row[:] for row in M]
    for _ in range(N + 2):
        Q = bool_matmul(P, M)
        newQ = [[P[i][j] or Q[i][j] for j in range(N)] for i in range(N)]
        if newQ == P:
            break
        P = newQ
    out = set()
    for i in range(N):
        for j in range(N):
            if P[i][j]:
                out.add((i + 1, j + 1))
    return out


FORMULAS = {
    "f1": r"$A=\{1,2,3,4\},\quad R=\{(1,2),(2,3),(3,1),(2,4)\}\subseteq A\times A$",
    "f2": r"$r(R)=R\cup\Delta_A,\qquad \Delta_A=\{(a,a):a\in A\}$",
    "f3": r"$s(R)=R\cup R^{-1},\qquad R^{-1}=\{(b,a):(a,b)\in R\}$",
    "f4": r"$t(R)=R\cup R^{2}\cup R^{3}\cup\cdots=R^{+}$",
    "f5": r"$M_{R^{+}}=M\vee M^{2}\vee M^{3}\vee\cdots$  (Warshall)",
}
FORMULA_KEYS = ["f1", "f2", "f3", "f4", "f5"]
FORMULA_CN = ["基关系", "自反闭包", "对称闭包", "传递闭包", "可达矩阵"]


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


# ---------------- 文本工具 ----------------
def en_text(im, d, text, xy, size, fill, anchor=None, bold=False):
    f = ImageFont.truetype(FONT_EN_B if bold else FONT_EN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def cn_text(im, d, text, xy, size, fill, anchor=None):
    f = ImageFont.truetype(FONT_CN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def _text_layer(text, font_path, size, color):
    fnt = ImageFont.truetype(font_path, size)
    bb = ImageDraw.Draw(Image.new("RGB", (8, 8))).textbbox((0, 0), text, font=fnt)
    tw, th = bb[2] - bb[0] + 12, bb[3] - bb[1] + 12
    layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((6 - bb[0], 6 - bb[1]), text, font=fnt,
                               fill=color + (255,), anchor="lt")
    return layer


TITLE_LAYER = SUB_LAYER = WATER_LAYER = None


def init_layers():
    global TITLE_LAYER, SUB_LAYER, WATER_LAYER
    TITLE_LAYER = _text_layer("关系闭包", FONT_CN, 46, WHITE)
    SUB_LAYER = _text_layer("R E L A T I O N   C L O S U R E", FONT_EN, 15, CYAN)
    WATER_LAYER = _text_layer("AIMaker-Lab", FONT_EN, 16, DIMTEXT)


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


# ---------------- 时间线 ----------------
PHASES = [
    (0.0, 4.0,  "intro",      "关系 R 是 A×A 的有序对集合；闭包就是「含 R 且满足某性质」的最小关系。", 0),
    (4.0, 8.5,  "reflexive",  "自反闭包 r(R)=R∪Δ：给 1、2、3、4 每个结点各补一个自环。", 1),
    (8.5, 13.0, "symmetric",  "对称闭包 s(R)=R∪R⁻¹：每条有向边都补上一条反向边。", 2),
    (13.0, 19.0,"transitive", "传递闭包 t(R)=R∪R²∪R³∪…：只要有一条路，就直接连一条边；汇点 4 出不去。", 3),
    (19.0, 22.0,"outro",      "布尔矩阵 M∨M²∨M³∨… 就是 Warshall 可达矩阵；R⁺ 只保证传递，4 仍无自环。", 4),
]


def phase_at(t):
    for lo, hi, key, cap, hi_line in PHASES:
        if lo <= t < hi:
            return key, cap, hi_line
    return PHASES[-1][2], PHASES[-1][3], PHASES[-1][4]


def graph_state(t, key):
    """返回 (可见边[(i,j,color,kind)], 当前完整边集[(i,j)])。"""
    edges = []
    # 基关系 R：intro 阶段逐步揭示，之后常亮
    k_base = reveal_count(t, 1.0, 3.4, 4) if key == "intro" else 4
    for e in BASE_EDGES[:k_base]:
        edges.append((e[0], e[1], CYAN, "base"))
    cur = set(BASE_EDGES[:k_base])
    if key == "reflexive":
        k = reveal_count(t, 4.6, 7.4, 4)
        for e in LOOPS[:k]:
            edges.append((e[0], e[1], GOLD, "loop"))
            cur.add(e)
    elif key == "symmetric":
        k = reveal_count(t, 9.2, 12.2, 4)
        for e in SYM_EDGES[:k]:
            edges.append((e[0], e[1], RED, "sym"))
            cur.add(e)
    elif key in ("transitive", "outro"):
        k = reveal_count(t, 13.6, 18.2, 8)
        if key == "outro":
            k = 8
        for e in TRANS_NEW[:k]:
            col = GOLD if e[0] == e[1] else VIOLET
            edges.append((e[0], e[1], col, "trans"))
            cur.add(e)
    return edges, cur


def properties(cur):
    ref = all((i, i) in cur for i in range(1, N + 1))
    sym = all((j, i) in cur for i, j in cur)
    tra = all((i, k) in cur for (i, j) in cur for (_, k) in cur if j == _)
    return ref, sym, tra


# ---------------- 有向图几何 ----------------
NODES = {1: (300, 252), 2: (780, 252), 3: (300, 478), 4: (780, 478)}
R = 40

# 每条无向对的弯曲量（供正/反向分离）；同号 bend 因 perp 翻转自然分到两侧
BEND = {(1, 2): 52, (2, 3): 46, (3, 1): 52, (2, 4): 44}
LOOP_ANGLE = {1: -2.36, 2: -0.78, 3: 2.36, 4: 0.78}  # 各结点外侧


def bezier_points(p0, p1, bend, n=40):
    pa, pb = np.array(p0, float), np.array(p1, float)
    d = pb - pa
    L = np.hypot(d[0], d[1])
    if L < 1e-6:
        return [tuple(pa), tuple(pb)]
    u = d / L
    perp = np.array([-u[1], u[0]])
    start = pa + u * (R + 3)
    end = pb - u * (R + 3)
    ctrl = (start + end) / 2 + perp * bend
    pts = []
    for i in range(n + 1):
        s = i / n
        pt = (1 - s) ** 2 * start + 2 * (1 - s) * s * ctrl + s ** 2 * end
        pts.append((float(pt[0]), float(pt[1])))
    return pts, ctrl


def bend_for(i, j):
    if (i, j) in BEND:
        return BEND[(i, j)]
    if (j, i) in BEND:
        return BEND[(j, i)]
    return 44


def draw_arrow_head(d, pts, color, width):
    x1, y1 = pts[-1]
    x0, y0 = pts[-2]
    ang = math.atan2(y1 - y0, x1 - x0)
    head = 13
    a1 = ang + math.pi * 0.84
    a2 = ang - math.pi * 0.84
    d.polygon([(x1, y1),
               (x1 + head * math.cos(a1), y1 + head * math.sin(a1)),
               (x1 + head * math.cos(a2), y1 + head * math.sin(a2))], fill=color)
    d.line(pts, fill=color, width=width)


def self_loop_pts(node, a, n=44):
    cx, cy = node
    start = (cx + R * math.cos(a - 0.86), cy + R * math.sin(a - 0.86))
    end = (cx + R * math.cos(a + 0.86), cy + R * math.sin(a + 0.86))
    ctrl = (cx + R * 2.5 * math.cos(a), cy + R * 2.5 * math.sin(a))
    pts = []
    for i in range(n + 1):
        s = i / n
        pt = (1 - s) ** 2 * np.array(start) + 2 * (1 - s) * s * np.array(ctrl) + s ** 2 * np.array(end)
        pts.append((float(pt[0]), float(pt[1])))
    return pts, ctrl


def draw_edge(d, i, j, color, dashed=False):
    pts, ctrl = bezier_points(NODES[i], NODES[j], bend_for(i, j))
    if dashed:
        for s in range(0, len(pts) - 1, 8):
            d.line(pts[s:s + 5], fill=color, width=3)
        d.polygon([(pts[-1][0], pts[-1][1]),
                   (pts[-1][0] + 12 * math.cos(math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]) + 2.6),
                    pts[-1][1] + 12 * math.sin(math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]) + 2.6)),
                   (pts[-1][0] + 12 * math.cos(math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]) - 2.6),
                    pts[-1][1] + 12 * math.sin(math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]) - 2.6))], fill=color)
    else:
        draw_arrow_head(d, pts, color, 4)


def draw_loop(d, i, color):
    pts, ctrl = self_loop_pts(NODES[i], LOOP_ANGLE[i])
    draw_arrow_head(d, pts, color, 4)


def draw_graph(im, d, t, key):
    edges, cur = graph_state(t, key)
    # 先画自环，再画普通边，最后画结点
    for (i, j, col, kind) in edges:
        if i == j:
            draw_loop(d, i, col)
    for (i, j, col, kind) in edges:
        if i != j:
            draw_edge(d, i, j, col, dashed=(kind == "trans"))
    for i in range(1, N + 1):
        cx, cy = NODES[i]
        d.ellipse((cx - R - 5, cy - R - 5, cx + R + 5, cy + R + 5),
                  outline=blend(BG, GRID, 0.5), width=2)
        d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(24, 27, 32), outline=CYAN, width=3)
        en_text(None, d, str(i), (cx, cy), 32, WHITE, anchor="mm", bold=True)
    return cur


# ---------------- 布尔矩阵 ----------------
def draw_matrix(im, d, t, key, cur):
    ox, oy = 118, 600
    cell, gap = 50, 6
    lab = 32
    gx = ox + lab
    gy = oy + lab
    en_text(None, d, "BOOLEAN ADJACENCY  M[i][j]=1  iff  i→j", (ox, oy - 26), 15, DIMTEXT)
    # 列标签
    for j in range(1, N + 1):
        en_text(None, d, str(j), (gx + (j - 1) * (cell + gap) + cell // 2, gy - 18), 17, CYAN, anchor="mm", bold=True)
    for i in range(1, N + 1):
        en_text(None, d, str(i), (gx - 16, gy + (i - 1) * (cell + gap) + cell // 2), 17, CYAN, anchor="mm", bold=True)
    edges, _ = graph_state(t, key)
    added = {(i, j): col for (i, j, col, kind) in edges if kind != "base"}
    base_set = {(i, j) for (i, j, col, kind) in edges if kind == "base"}
    for i in range(1, N + 1):
        for j in range(1, N + 1):
            x = gx + (j - 1) * (cell + gap)
            y = gy + (i - 1) * (cell + gap)
            one = (i, j) in cur
            if one:
                col = added.get((i, j), CYAN)
                d.rounded_rectangle((x, y, x + cell, y + cell), radius=5,
                                    fill=blend(BG, col, 0.24), outline=col, width=2)
                en_text(None, d, "1", (x + cell // 2, y + cell // 2 - 1), 27, col, anchor="mm", bold=True)
            else:
                d.rounded_rectangle((x, y, x + cell, y + cell), radius=5,
                                    fill=(20, 22, 26), outline=(40, 44, 50), width=1)
                en_text(None, d, "0", (x + cell // 2, y + cell // 2 - 1), 23, (70, 76, 84), anchor="mm")


def draw_properties(im, d, cur):
    px, py = 470, 600
    en_text(None, d, "SATISFIED PROPERTIES", (px, py - 26), 15, DIMTEXT)
    ref, sym, tra = properties(cur)
    items = [("自反 reflexive", ref, GOLD), ("对称 symmetric", sym, RED), ("传递 transitive", tra, VIOLET)]
    yy = py + 4
    for label, ok, col in items:
        d.rounded_rectangle((px, yy, px + 400, yy + 62), radius=8,
                            fill=(20, 22, 26), outline=col if ok else (44, 48, 54), width=2 if ok else 1)
        if ok:
            d.ellipse((px + 16, yy + 19, px + 40, yy + 43), fill=blend(BG, GREEN, 0.3), outline=GREEN, width=2)
            en_text(None, d, "✓", (px + 28, yy + 30), 19, GREEN, anchor="mm", bold=True)
        else:
            d.ellipse((px + 16, yy + 19, px + 40, yy + 43), outline=(60, 64, 70), width=2)
            en_text(None, d, "×", (px + 28, yy + 30), 18, (86, 90, 96), anchor="mm")
        cn_text(None, d, label, (px + 54, yy + 31), 20, col if ok else DIMTEXT)
        yy += 74
    # 边数读数
    d.rounded_rectangle((px, yy + 2, px + 400, yy + 64), radius=8,
                        fill=(20, 22, 26), outline=GRID, width=1)
    cn_text(None, d, "当前有序对个数", (px + 16, yy + 12), 16, DIMTEXT)
    en_text(None, d, "|R'| = " + str(len(cur)), (px + 16, yy + 36), 22, WHITE, bold=True)


# ---------------- 公式链 ----------------
def draw_formula_chain(im, d, hi_line):
    fy = 900
    maxh = 34
    for i, fk in enumerate(FORMULA_KEYS):
        img = formula_img(fk)
        fw, fh = img.size
        maxw = W - 250
        sc = min(1.0, maxw / fw, maxh / fh)
        if sc < 1.0:
            img = img.resize((max(1, int(fw * sc)), max(1, int(fh * sc))), Image.LANCZOS)
        if i == hi_line:
            d.rounded_rectangle((62, fy - 3, W - 62, fy + maxh + 3), radius=6,
                                fill=(30, 32, 37), outline=(78, 82, 90), width=1)
            d.rectangle((62, fy - 3, 66, fy + maxh + 3), fill=CYAN)
        cn_text(None, d, FORMULA_CN[i], (86, fy + maxh // 2), 16,
                CYAN if i == hi_line else DIMTEXT, anchor="lm")
        im.paste(img, (int((W - img.size[0]) // 2 + 30), fy + (maxh - img.size[1]) // 2), img)
        fy += 38


# ---------------- 帧 ----------------
def render_frame(idx):
    t = idx / FPS
    key, cap, hi_line = phase_at(t)
    fade = min(1.0, t / 1.3)

    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    paste_faded(im, TITLE_LAYER, W // 2, 42, fade)
    paste_faded(im, SUB_LAYER, W // 2, 90, fade)
    ww, wh = WATER_LAYER.size
    paste_faded(im, WATER_LAYER, W - 14 - ww // 2, 42, fade)

    # 顶部图例
    en_text(None, d, "A = {1,2,3,4}", (86, 138), 17, CYAN, bold=True)
    en_text(None, d, "R = {(1,2),(2,3),(3,1),(2,4)}", (300, 138), 16, TEXT)
    en_text(None, d, "cycle 1→2→3→1 ;  sink 4", (760, 138), 15, DIMTEXT)

    cur = draw_graph(im, d, t, key)
    draw_matrix(im, d, t, key, cur)
    # intro 阶段边逐个揭示，单边会「真空传递」，属性徽章改为对整个基关系 R 求值，
    # 避免徽章在揭示过程中闪烁误导；其余阶段按当前可见边集求值。
    cur_props = set(BASE_EDGES) if key == "intro" else cur
    draw_properties(im, d, cur_props)
    draw_formula_chain(im, d, hi_line)

    # 底部讲述 + 进度条
    top = 1192
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((40, top + 12, W - 40, top + 14), fill=(48, 52, 58))
    d.rectangle((40, top + 12, 40 + int((W - 80) * idx / NFRAMES), top + 14), fill=CYAN)
    cn_text(im, d, cap, (W // 2, top + 34), 19, WHITE, anchor="mt")
    en_text(im, d, "SMALLEST RELATION CONTAINING R WITH THE DESIRED PROPERTY",
            (W // 2, top + 76), 13, DIMTEXT, anchor="mt")
    return im


def render_preview():
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i * (NFRAMES - 1) / 20)
        render_frame(idx).resize((W // 2, H // 2), Image.LANCZOS).save(
            os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21", out)


def render_full():
    ensure_formulas()
    init_layers()
    out = os.path.join(HERE, "rc_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-preset", "veryfast", "-crf", "20", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for idx in range(NFRAMES):
        proc.stdin.write(render_frame(idx).tobytes())
        if idx % 300 == 0:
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
