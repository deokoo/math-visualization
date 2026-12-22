# -*- coding: utf-8 -*-
"""
等价关系与划分 (Equivalence Relations and Partitions) — 风格 A 经典单主题公式链
以模 3 同余为具体例子：A={0..7}, a~b ⟺ a≡b (mod 3)，等价类 [0]={0,3,6}/[1]={1,4,7}/[2]={2,5}。
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.
视觉：固定公式链全程不动；只动元素节点高亮、关系矩阵笔画、等价类聚拢。
几何：上排元素环 + 中部 8×8 关系矩阵（块对角）+ 下部三色等价类盒。
无 Manim、无 LaTeX。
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
GRID = (48, 52, 58)
GRID_DIM = (34, 37, 42)
TEXT = (214, 219, 226)
DIMTEXT = (126, 132, 141)
CYAN = (74, 214, 200)
RED = (232, 96, 82)
GOLD = (240, 186, 84)
VIOLET = (172, 138, 226)
WHITE = (238, 240, 243)
GREEN = (116, 214, 140)

import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# ---------------- 等价关系数学（模 3 同余）----------------
A = list(range(8))                       # 元素 0..7
CLASSES = {0: [0, 3, 6], 1: [1, 4, 7], 2: [2, 5]}   # 等价类 [r] = {a : a≡r mod 3}
CLASS_COLOR = {0: CYAN, 1: GOLD, 2: VIOLET}


def cls(a):
    return a % 3


def related(a, b):
    return cls(a) == cls(b)


def rel_matrix():
    """8×8 关系矩阵：M[i][j]=1 当 i~j。块对角结构。"""
    return [[1 if related(i, j) else 0 for j in A] for i in A]


M = rel_matrix()

# ---------- 性质验证（穷举）----------
def check_reflexive():
    return all(related(a, a) for a in A)


def check_symmetric():
    return all(related(a, b) == related(b, a) for a in A for b in A)


def check_transitive():
    return all(not (related(a, b) and related(b, c)) or related(a, c)
               for a in A for b in A for c in A)


def check_partition():
    flat = [x for r in sorted(CLASSES) for x in CLASSES[r]]
    disjoint = all(not (set(CLASSES[i]) & set(CLASSES[j]))
                   for i in CLASSES for j in CLASSES if i < j)
    return sorted(flat) == A and disjoint


def equiv_count():
    """关系 R 中的有序对数量。"""
    return sum(sum(row) for row in M)


FORMULAS = {
    "f1": r"$a \sim b \Leftrightarrow a \equiv b \ (\mathrm{mod}\ 3)$",
    "f2": r"$\mathrm{reflexive}: \ \forall a \in A,\ a \sim a$",
    "f3": r"$\mathrm{symmetric}: \ a \sim b \Rightarrow b \sim a$",
    "f4": r"$\mathrm{transitive}: \ a \sim b \wedge b \sim c \Rightarrow a \sim c$",
    "f5": r"$A / {\sim} = \{[0],[1],[2]\}, \quad A = [0] \cup [1] \cup [2]$",
}
FORMULA_KEYS = ["f1", "f2", "f3", "f4", "f5"]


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


TITLE_LAYER = None
SUB_LAYER = None
WATER_LAYER = None


def init_layers():
    global TITLE_LAYER, SUB_LAYER, WATER_LAYER
    TITLE_LAYER = _text_layer("等价关系与划分", FONT_CN, 46, WHITE)
    SUB_LAYER = _text_layer("E Q U I V A L E N C E   R E L A T I O N S   &   P A R T I T I O N S", FONT_EN, 15, CYAN)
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


# ---------------- 时间线 ----------------
PHASES = [
    (0.0, 4.2,  "intro",     "把 0 到 7 按「除以 3 的余数」分类：余数相同就算有关系，记作 a ~ b。", 0),
    (4.2, 9.0,  "reflexive", "自反：每个元素都与自己有关系 a ~ a —— 矩阵主对角线全是 1。", 1),
    (9.0, 13.8, "symmetric", "对称：a ~ b 就有 b ~ a —— 关系矩阵关于主对角线对称。", 2),
    (13.8, 18.2,"transitive","传递：a ~ b 且 b ~ c 就有 a ~ c —— 矩阵呈三块对角。", 3),
    (18.2, 22.0,"partition", "等价类两两不交、并为全集：三个类拼回 A，这就是一个划分。", 4),
]


def phase_at(t):
    for lo, hi, key, cap, hi_line in PHASES:
        if lo <= t < hi:
            return key, cap, hi_line
    return PHASES[-1][2], PHASES[-1][3], PHASES[-1][4]


def phase_progress(t, key):
    """当前阶段内的归一化进度 [0,1]。"""
    for lo, hi, k, _, _ in PHASES:
        if k == key:
            return min(1.0, max(0.0, (t - lo) / (hi - lo)))
    return 1.0


# ---------------- 元素环几何 ----------------
NODE_X = [96 + i * 127 for i in range(8)]   # 8 个元素水平排布
NODE_Y = 292
NR = 30


def node_pos(i):
    return NODE_X[i], NODE_Y


# ---------------- 关系矩阵几何 ----------------
MAT_X0 = 372
MAT_Y0 = 440
CELL = 46
MAT_SIZE = CELL * 8


def cell_rect(i, j):
    return (MAT_X0 + j * CELL, MAT_Y0 + i * CELL,
            MAT_X0 + (j + 1) * CELL, MAT_Y0 + (i + 1) * CELL)


# ---------------- 等价类盒几何 ----------------
BOX_Y = 852
BOX_H = 92
BOX_W = 300
BOX_X = [70, 390, 710]   # 三个盒子


def draw_elements(im, d, key, p, hi_line):
    """上排元素环：intro 逐个点亮；各阶段按类着色 + 当前性质高亮。"""
    # 阶段标签
    en_text(None, d, "A = {0, 1, 2, 3, 4, 5, 6, 7}   |   a ~ b <=> a = b (mod 3)",
            (W // 2, 172), 17, CYAN, anchor="mt")
    cn_text(None, d, "同余的元素属于同一类，用同色标出",
            (W // 2, 200), 16, DIMTEXT, anchor="mt")

    # 元素节点
    for i in A:
        cx, cy = node_pos(i)
        col = CLASS_COLOR[cls(i)]
        # intro 阶段逐个显现
        appear = 1.0 if key != "intro" else smooth(p * 8 - i)
        if appear <= 0.02:
            continue
        # 高亮逻辑
        bright = False
        if key == "reflexive":
            bright = (i == int(p * 8) and p < 1.0)
        elif key == "transitive":
            bright = (i in (0, 3, 6))  # 传递链示例 0~3,3~6 => 0~6
        elif key == "partition":
            bright = True
        aa = int(255 * appear)
        if bright:
            for rr, al in [(NR + 16, 45), (NR + 8, 90)]:
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col + (al,))
        d.ellipse((cx - NR, cy - NR, cx + NR, cy + NR), fill=(22, 25, 29),
                  outline=col if appear > 0.5 else GRID, width=4 if bright else 2)
        en_text(None, d, str(i), (cx, cy - 3), 26, col if appear > 0.5 else DIMTEXT,
                anchor="mm", bold=True)
        # 余数小标
        en_text(None, d, "r=" + str(cls(i)), (cx, cy + NR + 16), 13,
                col if appear > 0.5 else DIMTEXT, anchor="mt")

    # 自反阶段：自环箭头
    if key == "reflexive":
        cur = min(7, int(p * 8))
        for i in range(cur + 1):
            cx, cy = node_pos(i)
            col = CLASS_COLOR[cls(i)]
            d.arc((cx - NR - 12, cy - NR - 30, cx + NR + 12, cy + NR + 30),
                  200, 340, fill=col, width=3)
        cx, cy = node_pos(cur)
        col = CLASS_COLOR[cls(cur)]
        # 自环箭头尖
        ax, ay = cx + NR + 2, cy - NR - 6
        d.polygon([(ax, ay), (ax + 12, ay - 3), (ax + 8, ay + 10)], fill=col)

    # 传递阶段：0~3, 3~6 => 0~6 三条弧
    if key == "transitive":
        def arc_between(i, j, col, width, dash=False):
            x1, y1 = node_pos(i)
            x2, y2 = node_pos(j)
            top = y1 - NR - 20 - (abs(j - i) - 1) * 10
            pts = []
            for s in np.linspace(0, 1, 40):
                xx = x1 + (x2 - x1) * s
                yy = (1 - s) ** 2 * (y1 - NR) + 2 * (1 - s) * s * (top - NR) + s ** 2 * (y2 - NR)
                pts.append((xx, yy))
            if dash:
                for k in range(0, len(pts) - 1, 6):
                    d.line(pts[k:k + 4], fill=col, width=width)
            else:
                d.line(pts, fill=col, width=width)
            # 箭头
            ex, ey = pts[-1]
            px, py = pts[-3]
            ang = math.atan2(ey - py, ex - px)
            d.polygon([(ex, ey),
                       (ex + 12 * math.cos(ang + 0.5), ey + 12 * math.sin(ang + 0.5)),
                       (ex + 12 * math.cos(ang - 0.5), ey + 12 * math.sin(ang - 0.5))], fill=col)

        sub = min(1.0, p * 3)
        if sub > 0.0:
            arc_between(0, 3, CYAN, 4)
        if sub > 0.33:
            arc_between(3, 6, CYAN, 4)
        if sub > 0.66:
            arc_between(0, 6, GOLD, 5, dash=True)
        if sub > 0.66:
            cn_text(None, d, "0~3、3~6 传递出 0~6", (W // 2, 360), 18, GOLD, anchor="mt")


def draw_matrix(im, d, key, p, hi_line):
    """中部 8×8 关系矩阵：块对角；各阶段高亮对应性质。"""
    en_text(None, d, "RELATION MATRIX  M[i][j] = 1  iff  i ~ j",
            (W // 2, 386), 16, DIMTEXT, anchor="mt")

    # 行/列标签
    for i in A:
        en_text(None, d, str(i), (MAT_X0 - 20, MAT_Y0 + i * CELL + CELL // 2), 16,
                DIMTEXT, anchor="rm")
        en_text(None, d, str(i), (MAT_X0 + i * CELL + CELL // 2, MAT_Y0 - 18), 16,
                DIMTEXT, anchor="mb")

    # 单元格
    for i in A:
        for j in A:
            x0, y0, x1, y1 = cell_rect(i, j)
            on = M[i][j] == 1
            col = CLASS_COLOR[cls(i)]
            fill = (24, 27, 31)
            outline = GRID_DIM
            wid = 1
            mark = False
            if on:
                fill = (col[0] // 5 + 14, col[1] // 5 + 14, col[2] // 5 + 14)
                outline = tuple(c // 2 + 30 for c in col)
                wid = 2
                mark = True
            # 阶段高亮覆盖
            if key == "reflexive" and i == j:
                if p * 8 >= i:
                    fill = (col[0] // 2, col[1] // 2, col[2] // 2)
                    outline = col
                    wid = 3
            if key == "symmetric" and i < j and on:
                pair_idx = sum(1 for a in A for b in A if a < b and M[a][b] and
                               (a, b) < (i, j))
                if p * 7 >= pair_idx:
                    for (ri, rj) in ((i, j), (j, i)):
                        rx0, ry0, rx1, ry1 = cell_rect(ri, rj)
                        d.rectangle((rx0, ry0, rx1, ry1), fill=(col[0] // 2, col[1] // 2, col[2] // 2),
                                    outline=col, width=3)
                    mark = False
            if key == "transitive" and on:
                fill = (col[0] // 2, col[1] // 2, col[2] // 2)
                outline = col
                wid = 3
            d.rectangle((x0, y0, x1, y1), fill=fill, outline=outline, width=wid)
            if mark and key not in ("symmetric", "transitive"):
                d.ellipse((x0 + CELL // 2 - 5, y0 + CELL // 2 - 5,
                           x0 + CELL // 2 + 5, y0 + CELL // 2 + 5), fill=col)

    # 对角线参考线（对称阶段）
    if key == "symmetric":
        d.line([(MAT_X0, MAT_Y0), (MAT_X0 + MAT_SIZE, MAT_Y0 + MAT_SIZE)],
               fill=GOLD + (150,), width=2)

    # 块对角框（传递阶段）
    if key == "transitive":
        for r in sorted(CLASSES):
            idxs = CLASSES[r]
            lo = min(idxs)
            hi = max(idxs)
            col = CLASS_COLOR[r]
            x0 = MAT_X0 + lo * CELL - 4
            x1 = MAT_X0 + (hi + 1) * CELL + 4
            y0 = MAT_Y0 + lo * CELL - 4
            y1 = MAT_Y0 + (hi + 1) * CELL + 4
            d.rectangle((x0, y0, x1, y1), outline=col, width=3)


def draw_partition(im, d, key, p):
    """下部三色等价类盒：partition 阶段逐个聚拢。"""
    en_text(None, d, "EQUIVALENCE CLASSES / PARTITION",
            (W // 2, BOX_Y - 26), 16, DIMTEXT, anchor="mb")
    for bi, r in enumerate(sorted(CLASSES)):
        col = CLASS_COLOR[r]
        x0 = BOX_X[bi]
        box = (x0, BOX_Y, x0 + BOX_W, BOX_Y + BOX_H)
        appear = 1.0 if key == "partition" else 0.45
        if key == "partition":
            appear = smooth(p * 3 - bi)
        if appear <= 0.02:
            continue
        d.rounded_rectangle(box, radius=10, fill=(22, 25, 29),
                            outline=col if appear > 0.6 else GRID_DIM,
                            width=3 if appear > 0.6 else 1)
        # 盒标题 [r]
        en_text(None, d, "[" + str(r) + "]", (x0 + 16, BOX_Y + 12), 22,
                col if appear > 0.6 else DIMTEXT, anchor="lt", bold=True)
        # 元素
        elems = "  ".join(str(x) for x in CLASSES[r])
        en_text(None, d, elems, (x0 + BOX_W // 2, BOX_Y + BOX_H - 20), 24,
                col if appear > 0.6 else DIMTEXT, anchor="mb", bold=True)


def draw_formula_chain(im, d, hi_line):
    fy = 968
    maxh = 38
    for i, fk in enumerate(FORMULA_KEYS):
        img = formula_img(fk)
        fw, fh = img.size
        maxw = W - 120
        sc = min(1.0, maxw / fw, maxh / fh)
        if sc < 1.0:
            img = img.resize((max(1, int(fw * sc)), max(1, int(fh * sc))), Image.LANCZOS)
        if i == hi_line:
            d.rounded_rectangle((52, fy - 3, W - 52, fy + maxh + 3), radius=6,
                                fill=(30, 32, 37), outline=(70, 74, 82), width=1)
        im.paste(img, (int((W - img.size[0]) // 2), fy + (maxh - img.size[1]) // 2), img)
        fy += 42


def render_frame(idx):
    t = idx / FPS
    key, cap, hi_line = phase_at(t)
    p = phase_progress(t, key)

    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.4)
    paste_faded(im, TITLE_LAYER, W // 2, 42, fade)
    paste_faded(im, SUB_LAYER, W // 2, 90, fade)
    ww, wh = WATER_LAYER.size
    paste_faded(im, WATER_LAYER, W - 14 - ww // 2, 42, fade)

    draw_elements(im, d, key, p, hi_line)
    draw_matrix(im, d, key, p, hi_line)
    draw_partition(im, d, key, p)
    draw_formula_chain(im, d, hi_line)

    # 底部讲述 + 进度条
    top = 1192
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((40, top + 12, W - 40, top + 14), fill=(48, 52, 58))
    d.rectangle((40, top + 12, 40 + int((W - 80) * idx / NFRAMES), top + 14), fill=CYAN)
    cn_text(im, d, cap, (W // 2, top + 32), 19, WHITE, anchor="mt")
    en_text(im, d, "AN EQUIVALENCE RELATION EXACTLY INDUCES A PARTITION",
            (W // 2, top + 76), 12, DIMTEXT, anchor="mt")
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
    out = os.path.join(HERE, "equiv_silent.mp4")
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
