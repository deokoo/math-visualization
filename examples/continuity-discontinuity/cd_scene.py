#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""函数的连续性与间断点图鉴 —— 风格 B 实心曲面复刻

核心视觉隐喻：把一元函数 f(x) 沿 y 方向铺展成一张实心地形曲面。
  连续 = 一整张无撕裂的曲面；
  可去间断 = 曲面缺一个点（补上即愈合）；
  跳跃间断 = 一道竖直陡崖；
  无穷间断 = 冲天尖峰与坠渊，被竖直渐近线劈开；
  振荡间断 = 无限密集的褶皱。

风格 B 铁律：逐格朗伯着色实心渐变曲面 + 1px 极细网格(alpha 0.09~0.22)
  + 暗琥珀等高线 9 层 + 曲面持续旋转 6.3°/s + 极简排版。
1080x1350 / 30fps / 22s，numpy+PIL 逐帧，无 Manim、无 LaTeX。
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

A = 0.2
XMIN, XMAX = -1.2, 1.2
YMIN, YMAX = -1.1, 1.1

HERE = os.path.dirname(os.path.abspath(__file__))
FORM = os.path.join(HERE, "formulas")
os.makedirs(FORM, exist_ok=True)

# ---------------- 颜色 ----------------
BG = (16, 17, 19)
GRID = (44, 48, 54)
TEXT = (214, 219, 226)
DIMTEXT = (126, 132, 141)
CYAN = (74, 214, 200)
RED = (232, 96, 82)
AMBER = (240, 186, 84)
AMBER_DIM = (182, 114, 82)
WHITE = (238, 240, 243)
MINT_LO = np.array((56, 136, 132), dtype=float)
MINT_HI = np.array((206, 240, 228), dtype=float)

_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# ---------------- 数学 ----------------
def f_cont(x):
    return 0.32 * np.sin(1.8 * x) + 0.10 * x


def f_rem(x):
    return x + A


def f_jump(x):
    return -0.45 + 1.30 / (1.0 + np.exp(-(x - A) / 0.012))


def f_inf(x):
    return np.clip(0.22 / (x - A), -1.45, 1.45)


def f_osc(x):
    return 0.42 * np.sin(1.0 / (x - A)) * np.exp(-0.15 * np.abs(x - A))


FUNCS = {"continuous": f_cont, "removable": f_rem,
         "jump": f_jump, "infinite": f_inf, "oscillatory": f_osc}
GAP = {"continuous": 0.0, "removable": 0.045,
       "jump": 0.0, "infinite": 0.028, "oscillatory": 0.026}

# ---------------- 分镜（严格按结束时间 t < p[2] 判定） ----------------
PHASES = [
    ("continuous",  0.0,  4.0, "p1", "CONTINUOUS",
     "连续：整张地形没有裂缝，x 逼近 0.2 时高度也逼近 f(0.2)"),
    ("removable",   4.0,  8.0, "p2", "REMOVABLE",
     "可去间断：曲面只缺一个点，极限 0.4 存在，补上这一点就愈合"),
    ("jump",        8.0, 12.0, "p3", "JUMP",
     "跳跃间断：左右两侧高度差 1.30，地形在这里撕成一道陡崖"),
    ("infinite",   12.0, 16.0, "p4", "INFINITE",
     "无穷间断：逼近 0.2 时一侧冲天、一侧坠渊，渐近线把曲面劈开"),
    ("oscillatory",16.0, 19.0, "p5", "ESSENTIAL",
     "振荡间断：越靠近 0.2 褶皱越密，取值在负 0.42 与 0.42 间永不停歇"),
    ("outro",      19.0, 22.0, "p6", "EPSILON - DELTA",
     "连续说的正是：只要 x 足够近，曲面高度就足够近，没有撕裂"),
]

FORMULAS = {
    "p1": r"$f:\ \lim_{x\to x_0}f(x)=f(x_0)$",
    "p2": r"$f(x)=\frac{x^2-0.04}{x-0.2}=x+0.2,\quad x\neq 0.2$",
    "p3": r"$\lim_{x\to a^-}f(x)=-0.45,\quad \lim_{x\to a^+}f(x)=0.85$",
    "p4": r"$f(x)=\frac{0.22}{x-0.2},\quad \lim_{x\to 0.2^+}f=+\infty$",
    "p5": r"$f(x)=\sin\frac{1}{x-0.2},\quad \lim_{x\to 0.2}f\ \mathrm{does\ not\ exist}$",
    "p6": r"$\forall\varepsilon>0\ \exists\delta>0:\ |x-x_0|<\delta\ \Rightarrow\ |f(x)-f(x_0)|<\varepsilon$",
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


def phase_at(t):
    for p in PHASES:
        if t < p[2]:
            return p
    return PHASES[-1]


# ---------------- 文本工具 ----------------
def en_text(d, text, xy, size, fill, anchor=None, bold=False):
    f = ImageFont.truetype(FONT_EN_B if bold else FONT_EN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def cn_text(d, text, xy, size, fill, anchor=None):
    f = ImageFont.truetype(FONT_CN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def _text_layer(text, font_path, size, color):
    fnt = ImageFont.truetype(font_path, size)
    bb = ImageDraw.Draw(Image.new("RGB", (8, 8))).textbbox((0, 0), text, font=fnt)
    tw, th = bb[2] - bb[0] + 12, bb[3] - bb[1] + 12
    layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((6 - bb[0], 6 - bb[1]), text, font=fnt, fill=color)
    return layer


def paste_faded(im, layer, cx, top, fade):
    if fade <= 0.01:
        return
    a = layer.getchannel("A")
    if fade < 0.999:
        a = a.point(lambda p: int(p * fade))
    tmp = layer.copy()
    tmp.putalpha(a)
    im.alpha_composite(tmp, (int(cx - tmp.width / 2), int(top)))


def make_bg():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2)
    a = np.clip((r - 0.35) * 62.0, 0.0, 38.0).astype(np.uint8)
    vig = np.zeros((H, W, 4), dtype=np.uint8)
    vig[..., 3] = a
    im = Image.new("RGBA", (W, H), (*BG, 255))
    im.alpha_composite(Image.fromarray(vig, mode="RGBA"))
    return im


BG_IMG = None
TITLE_LAYER = None
SUB_LAYER = None
WATER_LAYER = None


def init_layers():
    global TITLE_LAYER, SUB_LAYER, WATER_LAYER
    TITLE_LAYER = _text_layer("函数的连续性与间断点图鉴", FONT_CN, 44, (*TEXT, 255))
    SUB_LAYER = _text_layer("C O N T I N U I T Y   /   D I S C O N T I N U I T I E S",
                            FONT_EN, 16, (*CYAN, 255))
    WATER_LAYER = _text_layer("AIMaker-Lab", FONT_EN, 15, (*DIMTEXT, 255))


# ---------------- 曲面渲染 ----------------
CX, CY, SW, SH = 540.0, 730.0, 800.0, 560.0
SX = SW / 2.75
SY = SH / 2.75
BASE_Z = -0.80
NX, NY = 52, 26
XS = np.linspace(XMIN, XMAX, NX)
YS = np.linspace(YMIN, YMAX, NY)
Y_RIPPLE = 0.075


def y_wave(y):
    """轻微 y 向起伏：避免柱面旋转到侧向时压成一条线，同时不破坏断层语义。"""
    return Y_RIPPLE * np.sin(1.25 * y)


def z_mix(kind, prev, t):
    """阶段切换 0.5s 内平滑变形，避免形态跳变。"""
    f0 = FUNCS[prev] if prev in FUNCS else FUNCS["continuous"]
    f1 = FUNCS.get(kind, FUNCS["continuous"])
    v0 = f0(XS)
    v1 = f1(XS)
    # t - 阶段起点
    p0 = next(p[1] for p in PHASES if p[0] == kind)
    s = float(np.clip((t - p0) / 0.50, 0.0, 1.0))
    s = s * s * (3.0 - 2.0 * s)
    return (1.0 - s) * v0 + s * v1


def draw_surface(im, kind, fx, t, alpha=255):
    """风格 B：朗伯着色实心曲面 + 1px 极细网格 + 9 层暗琥珀等高线。"""
    d = ImageDraw.Draw(im, "RGBA")
    ang = -0.45 + 0.11 * t          # 6.3°/s 持续旋转
    ca, sa = math.cos(ang), math.sin(ang)
    gap = GAP.get(kind, 0.0)

    def proj(x, y, z):
        X = x * ca - y * sa
        Y = x * sa + y * ca
        return (CX + X * SX, CY + Y * SY * 0.46 - z * SH * 0.36)

    # 1) 悬浮底面：菱形边框 + 淡中线 + 9 层暗琥珀等高线
    corners = [proj(XMIN, YMIN, BASE_Z), proj(XMAX, YMIN, BASE_Z),
               proj(XMAX, YMAX, BASE_Z), proj(XMIN, YMAX, BASE_Z)]
    d.line(corners + [corners[0]], fill=(*DIMTEXT, int(alpha * 0.55)), width=1)
    for a0, b0, a1, b1 in ((XMIN, 0, XMAX, 0), (0, YMIN, 0, YMAX)):
        d.line([proj(a0, b0, BASE_Z), proj(a1, b1, BASE_Z)],
               fill=(*DIMTEXT, int(alpha * 0.18)), width=1)

    vmin, vmax = float(fx.min()), float(fx.max())
    levels = np.linspace(vmin + 0.05 * (vmax - vmin),
                         vmax - 0.05 * (vmax - vmin), 9)
    for li, lv in enumerate(levels):
        for i in range(NX - 1):
            v0, v1 = fx[i] - lv, fx[i + 1] - lv
            if v0 * v1 <= 0 and abs(v1 - v0) > 1e-9:
                xr = XS[i] + (XS[i + 1] - XS[i]) * (-v0) / (v1 - v0)
                if gap > 0 and abs(xr - A) < gap:
                    continue
                p0, p1 = proj(xr, YMIN, BASE_Z), proj(xr, YMAX, BASE_Z)
                a_ln = int(alpha * (0.30 + 0.22 * (li / 8.0)))
                d.line([p0, p1], fill=(*AMBER_DIM, a_ln), width=1)

    # 临界线 x = A（琥珀亮线），连续阶段淡化
    crit_a = int(alpha * (0.82 if kind != "continuous" else 0.42))
    d.line([proj(A, YMIN, BASE_Z), proj(A, YMAX, BASE_Z)],
           fill=(*AMBER, crit_a), width=2 if kind != "continuous" else 1)

    # 2) 采样曲面 Z[i,j] = fx[i] + y_wave(y)（沿 y 铺展的地形，带轻微起伏）
    Z = fx[:, None] + y_wave(YS)[None, :]
    P = np.empty((NX, NY, 2), dtype=float)
    Ydepth = np.empty((NX, NY), dtype=float)
    for i, x in enumerate(XS):
        for j, y in enumerate(YS):
            X = x * ca - y * sa
            Y = x * sa + y * ca
            P[i, j] = (CX + X * SX, CY + Y * SY * 0.46 - Z[i, j] * SH * 0.36)
            Ydepth[i, j] = Y

    # 有效面片掩码：在间断点处真正断开曲面
    valid = np.ones((NX - 1, NY - 1), dtype=bool)
    if gap > 0:
        xc = 0.5 * (XS[:-1] + XS[1:])
        valid[np.abs(xc - A) < gap, :] = False

    # 3) 朗伯着色 + 高度渐变 + 轻微高光
    dzdx, dzdy = np.gradient(Z, XS, YS)
    nx, ny, nz = -dzdx, -dzdy, np.ones_like(Z)
    norm = np.sqrt(nx * nx + ny * ny + 1.0)
    lx, ly, lz = -0.42, -0.58, 0.70
    lam = np.clip((nx * lx + ny * ly + nz * lz) / norm, 0.0, 1.0)
    zr = np.clip((Z - Z.min()) / (Z.max() - Z.min() + 1e-6), 0.0, 1.0)
    tone = np.clip(0.32 * zr + 0.68 * lam, 0.0, 1.0)
    spec = np.clip((lam - 0.84) / 0.16, 0.0, 1.0) ** 2 * 48.0
    fill_a = int(alpha * 0.72)
    for i in range(NX - 1):
        for j in range(NY - 1):
            if not valid[i, j]:
                continue
            s = float(tone[i, j] * 0.65 + tone[i + 1, j + 1] * 0.35)
            col = MINT_LO + (MINT_HI - MINT_LO) * s + spec[i, j]
            col = tuple(int(np.clip(v, 0, 255)) for v in col)
            d.polygon([tuple(P[i, j]), tuple(P[i + 1, j]),
                       tuple(P[i + 1, j + 1]), tuple(P[i, j + 1])],
                      fill=(*col, fill_a))

    # 4) 1px 极细网格（双线性插值 2 倍密度，alpha 0.09~0.22）
    fine_x, fine_y = 2 * (NX - 1), 2 * (NY - 1)

    def interp(ii, jj):
        i0, fi = divmod(ii, 2)
        j0, fj = divmod(jj, 2)
        f_, g_ = 0.5 * fi, 0.5 * fj
        i0, i1 = min(i0, NX - 1), min(i0 + 1, NX - 1)
        j0, j1 = min(j0, NY - 1), min(j0 + 1, NY - 1)
        return ((1 - f_) * (1 - g_) * P[i0, j0] + f_ * (1 - g_) * P[i1, j0]
                + (1 - f_) * g_ * P[i0, j1] + f_ * g_ * P[i1, j1])

    def cell_ok(ii, jj):
        i0 = min(ii // 2, NX - 2)
        j0 = min(jj // 2, NY - 2)
        return valid[i0, j0]

    def draw_broken_line(pts, flags, a_line):
        seg = []
        for p, ok_ in zip(pts, flags):
            if ok_:
                seg.append(tuple(p))
            else:
                if len(seg) > 1:
                    d.line(seg, fill=(206, 244, 232, a_line), width=1)
                seg = []
        if len(seg) > 1:
            d.line(seg, fill=(206, 244, 232, a_line), width=1)

    for ii in range(fine_x + 1):
        i0 = min(ii // 2, NX - 1)
        depth = float(np.mean(Ydepth[i0, :]))
        a_line = int(alpha * (0.09 + 0.12 * (depth - YMIN) / (YMAX - YMIN)))
        pts = [interp(ii, jj) for jj in range(fine_y + 1)]
        flg = [cell_ok(ii, min(jj, fine_y - 1)) for jj in range(fine_y + 1)]
        draw_broken_line(pts, flg, a_line)
    for jj in range(fine_y + 1):
        j0 = min(jj // 2, NY - 1)
        depth = float(np.mean(Ydepth[:, j0]))
        a_line = int(alpha * (0.09 + 0.12 * (depth - YMIN) / (YMAX - YMIN)))
        pts = [interp(ii, jj) for ii in range(fine_x + 1)]
        flg = [cell_ok(min(ii, fine_x - 1), jj) for ii in range(fine_x + 1)]
        draw_broken_line(pts, flg, a_line)

    # 5) 曲面边界轮廓提亮
    border = ([tuple(P[0, j]) for j in range(NY)]
              + [tuple(P[i, NY - 1]) for i in range(1, NX)]
              + [tuple(P[NX - 1, j]) for j in range(NY - 2, -1, -1)]
              + [tuple(P[i, 0]) for i in range(NX - 2, 0, -1)])
    d.line(border + [border[0]], fill=(176, 238, 228, int(alpha * 0.56)), width=1)

    # 6) 曲面上 3 层琥珀等高轮廓（随 y_wave 弯曲）+ 青/红左右极限边缘线
    y_scan = np.linspace(YMIN, YMAX, 33)
    for lv in (levels[2], levels[4], levels[6]):
        seg = []
        for yv in y_scan:
            tgt = lv - float(y_wave(yv))
            root = None
            for i in range(NX - 1):
                v0, v1 = fx[i] - tgt, fx[i + 1] - tgt
                if v0 * v1 <= 0 and abs(v1 - v0) > 1e-9:
                    xr = XS[i] + (XS[i + 1] - XS[i]) * (-v0) / (v1 - v0)
                    if gap > 0 and abs(xr - A) < gap:
                        continue
                    root = xr
                    break
            if root is None:
                if len(seg) > 1:
                    d.line(seg, fill=(*AMBER_DIM, int(alpha * 0.42)), width=1)
                seg = []
            else:
                seg.append(proj(root, float(yv), lv))
        if len(seg) > 1:
            d.line(seg, fill=(*AMBER_DIM, int(alpha * 0.42)), width=1)

    for side, col, dist in ((-1, CYAN, 0.11), (1, RED, 0.11)):
        xr = A + side * dist
        ir = int(np.argmin(np.abs(XS - xr)))
        a_edge = int(alpha * (0.88 if kind in ("jump", "infinite", "oscillatory") else 0.55))
        seg = [proj(float(XS[ir]), float(yv), float(fx[ir]) + float(y_wave(yv)))
               for yv in y_scan]
        d.line(seg, fill=(*col, a_edge), width=2)

    # 7) 间断点专属几何标记（极简排版，说明交给底部单行讲述）
    if kind == "removable":
        p = proj(A, 0.0, 0.4)
        r = 14
        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r),
                  outline=(*AMBER, int(alpha * 0.95)), width=2)
        d.line([(p[0] - 22, p[1]), (p[0] - 9, p[1])], fill=(*AMBER, int(alpha * 0.9)), width=1)
        d.line([(p[0] + 9, p[1]), (p[0] + 22, p[1])], fill=(*AMBER, int(alpha * 0.9)), width=1)
        d.line([(p[0], p[1] - 22), (p[0], p[1] - 9)], fill=(*AMBER, int(alpha * 0.9)), width=1)
        d.line([(p[0], p[1] + 9), (p[0], p[1] + 22)], fill=(*AMBER, int(alpha * 0.9)), width=1)
    elif kind == "infinite":
        for yv in (YMIN * 0.7, 0.0, YMAX * 0.7):
            p0, p1 = proj(A, yv, BASE_Z), proj(A, yv, 1.45)
            d.line([p0, p1], fill=(*AMBER, int(alpha * 0.78)), width=2)
    elif kind == "jump":
        p0, p1 = proj(A, 0.0, -0.45), proj(A, 0.0, 0.85)
        d.line([p0, p1], fill=(*AMBER, int(alpha * 0.85)), width=2)


def render_frame(idx):
    global BG_IMG
    if BG_IMG is None:
        BG_IMG = make_bg()
    t = idx / FPS
    kind, _, _, fk, label, cap = phase_at(t)
    prev = PHASES[max(0, PHASES.index(phase_at(t)) - 1)][0]
    fade = min(1.0, t / 1.2)

    im = BG_IMG.copy()
    d = ImageDraw.Draw(im)
    paste_faded(im, TITLE_LAYER, W // 2, 42, fade)
    paste_faded(im, SUB_LAYER, W // 2, 90, fade)
    ww, wh = WATER_LAYER.size
    paste_faded(im, WATER_LAYER, W - 20 - ww // 2, 42, fade)

    # 阶段公式：320dpi/26pt 纯白 mathtext 源图 LANCZOS 下采样，独占表头一行
    fimg = formula_img(fk)
    fw, fh = fimg.size
    sc = min(1.0, 940 / fw, 78 / fh)
    if sc < 1.0:
        fimg = fimg.resize((int(fw * sc), int(fh * sc)), Image.LANCZOS)
    tmp = fimg.copy()
    if fade < 0.999:
        tmp.putalpha(fimg.getchannel("A").point(lambda p: int(p * fade)))
    im.paste(tmp, ((W - tmp.width) // 2, int(188 + (78 - tmp.height) / 2)), tmp)

    # 风格 B 特写大标签（极简排版）
    en_text(d, label, (W // 2, 326), 54, (*WHITE, int(230 * fade)),
            anchor="mm", bold=True)
    cn_line = {"continuous": "无撕裂的整张曲面",
               "removable": "缺一个点，补上即连续",
               "jump": "左右极限不相等",
               "infinite": "竖直渐近线劈开曲面",
               "oscillatory": "无限多次振荡",
               "outro": "任意小的邻域都能给出来"}[kind]
    cn_text(d, cn_line, (W // 2, 372), 19, (*DIMTEXT, int(225 * fade)), anchor="mm")

    fx = z_mix(kind, prev, t)
    draw_surface(im, kind, fx, t, int(255 * fade))

    # 底部单行讲述 + 琥珀进度线（风格 B 压低存在感）
    top = 1192
    d.rectangle((0, top, W, H), fill=(18, 19, 22))
    d.line([(0, top), (W, top)], fill=(*AMBER_DIM, 190), width=2)
    d.rectangle((40, top + 12, W - 40, top + 13), fill=(44, 48, 54))
    d.rectangle((40, top + 12, 40 + int((W - 80) * idx / NFRAMES), top + 13), fill=AMBER)
    cn_text(d, cap, (W // 2, top + 36), 21, (*WHITE, 220), anchor="mt")
    en_text(d, "CONTINUITY IS A SURFACE WITHOUT A TEAR",
            (W // 2, top + 78), 12, (*DIMTEXT, 210), anchor="mt")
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
    out = os.path.join(HERE, "cd_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-preset", "medium", "-crf", "25", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for idx in range(NFRAMES):
        # render_frame 返回 RGBA，管道要求 rgb24，必须显式转 RGB 否则帧错位
        proc.stdin.write(render_frame(idx).convert("RGB").tobytes())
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
