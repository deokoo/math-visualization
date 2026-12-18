#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""谓词逻辑与量词 (Predicate Logic & Quantifiers) —— 风格 B 离散豁免版

离散主题遇 B：保留 B 的暗底质感 / 青红边缘 / 琥珀临界线 / 极简排版 / 缓慢平滑运动，
主体换成该主题的离散几何图示（论域点阵、扫描线、德摩根取反、量词顺序网格），不套连续曲面。

论域 D={1,2,3,4,5}，P(x)="x 为偶数"：
  ∀x P(x) 假（反例 1,3,5）； ∃x P(x) 真（见证 2,4）
  ¬(∀x P(x)) ≡ ∃x(¬P(x))   ;   ¬(∃x P(x)) ≡ ∀x(¬P(x))
  顺序陷阱 T(x,y)=x+y=6： ∀x∃y 真（每行恰一点）； ∃y∀x 假（无整列）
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
BG = (18, 17, 16)          # #121110 暖调暗底
PANEL = (24, 23, 22)
GRID = (70, 68, 64)
GRID_DIM = (48, 47, 45)
TEXT = (232, 228, 218)
DIM = (120, 118, 112)
CYAN = (78, 214, 200)
CYAN_DIM = (44, 120, 116)
RED = (234, 104, 88)
RED_DIM = (126, 62, 56)
AMBER = (224, 156, 88)     # 琥珀临界线
GOLD = (240, 212, 150)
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

# ---------------- 数学 ----------------
D = [1, 2, 3, 4, 5]
P = {1: False, 2: True, 3: False, 4: True, 5: False}
WITNESS = [2, 4]
COUNTER = [1, 3, 5]

FORMULAS = {
    "f0": r"$D=\{1,2,3,4,5\},\qquad P(x):\ x\ \mathrm{is\ even}$",
    "f1": r"$\forall x\in D,\ P(x)$  (every point true)",
    "f2": r"$\exists x\in D,\ P(x)$  (one witness)",
    "f3": r"$\neg(\forall x\,P(x))\ \equiv\ \exists x\,(\neg P(x))$",
    "f4": r"$\neg(\exists x\,P(x))\ \equiv\ \forall x\,(\neg P(x))$",
    "f5": r"$\forall x\,\exists y\ (x+y=6)\ \ne\ \exists y\,\forall x\ (x+y=6)$",
    # 徽章用 mathtext（微软雅黑缺 ∀∃¬≡↔ 字形，必须走 DejaVu）
    "bf": r"$\forall x\,P(x)=\mathrm{False}$",
    "bt": r"$\exists x\,P(x)=\mathrm{True}$",
    "bd1": r"$\neg\forall\ \Longleftrightarrow\ \exists\neg$",
    "bd2": r"$\neg\exists\ \Longleftrightarrow\ \forall\neg$",
    "bo1": r"$\forall x\exists y\ :\ \mathrm{True}$",
    "bo2": r"$\exists y\forall x\ :\ \mathrm{False}$",
}
FORMULA_KEYS = ["f0", "f1", "f2", "f3", "f4", "f5"]


def fonts():
    if not CN_F:
        for px in (46, 30, 26, 23, 21, 20, 19, 17, 15):
            CN_F[px] = ImageFont.truetype(FONT_CN, px)
        for px in (26, 21, 19, 18, 17, 16, 15, 14, 12):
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
    return min(total, int((t - t0) / (t1 - t0) * total))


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
    TITLE = _text_layer("谓词逻辑与量词", FONT_CN, 46, WHITE)
    SUB = _text_layer("P R E D I C A T E   L O G I C   /   Q U A N T I F I E R S", FONT_EN, 15, CYAN)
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
    fig.savefig(path, dpi=320, bbox_inches="tight", pad_inches=0.02,
                transparent=True)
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
        # 纯白源图染成主题 TEXT 色
        a = im.getchannel("A")
        solid = Image.new("RGBA", im.size, (*TEXT, 255))
        solid.putalpha(a)
        _FIMG[key] = solid
    return _FIMG[key]


def draw_formula(im, d, key, cy=182, maxh=42):
    img = formula_img(key)
    fw, fh = img.size
    maxw = W - 220
    sc = min(1.0, maxw / fw, maxh / fh)
    if sc < 1.0:
        img = img.resize((max(1, int(fw * sc)), max(1, int(fh * sc))), Image.LANCZOS)
    x = (W - img.size[0]) // 2
    y = int(cy - img.size[1] / 2)
    im.paste(img, (x, y), img)
    return img.size


# ---------------- 时间线 ----------------
PHASES = [
    (0.0, 4.0,  "intro",    "论域 D={1,2,3,4,5}，谓词 P(x)=「x 为偶数」：P(2)、P(4) 为真。", "f0"),
    (4.0, 8.5,  "forall",   "全称量词：逐点检查，只要出现一个反例（1 不是偶数），全称即为假。", "f1"),
    (8.5, 13.0, "exists",   "存在量词：只要找到一个见证（2 是偶数），存在命题即成立。", "f2"),
    (13.0, 17.5,"duality",  "量词否定对偶：否定全称等于存在反例，否定存在等于全是反例——否定穿过量词时二者互换。", "f3"),
    (17.5, 22.0,"order",    "顺序不可交换：对每个 x 都能找到 y（每行一点）为真；但找不到一个 y 管住所有 x（无整列）为假。", "f5"),
]


def phase_at(t):
    for lo, hi, key, cap, fk in PHASES:
        if lo <= t < hi:   # 按结束时间判定（隐藏 bug 警示：不可用开始时间）
            return key, cap, fk
    return PHASES[-1][2], PHASES[-1][3], PHASES[-1][4]


# ---------------- 图示组件 ----------------
DOT_X = [160, 350, 540, 730, 920]
DOT_Y = 480
DOT_R = 42


def draw_dot(d, x, y, r, state, label=None, show_val=False):
    """state: 'off' 暗 / 'true' 青 / 'false' 红"""
    if state == "off":
        d.ellipse((x - r, y - r, x + r, y + r), outline=GRID, width=2)
        if label is not None:
            en(d, (x, y), str(label), 21, DIM, bold=True)
    elif state == "true":
        d.ellipse((x - r, y - r, x + r, y + r), fill=blend(BG, CYAN, 0.20),
                  outline=CYAN, width=3)
        if label is not None:
            en(d, (x, y - 2), str(label), 21, CYAN, bold=True)
        # 青勾
        d.line([(x - 13, y + r + 20), (x - 3, y + r + 30), (x + 16, y + r + 8)],
               fill=CYAN, width=3)
    else:  # false
        d.ellipse((x - r, y - r, x + r, y + r), fill=blend(BG, RED, 0.18),
                  outline=RED, width=3)
        if label is not None:
            en(d, (x, y - 2), str(label), 21, RED, bold=True)
        # 红叉
        d.line([(x - 12, y + r + 12), (x + 12, y + r + 36)], fill=RED, width=3)
        d.line([(x + 12, y + r + 12), (x - 12, y + r + 36)], fill=RED, width=3)
    if show_val:
        v = "T" if state == "true" else ("F" if state == "false" else "?")
        c = CYAN if state == "true" else (RED if state == "false" else DIM)
        en(d, (x, y - r - 26), v, 16, c, bold=(state != "off"))


def rule(im, d, y, color=AMBER, alpha_line=True):
    d.line([(90, y), (W - 90, y)], fill=color, width=2 if alpha_line else 1)


def badge(d, x, y, text, ok_state, w=250, h=56, fkey=None, im=None):
    col = CYAN if ok_state else RED
    dim = CYAN_DIM if ok_state else RED_DIM
    d.rounded_rectangle((x - w // 2, y - h // 2, x + w // 2, y + h // 2),
                        radius=10, fill=blend(BG, dim, 0.20), outline=col, width=2)
    if fkey:
        # 用 mathtext 图渲染含 ∀∃¬ 的公式徽章（DejaVu 有字形）
        img = formula_img(fkey)
        fw, fh = img.size
        sc = min(1.0, (w - 40) / fw, (h - 16) / fh)
        img = img.resize((max(1, int(fw * sc)), max(1, int(fh * sc))), Image.LANCZOS)
        im.paste(img, (int(x - img.size[0] / 2), int(y - img.size[1] / 2)), img)
    else:
        cn(d, (x, y), text, 21, col)


def draw_intro(im, d, t):
    k = reveal_count(t, 0.9, 3.4, 5)
    en(d, (W // 2, 300), "P(x) :  x  is  even", 21, CYAN, bold=True)
    for i, xv in enumerate(D):
        st = "true" if P[xv] else "false"
        draw_dot(d, DOT_X[i], DOT_Y, DOT_R, st if i < k else "off",
                 label=xv, show_val=(i < k))
    if k >= 5:
        en(d, (W // 2, 665), "witness {2,4}  /  counterexample {1,3,5}", 16, DIM)
    cn(d, (W // 2, 780), "论域 D = {1,2,3,4,5}  ·  五个点逐一判定", 20, CYAN)


def draw_forall(im, d, t):
    # 扫描线 4.6 -> 7.4，扫过 5 个点
    sx = 90 + (W - 180) * smooth((t - 4.6) / (7.4 - 4.6))
    en(d, (W // 2, 300), "scan every point : all must be true", 18, DIM)
    for i, xv in enumerate(D):
        if DOT_X[i] < sx:
            st = "true" if P[xv] else "false"
        else:
            st = "off"
        draw_dot(d, DOT_X[i], DOT_Y, DOT_R, st, label=xv, show_val=(st != "off"))
    # 扫描线
    sx_i = int(np.clip(sx, 90, W - 90))
    d.line([(sx_i, 360), (sx_i, 600)], fill=AMBER, width=2)
    d.polygon([(sx_i - 7, 360), (sx_i + 7, 360), (sx_i, 374)], fill=AMBER)
    # 反例出现即显示结论
    first_bad_x = DOT_X[0]
    if sx > first_bad_x + 10:
        a = smooth((sx - first_bad_x - 10) / 60)
        rule(im, d, 700, blend(BG, AMBER, a))
        cn(d, (W // 2, 726), "出现反例 1 → 全称不成立", 21, blend(BG, RED, a))
        badge(d, W // 2, 800, "", False, w=340, h=56, fkey="bf", im=im)


def draw_exists(im, d, t):
    # 扫描到第一个见证 2（DOT_X[1]=350）即停
    end = DOT_X[1] + 40
    sx = 90 + (end - 90) * smooth((t - 8.9) / (11.4 - 8.9))
    en(d, (W // 2, 300), "search for a single witness", 18, DIM)
    for i, xv in enumerate(D):
        if DOT_X[i] < sx:
            st = "true" if P[xv] else "false"
        else:
            st = "off"
        draw_dot(d, DOT_X[i], DOT_Y, DOT_R, st, label=xv, show_val=(st != "off"))
    sx_i = int(np.clip(sx, 90, W - 90))
    d.line([(sx_i, 360), (sx_i, 600)], fill=AMBER, width=2)
    d.polygon([(sx_i - 7, 360), (sx_i + 7, 360), (sx_i, 374)], fill=AMBER)
    if sx > DOT_X[1] - 10:
        a = smooth((sx - DOT_X[1] + 10) / 60)
        rule(im, d, 700, blend(BG, AMBER, a))
        cn(d, (W // 2, 726), "找到见证 2 → 存在成立", 21, blend(BG, CYAN, a))
        badge(d, W // 2, 800, "", True, w=340, h=56, fkey="bt", im=im)


def draw_square(d, x, y, s, val, label=None):
    col = CYAN if val else RED_DIM
    fill = blend(BG, CYAN, 0.22) if val else BG
    d.rounded_rectangle((x - s // 2, y - s // 2, x + s // 2, y + s // 2),
                        radius=8, fill=fill, outline=col, width=2)
    if val:
        d.line([(x - 12, y), (x - 3, y + 10), (x + 14, y - 12)], fill=CYAN, width=3)
    else:
        d.line([(x - 10, y - 10), (x + 10, y + 10)], fill=RED_DIM, width=2)
        d.line([(x + 10, y - 10), (x - 10, y + 10)], fill=RED_DIM, width=2)
    if label is not None:
        en(d, (x, y - s // 2 - 18), str(label), 14, DIM)


def draw_duality(im, d, t):
    first = 13.0 <= t < 15.25
    en(d, (W // 2, 296), "negation passes through the quantifier", 17, DIM)
    xs = [200, 380, 560, 740, 920]
    # 上排 P(x)，下排 ¬P(x)
    en(d, (110, 400), "P(x)", 18, CYAN, anchor="lm")
    en(d, (110, 560), "¬P(x)", 18, AMBER, anchor="lm")
    # 取反进度
    flip = reveal_count(t, 14.4 if first else 16.7, 15.1 if first else 17.4, 5)
    for i, xv in enumerate(D):
        draw_square(d, xs[i], 400, 56, P[xv], xv)
        neg = (not P[xv]) if i < flip else P[xv]
        draw_square(d, xs[i], 560, 56, neg, None)
    # 两条对偶式，逐条点亮
    if first:
        rule(im, d, 660, AMBER)
        cn(d, (W // 2, 686), "全称命题的否定  ≡  存在一个反例", 21, WHITE)
        cn(d, (W // 2, 726), "上方 P(x) 逐点取反得到下方 ¬P(x)", 17, CYAN)
        badge(d, W // 2, 800, "", True, w=320, h=56, fkey="bd1", im=im)
    else:
        rule(im, d, 660, AMBER)
        cn(d, (W // 2, 686), "存在命题的否定  ≡  每一个点都是反例", 21, WHITE)
        cn(d, (W // 2, 726), "否定穿过量词时，全称与存在互换", 17, CYAN)
        badge(d, W // 2, 800, "", True, w=320, h=56, fkey="bd2", im=im)


def draw_order(im, d, t):
    # 5×5 网格，T(x,y)=x+y=6 反对角线
    cx, cy, cell = 540, 540, 108
    x0 = cx - 2 * cell
    y0 = cy + 2 * cell
    en(d, (W // 2, 292), "T(x,y) = x + y = 6", 21, CYAN, bold=True)
    for r in range(5):
        yy = y0 - r * cell
        d.line([(x0 - cell // 2, yy), (x0 + 4 * cell + cell // 2, yy)],
               fill=GRID_DIM, width=1)
    for c in range(5):
        xx = x0 + c * cell
        d.line([(xx, y0 - 4 * cell - cell // 2), (xx, y0 + cell // 2)],
               fill=GRID_DIM, width=1)
    for i in range(5):
        en(d, (x0 + i * cell, y0 + 34), str(i + 1), 14, DIM)
        en(d, (x0 - cell // 2 - 22, y0 - i * cell), str(i + 1), 14, DIM)
    # 目标点
    pts = [(x0 + (x - 1) * cell, y0 - (y - 1) * cell)
           for x in D for y in D if x + y == 6]
    for (px, py) in pts:
        d.ellipse((px - 11, py - 11, px + 11, py + 11), fill=CYAN,
                  outline=WHITE, width=1)
    # 行扫描 ∀∃：17.9 -> 19.6
    if t >= 17.9:
        row_progress = smooth((t - 17.9) / (19.6 - 17.9))
        ri = min(4, int(row_progress * 5))
        yy = y0 - ri * cell
        d.rounded_rectangle((x0 - cell // 2 - 3, yy - 26,
                             x0 + 4 * cell + cell // 2 + 3, yy + 26),
                            radius=6, outline=CYAN, width=2)
        badge(d, 250, 840, "", True, w=300, h=52, fkey="bo1", im=im)
        if t >= 19.6:
            # 列扫描 ∃∀：19.8 -> 21.3
            col_progress = smooth((t - 19.8) / (21.3 - 19.8))
            ci = min(4, int(col_progress * 5))
            xx = x0 + ci * cell
            d.rounded_rectangle((xx - 26, y0 - 4 * cell - cell // 2 - 3,
                                 xx + 26, y0 + cell // 2 + 3),
                                radius=6, outline=RED, width=2)
            badge(d, 830, 840, "", False, w=300, h=52, fkey="bo2", im=im)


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

    # 阶段小标 + 主公式（独占一行）
    stages = ["01 / DOMAIN & PREDICATE", "02 / UNIVERSAL", "03 / EXISTENTIAL",
              "04 / NEGATION & DUALITY", "05 / ORDER MATTERS"]
    si = ["intro", "forall", "exists", "duality", "order"].index(key)
    en(d, (90, 140), stages[si], 15, AMBER, anchor="lm")
    draw_formula(im, d, fk, cy=186, maxh=42)

    if key == "intro":
        draw_intro(im, d, t)
    elif key == "forall":
        draw_forall(im, d, t)
    elif key == "exists":
        draw_exists(im, d, t)
    elif key == "duality":
        draw_duality(im, d, t)
    else:
        draw_order(im, d, t)

    # 底部讲述 + 进度条
    top = 1192
    d.rectangle((0, top, W, H), fill=(22, 21, 20))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((40, top + 14, W - 40, top + 16), fill=(56, 54, 50))
    d.rectangle((40, top + 14, 40 + int((W - 80) * idx / NFRAMES), top + 16), fill=AMBER)
    cn(d, (W // 2, top + 40), cap, 19, WHITE)
    en(d, (W // 2, top + 84), "QUANTIFIERS  /  SCOPE  /  DUALITY  /  ORDER", 12, DIM)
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
    out = os.path.join(HERE, "pq_silent.mp4")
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
    else:
        render_full()
