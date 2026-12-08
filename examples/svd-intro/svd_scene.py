# -*- coding: utf-8 -*-
"""
奇异值分解入门 (Singular Value Decomposition, First Look) — 风格 A 经典单主题公式链
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.
几何：单位圆 --V^T 旋转--> 对齐正交基 --Σ 拉伸--> 轴对齐椭圆 --U 旋转--> 像椭圆。
固定公式链全程不动，只动旋转角、拉伸值与高亮行。无 Manim、无 LaTeX。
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

import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# ---- 固定数学样例：A = [[3,1],[2,2]]，奇异值 4.1306 / 0.9684 ----
A = np.array([[3.0, 1.0], [2.0, 2.0]])
_U, _S, _VT = np.linalg.svd(A)
S1, S2 = float(_S[0]), float(_S[1])
V1 = _VT[0].copy(); U1 = _U[:, 0].copy()
if V1[0] < 0:
    V1, U1 = -V1, -U1
V2 = _VT[1].copy(); U2 = _U[:, 1].copy()
if V2[0] < 0:
    V2, U2 = -V2, -U2
THV = math.atan2(float(V1[1]), float(V1[0]))   # 30.13 deg
THU = math.atan2(float(U1[1]), float(U1[0]))   # 41.44 deg

FORMULAS = {
    "f1": r"$A=U\Sigma V^{T}$",
    "f2": r"$A^{T}A\,v_i=\sigma_i^{2}\,v_i$",
    "f3": r"$A\,v_i=\sigma_i\,u_i$",
    "f4": r"$A=\sigma_1 u_1 v_1^{T}+\sigma_2 u_2 v_2^{T}$",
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
    TITLE_LAYER = _text_layer("奇异值分解入门", FONT_CN, 46, WHITE)
    SUB_LAYER = _text_layer("S I N G U L A R   V A L U E   D E C O M P O S I T I O N", FONT_EN, 15, CYAN)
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


OX, OY = W // 2, 530
CELL = 78.0


def px(p):
    return (int(OX + p[0] * CELL), int(OY - p[1] * CELL))


def rot(v, ang):
    c, s = math.cos(ang), math.sin(ang)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


PHASES = [
    (0.0, 4.0, "intro", "单位圆里的两条正交方向 v1、v2，是奇异值分解的起点。", 0),
    (4.0, 8.0, "vt",    "第一步 V 转置：先旋转输入，让 v1、v2 对齐坐标轴。", 0),
    (8.0, 13.0, "sigma", "第二步西格玛：沿两轴分别拉伸，圆变成轴对齐的椭圆。", 1),
    (13.0, 18.0, "u",    "第三步 U：再旋转一次，椭圆落到矩阵 A 真正的像空间。", 2),
    (18.0, 22.0, "sum",  "任意矩阵都是「投影、拉伸、转向」两轮的叠加：秩一分解。", 3),
]


def phase_at(t):
    for lo, hi, key, cap, hi_line in PHASES:
        if lo <= t < hi:
            return key, cap, hi_line
    return PHASES[-1][2], PHASES[-1][3], PHASES[-1][4]


def state_at(t):
    """返回当前几何状态：输入轴角、输出轴角、两轴拉伸、椭圆显示比例。"""
    if t < 4.0:
        return THV, 0.0, 1.0, 1.0, 0.0
    if t < 8.0:
        p = smooth((t - 4.0) / 4.0)
        return THV * (1.0 - p), 0.0, 1.0, 1.0, 0.0
    if t < 13.0:
        p = smooth((t - 8.0) / 5.0)
        return 0.0, 0.0, 1.0 + (S1 - 1.0) * p, 1.0 + (S2 - 1.0) * p, p
    if t < 18.0:
        p = smooth((t - 13.0) / 5.0)
        return 0.0, THU * p, S1, S2, 1.0
    return THV, THU, S1, S2, 1.0


def arrow(d, p0, p1, color, width=4, head=13):
    x0, y0 = p0; x1, y1 = p1
    d.line([(x0, y0), (x1, y1)], fill=color, width=width)
    ang = math.atan2(y1 - y0, x1 - x0)
    a1 = ang + math.pi * 0.84
    a2 = ang - math.pi * 0.84
    d.polygon([(x1, y1), (x1 + head * math.cos(a1), y1 + head * math.sin(a1)),
               (x1 + head * math.cos(a2), y1 + head * math.sin(a2))], fill=color)


def dashed_line(d, p0, p1, color, width=1, dash=8, gap=6):
    x0, y0 = p0; x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    n = int(L / (dash + gap)) + 1
    for i in range(n):
        s = i * (dash + gap); e = min(s + dash, L)
        if s >= L:
            break
        d.line([(x0 + dx * s / L, y0 + dy * s / L),
                (x0 + dx * e / L, y0 + dy * e / L)], fill=color, width=width)


def circle_dashed(d, radius, color, width=2, segments=64):
    pts = [px((radius * math.cos(2 * math.pi * i / segments),
               radius * math.sin(2 * math.pi * i / segments))) for i in range(segments)]
    for i in range(0, segments, 2):
        d.line([pts[i], pts[(i + 1) % segments]], fill=color, width=width)


def ellipse_pts(ang, s1, s2, n=200):
    out = []
    for i in range(n):
        th = 2 * math.pi * i / n
        p = rot(np.array([s1 * math.cos(th), s2 * math.sin(th)]), ang)
        out.append(px(p))
    return out


def draw_grid(d):
    R = 4
    for k in range(-R, R + 1):
        col = GRID if k == 0 else GRID_DIM
        wdt = 2 if k == 0 else 1
        d.line([px((k, -R)), px((k, R))], fill=col, width=wdt)
        d.line([px((-R, k)), px((R, k))], fill=col, width=wdt)
    for i in range(-R, R + 1):
        for j in range(-R, R + 1):
            x, y = px((i, j))
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(58, 64, 70))
    en_text(None, d, "x", px((4.7, -0.25)), 18, DIMTEXT)
    en_text(None, d, "y", px((0.16, 4.65)), 18, DIMTEXT)


def draw_axes(im, d, key, ang_v, ang_u, s1, s2, reveal):
    # 输入正交基 v1/v2（青），在 VT 阶段转到坐标轴；总结阶段回到原始方向
    av = ang_v if key != "sum" else THV
    for sgn, lab, col in [(1.0, "v1", CYAN), (-1.0, "v2", (52, 148, 150))]:
        tip = rot(np.array([2.05 * sgn, 0.0]), av)
        if key == "intro" or key == "sum" or key in ("vt", "sigma", "u"):
            arrow(d, (OX, OY), px(tip), col, 3, 12)
            x, y = px(tip)
            if key == "sum" and sgn < 0:
                lab_xy = (x - 28, y - 20)
            else:
                lab_xy = (x + 7, y - 14 if sgn > 0 else y + 4)
            en_text(None, d, lab, lab_xy, 19, col, bold=True)
    # 输出正交基 u1/u2（红/金），跟随 U 阶段旋转
    if key in ("u", "sum") and reveal > 0.01:
        for sgn, lab, col, rad in [(1.0, "u1", RED, S1), (-1.0, "u2", GOLD, S2)]:
            tip = rot(np.array([rad * sgn, 0.0]), ang_u)
            arrow(d, (OX, OY), px(tip), col, 3, 12)
            x, y = px(tip)
            lab_xy = (x + 8, y - 14) if sgn > 0 else (x - 36, y + 16)
            en_text(None, d, lab, lab_xy, 19, col, bold=True)


def draw_geometry(im, d, key, ang_v, ang_u, s1, s2, reveal):
    # 单位圆（青虚线）始终在场：它是所有输入向量的集合
    circle_dashed(d, 1.0, CYAN, 2)
    # 像椭圆（红实心 + 亮边）
    if reveal > 0.01:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        alpha = int(30 + 32 * reveal)
        ld.polygon(ellipse_pts(ang_u, s1, s2), fill=RED + (alpha,))
        im.paste(layer, (0, 0), layer)
        d.line(ellipse_pts(ang_u, s1, s2) + [ellipse_pts(ang_u, s1, s2)[0]],
               fill=RED, width=3)
    draw_axes(im, d, key, ang_v, ang_u, s1, s2, reveal)
    # 总结阶段画出主奇异方向的映射：v1 -> sigma1 * u1
    if key == "sum":
        p0 = px(V1)
        p1 = px(S1 * U1)
        dashed_line(d, p0, p1, VIOLET, 2)
        arrow(d, (OX, OY), p1, RED, 3, 12)
        mx, my = (p0[0] + p1[0]) // 2, (p0[1] + p1[1]) // 2
        en_text(None, d, "A v1 = s1 u1", (mx - 34, my - 40), 17, VIOLET)


def render_frame(idx):
    t = idx / FPS
    key, cap, hi_line = phase_at(t)
    ang_v, ang_u, s1, s2, reveal = state_at(t)

    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.4)
    paste_faded(im, TITLE_LAYER, W // 2, 42, fade)
    paste_faded(im, SUB_LAYER, W // 2, 90, fade)
    ww, wh = WATER_LAYER.size
    paste_faded(im, WATER_LAYER, W - 14 - ww // 2, 42, fade)

    lx = 82
    en_text(None, d, "UNIT CIRCLE", (lx, 138), 17, CYAN)
    en_text(None, d, "IMAGE ELLIPSE", (lx + 230, 138), 17, RED)
    en_text(None, d, "A = [[3, 1], [2, 2]]", (lx + 500, 138), 17, GOLD)

    draw_grid(d)
    draw_geometry(im, d, key, ang_v, ang_u, s1, s2, reveal)

    # 三个动态读数框
    if key in ("vt",):
        deg = math.degrees(ang_v)
    elif key in ("u", "sum"):
        deg = math.degrees(ang_u)
    else:
        deg = 0.0
    box_y = 856
    for x, label, val, col in [
        (152, "第一奇异值 s1", "%+.2f" % s1, CYAN),
        (540, "第二奇异值 s2", "%+.2f" % s2, GOLD),
        (928, "当前旋转角", "%+.1f deg" % deg, RED),
    ]:
        d.rounded_rectangle((x - 150, box_y, x + 150, box_y + 70), radius=8,
                            fill=(24, 26, 30), outline=GRID, width=1)
        cn_text(None, d, label, (x, box_y + 12), 17, DIMTEXT, anchor="mt")
        en_text(None, d, val, (x, box_y + 38), 23, col, anchor="mt", bold=True)

    # 固定公式链（4 行，全程不动）
    fy = 944
    for i, fk in enumerate(["f1", "f2", "f3", "f4"]):
        img = formula_img(fk)
        fw, fh = img.size
        maxw, maxh = W - 120, 44
        sc = min(1.0, maxw / fw, maxh / fh)
        if sc < 1.0:
            img = img.resize((max(1, int(fw * sc)), max(1, int(fh * sc))), Image.LANCZOS)
        if i == hi_line:
            d.rounded_rectangle((52, fy - 3, W - 52, fy + maxh + 3), radius=6,
                                fill=(30, 32, 37), outline=(70, 74, 82), width=1)
        im.paste(img, (int((W - img.size[0]) // 2), fy + (maxh - img.size[1]) // 2), img)
        fy += 50

    # 底部讲述 + 进度条
    top = 1192
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((40, top + 12, W - 40, top + 14), fill=(48, 52, 58))
    d.rectangle((40, top + 12, 40 + int((W - 80) * idx / NFRAMES), top + 14), fill=CYAN)
    cn_text(im, d, cap, (W // 2, top + 34), 19, WHITE, anchor="mt")
    en_text(im, d, "ROTATE, STRETCH, ROTATE - THAT IS ANY MATRIX",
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
    out = os.path.join(HERE, "svd_silent.mp4")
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
