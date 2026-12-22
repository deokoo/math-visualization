#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""循环群 (Cyclic Groups) —— 风格 B 离散豁免版（暗底质感 + 青红边缘 + 琥珀临界线 + 极简排版）

在加法群 Z_12 上用一枚放大的 Cayley 轨道圆讲透「一个元素生成整个群」：
  g=1 沿圆周逐点走遍 12 个元素；
  g=5 跳步成星形仍走遍全部 12 个（gcd(12,5)=1，生成元）；
  g=4 三步闭合 0→4→8→0，只生成 3 阶真子群（gcd(12,4)=4）；
  判据 gcd(12,k)=1 给出生成元 1,5,7,11 共 φ(12)=4 个；
  子群阶 1,2,3,4,6,12 都整除 |G|=12（拉格朗日）。

离散主题不强套连续曲面：保留 B 的暗底质感、青红边缘、琥珀临界线与缓慢平滑运动，
主体换成离散轨道圆与元素带。1080×1350 / 30fps / 22s，numpy+PIL 逐帧，无 Manim、无 LaTeX。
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
N = 12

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
WHITE = (238, 240, 243)

_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# ---------------- 数学 ----------------
def gcd12(k):
    return math.gcd(N, k) if k != 0 else N


def ord12(k):
    return N // gcd12(k)


def orbit(k):
    seq = [0]
    cur = 0
    for _ in range(N + 2):
        cur = (cur + k) % N
        seq.append(cur)
        if cur == 0:
            break
    return seq


ORBITS = {k: orbit(k) for k in (1, 4, 5, 7)}
GENERATORS = [k for k in range(1, N) if gcd12(k) == 1]

# 五阶段大公式（风格 B 极简排版，每阶段一条，居中）
FORMULAS = {
    "p1": r"$G=\langle g\rangle=\{g^{k}:k\in\mathbb{Z}\}$",
    "p2": r"$\mathrm{ord}(g)=\frac{12}{\mathrm{gcd}(12,g)}=12$",
    "p3": r"$\langle 4\rangle=\{0,4,8\},\quad \mathrm{ord}(4)=3$",
    "p4": r"$\mathrm{gcd}(12,k)=1\ \Leftrightarrow\ k\in\{1,5,7,11\}$",
    "p5": r"$|H|\ \mid\ |G|=12,\quad \varphi(12)=4$",
}


def _fname(key):
    return os.path.join(FORM, key + ".png")


def _render_formula(tex, path, size=34):
    fig = plt.figure(figsize=(0.01, 0.01), dpi=320)
    fig.patch.set_alpha(0)
    fig.text(0, 0, tex, fontsize=size, color="#ffffff", va="bottom", ha="left")
    fig.savefig(path, dpi=320, transparent=True, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def ensure_formulas():
    for key, tex in FORMULAS.items():
        if not os.path.exists(_fname(key)):
            _render_formula(tex, _fname(key), 34)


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
    TITLE_LAYER = _text_layer("循环群", FONT_CN, 48, WHITE)
    SUB_LAYER = _text_layer("C Y C L I C   G R O U P S", FONT_EN, 15, CYAN)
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


# 极轻暗角背景（一次预计算）
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy = W / 2, H * 0.52
    r = np.sqrt(((xx - cx) / (W * 0.72)) ** 2 + ((yy - cy) / (H * 0.68)) ** 2)
    v = np.clip(1.0 - 0.36 * (r ** 2), 0.55, 1.0)
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    for i, c in enumerate(BG):
        arr[:, :, i] = (c * v).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


BG_IMG = None

# ---------------- 时间线 ----------------
# 注意：phase_at 必须按结束时间 p[1] 判定
PHASES = [
    (0.0,  4.0,  "intro",     "01 / ONE GENERATOR", "p1", "循环群由一个元素生成：从单位元 0 出发反复加 g，轨道走遍整个群。", 1, 0.9, 3.6),
    (4.0,  9.0,  "star",      "02 / COPRIME STEP",  "p2", "换 g=5：gcd(12,5)=1，跳着走仍遍历全部 12 个元素，5 也是生成元。", 5, 4.5, 8.4),
    (9.0,  15.0, "subgroup",  "03 / EARLY CLOSURE", "p3", "但 g=4 时 gcd(12,4)=4，0→4→8→0 三步闭合，只生成 3 阶真子群。", 4, 9.6, 13.0),
    (15.0, 19.0, "criterion", "04 / PHI(12) = 4",  "p4", "判据 gcd(12,k)=1：生成元恰是 1、5、7、11，共 φ(12)=4 个。",       7, 15.4, 18.5),
    (19.0, 22.0, "outro",     "05 / LAGRANGE",      "p5", "子群阶 1、2、3、4、6、12 都整除 12；一个元素生成整群，即循环群。", 7, 19.0, 19.0),
]


def phase_at(t):
    for lo, hi, key, tag, fk, cap, g, t0, t1 in PHASES:
        if lo <= t < hi:
            return key, tag, fk, cap, g, t0, t1
    p = PHASES[-1]
    return p[2], p[3], p[4], p[5], p[6], p[7], p[8]


# ---------------- 轨道圆几何 ----------------
CX, CY, R = 540, 700, 265
NODE_R = 29


def node_pos(k):
    ang = -math.pi / 2 + 2 * math.pi * k / N
    return (CX + R * math.cos(ang), CY + R * math.sin(ang))


NODES = {k: node_pos(k) for k in range(N)}


def step_pts(a, b, trim=NODE_R + 6, n=36):
    pa, pb = np.array(NODES[a], float), np.array(NODES[b], float)
    d = pb - pa
    L = np.hypot(d[0], d[1])
    if L < 1e-6:
        return [tuple(pa), tuple(pb)]
    u = d / L
    mid = (pa + pb) / 2
    adjacent = min((a - b) % N, (b - a) % N) == 1
    if adjacent:
        v = mid - np.array([CX, CY])
        ctrl = mid + v / max(np.linalg.norm(v), 1.0) * 30
    else:
        ctrl = mid + (np.array([CX, CY]) - mid) * 0.28
    start, end = pa + u * trim, pb - u * trim
    pts = []
    for i in range(n + 1):
        s = i / n
        pt = (1 - s) ** 2 * start + 2 * (1 - s) * s * ctrl + s ** 2 * end
        pts.append((float(pt[0]), float(pt[1])))
    return pts


def draw_head(d, pts, color, width=3, head=12):
    x1, y1 = pts[-1]
    x0, y0 = pts[-2]
    ang = math.atan2(y1 - y0, x1 - x0)
    a1, a2 = ang + math.pi * 0.82, ang - math.pi * 0.82
    d.polygon([(x1, y1),
               (x1 + head * math.cos(a1), y1 + head * math.sin(a1)),
               (x1 + head * math.cos(a2), y1 + head * math.sin(a2))], fill=color)
    d.line(pts, fill=color, width=width)


def draw_partial_path(d, pts, frac, color, width=3):
    if frac <= 0:
        return
    m = max(2, int((len(pts) - 1) * min(1.0, frac)) + 1)
    seg = pts[:m]
    if len(seg) >= 2:
        d.line(seg, fill=color, width=width)
        if frac >= 0.999:
            draw_head(d, seg, color, width=width)
        else:
            x, y = seg[-1]
            d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=AMBER)


def draw_orbit_circle(im, d, t, key, g, steps_float, visited):
    seq = ORBITS[g]
    total = len(seq) - 1
    is_gen = gcd12(g) == 1

    # 琥珀临界环：gcd=1 才能走完一整圈
    d.ellipse((CX - R - 26, CY - R - 26, CX + R + 26, CY + R + 26),
              outline=blend(BG, AMBER, 0.34), width=2)
    # 参考圆与刻度
    d.ellipse((CX - R, CY - R, CX + R, CY + R), outline=(52, 56, 62), width=2)
    for k in range(N):
        ang = -math.pi / 2 + 2 * math.pi * k / N
        d.line([(CX + (R + 6) * math.cos(ang), CY + (R + 6) * math.sin(ang)),
                (CX + (R + 16) * math.cos(ang), CY + (R + 16) * math.sin(ang))],
               fill=(56, 60, 66), width=2)

    # 轨道箭头
    for i in range(total):
        frac = max(0.0, min(1.0, steps_float - i))
        if frac <= 0:
            continue
        pts = step_pts(seq[i], seq[i + 1])
        closing = (i == total - 1)
        col = RED if closing else (CYAN if is_gen else AMBER)
        draw_partial_path(d, pts, frac, col, width=4 if closing else 3)

    cur_node = seq[min(total, int(math.floor(max(0, steps_float))))]
    for k in range(N):
        cx, cy = NODES[k]
        in_sub = k in visited
        is_gen_k = (gcd12(k) == 1)
        if key in ("criterion", "outro") and is_gen_k:
            d.ellipse((cx - NODE_R - 9, cy - NODE_R - 9, cx + NODE_R + 9, cy + NODE_R + 9),
                      outline=AMBER, width=2)
        if k == cur_node and steps_float > 0:
            d.ellipse((cx - NODE_R - 6, cy - NODE_R - 6, cx + NODE_R + 6, cy + NODE_R + 6),
                      outline=AMBER, width=2)
        outline = CYAN if (is_gen_k and (in_sub or key in ("criterion", "outro"))) else (
            AMBER if in_sub else (RED if key in ("subgroup", "criterion", "outro") else GRID))
        fill = (24, 27, 32) if (in_sub or key in ("criterion", "outro")) else (19, 20, 23)
        if k == cur_node and steps_float > 0:
            fill = blend(BG, AMBER, 0.16)
        d.ellipse((cx - NODE_R, cy - NODE_R, cx + NODE_R, cy + NODE_R),
                  fill=fill, outline=outline, width=3 if in_sub else 2)
        txt_col = WHITE if (in_sub or key in ("criterion", "outro")) else (92, 96, 104)
        en_text(None, d, str(k), (cx, cy), 25, txt_col, anchor="mm", bold=True)

    # 中心淡字（深色描边）
    f_big = ImageFont.truetype(FONT_EN_B, 40)
    f_cn = ImageFont.truetype(FONT_CN, 17)
    d.text((CX, CY - 18), "Z12", font=f_big, fill=(116, 122, 132),
           anchor="mm", stroke_width=5, stroke_fill=BG)
    d.text((CX, CY + 24), "加法循环群", font=f_cn, fill=DIMTEXT,
           anchor="mm", stroke_width=4, stroke_fill=BG)

    # 关键注释（极简，仅一行）
    if key == "subgroup" and steps_float >= total - 0.01:
        cn_text(None, d, "gcd(12,4)=4  →  三步闭合，只到 3 个元素",
                (CX, CY + R + 60), 19, AMBER, anchor="mm")
    elif key == "outro":
        cn_text(None, d, "四个生成元：1, 5, 7, 11   ·   子群阶都整除 12",
                (CX, CY + R + 60), 19, AMBER, anchor="mm")
    elif key == "criterion":
        cn_text(None, d, "琥珀环标出 gcd(12,k)=1 的四个生成元",
                (CX, CY + R + 60), 19, AMBER, anchor="mm")


def draw_element_band(im, d, key, g, visited):
    """极简 12 元素带：青=生成元，琥珀=子群内，红=未到达；琥珀临界线标记 φ(12)=4。"""
    x0, x1, y = 120, 960, 1122
    step = (x1 - x0) / (N - 1)
    en_text(None, d, "ELEMENTS  0 … 11", (x0, y - 56), 12, DIMTEXT, bold=True)
    en_text(None, d, "AMBER RING = CRITICAL gcd(12,k)=1", (x1, y - 56), 12, AMBER, anchor="ra", bold=True)
    d.line([(x0, y), (x1, y)], fill=(42, 46, 52), width=2)
    for k in range(N):
        x = x0 + k * step
        in_sub = k in visited
        is_gen_k = (gcd12(k) == 1)
        if key in ("criterion", "outro") and is_gen_k:
            col = CYAN
        elif in_sub:
            col = CYAN if is_gen_k else AMBER
        else:
            col = RED if key in ("subgroup", "criterion", "outro") else GRID
        r = 15 if (in_sub or key in ("criterion", "outro")) else 12
        d.ellipse((x - r, y - r, x + r, y + r),
                  fill=blend(BG, col, 0.22) if (in_sub or key in ("criterion", "outro")) else BG,
                  outline=col, width=2)
        en_text(None, d, str(k), (x, y + 34), 15,
                WHITE if (in_sub or key in ("criterion", "outro")) else DIMTEXT,
                anchor="mm", bold=True)
        if key in ("criterion", "outro") and is_gen_k:
            d.line([(x, y - 26), (x, y - 18)], fill=AMBER, width=2)


def render_frame(idx):
    global BG_IMG
    if BG_IMG is None:
        BG_IMG = make_bg()
    t = idx / FPS
    key, tag, fk, cap, g, t0, t1 = phase_at(t)
    fade = min(1.0, t / 1.3)

    im = BG_IMG.copy()
    d = ImageDraw.Draw(im)

    paste_faded(im, TITLE_LAYER, W // 2, 42, fade)
    paste_faded(im, SUB_LAYER, W // 2, 90, fade)
    ww, wh = WATER_LAYER.size
    paste_faded(im, WATER_LAYER, W - 14 - ww // 2, 42, fade)

    en_text(None, d, tag, (70, 142), 15, AMBER, bold=True)

    # 顶部阶段大公式（320dpi 纯白 mathtext 下采样）
    fimg = formula_img(fk)
    fw, fh = fimg.size
    sc = min(1.0, 940 / fw, 78 / fh)
    if sc < 1.0:
        fimg = fimg.resize((int(fw * sc), int(fh * sc)), Image.LANCZOS)
    tmp = fimg.copy()
    if fade < 0.999:
        tmp.putalpha(fimg.getchannel("A").point(lambda p: int(p * fade)))
    im.paste(tmp, ((W - tmp.size[0]) // 2, int(200 + (78 - tmp.size[1]) / 2)), tmp)

    seq = ORBITS[g]
    nsteps = len(seq) - 1
    if t1 > t0:
        steps_float = min(float(nsteps), max(0.0, (t - t0) / (t1 - t0) * nsteps))
    else:
        steps_float = float(nsteps)
    visited = set(seq[:min(nsteps, int(math.floor(steps_float + 1e-6))) + 1])
    if key in ("criterion", "outro"):
        visited = set(range(N))

    draw_orbit_circle(im, d, t, key, g, steps_float, visited)
    draw_element_band(im, d, key, g, visited)

    # 底部单行讲述 + 琥珀分隔线
    top = 1192
    d.rectangle((0, top, W, H), fill=(18, 19, 22))
    d.line([(0, top), (W, top)], fill=blend(BG, AMBER, 0.75), width=2)
    d.rectangle((40, top + 12, W - 40, top + 13), fill=(44, 48, 54))
    d.rectangle((40, top + 12, 40 + int((W - 80) * idx / NFRAMES), top + 13), fill=AMBER)
    cn_text(im, d, cap, (W // 2, top + 36), 19, WHITE, anchor="mt")
    en_text(im, d, "ONE ELEMENT CAN GENERATE THE ENTIRE FINITE GROUP",
            (W // 2, top + 80), 12, DIMTEXT, anchor="mt")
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
    out = os.path.join(HERE, "cg_silent.mp4")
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
