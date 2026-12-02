#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日数学动画 #28：极小曲面 —— 悬链面 Catenoid（复刻风格）。

风格与 laplace_trio / hessian 一致：
  - 1080×1350 竖屏 / 30fps / 约 22s；numpy + PIL 逐帧单张 RGBA bitmap
  - 实心渐变曲面：逐格朗伯着色 + 高度渐变 + 轻微高光 + ImageDraw.polygon
  - 极细网格 alpha 0.09~0.22 / 1px，双线性插值加密；背面降亮（背面剔除）
  - 暗琥珀等高线 10 层；浅薄荷半透明投影面下沉，与曲面拉开可见间隙
  - 曲面持续绕竖轴旋转 6.3°/s；镜头推进而非淡入淡出
  - 顶部中文主题 + 英文标题 + AIMaker-Lab 水印；底部 23px 单行讲述
  - 公式链 mathtext 预渲染 PNG，全程固定；无 LaTeX、无打字机竖线

数学：r(θ,z)=(a cosh(z/a) cosθ, a cosh(z/a) sinθ, z)，a=1，z∈[-1.5,1.5]。
      κ₁=-κ₂=1/(a cosh²(z/a))，H=(κ₁+κ₂)/2=0。

运行：
    python precheck.py
    manim -pql preview_scene.py MinimalSurface
    python check_frames.py
    manim -pqh minimal_surface_scene.py MinimalSurface
    python add_bgm.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
from PIL import Image, ImageDraw, ImageFont

from manim import *

HERE = Path(__file__).resolve().parent
FORMULA_DIR = HERE / "formulas"
FORMULA_DIR.mkdir(exist_ok=True)

config.pixel_width = 1080
config.pixel_height = 1350
config.frame_width = 8
config.frame_height = 10
config.background_color = "#131211"
config.frame_rate = 30

DURATION = 22.00
RES_W, RES_H = 1080, 1350
BG_RGB = (19, 18, 17)
A = 1.0                      # 悬链面腰半径
Z_MAX = 1.5                  # z ∈ [-1.5, 1.5]
R_MAX = A * math.cosh(Z_MAX / A)
BASE_GAP = 0.80              # 投影平面再下沉 0.80，与曲面拉开可见间隙
BASE_Z = -Z_MAX - BASE_GAP   # = -2.30

C_TEXT = (236, 232, 220)
C_GRID = (104, 110, 114)
C_GRID_DIM = (66, 70, 74)
C_CYAN = (74, 214, 200)
C_ORANGE = (238, 148, 72)
C_AMBER = (222, 150, 96)     # 暗琥珀等高线（提亮）

_SERIF = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSerif.ttf")
_SANS = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf")
_BOLD = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans-Bold.ttf")

PIX_CN = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 27)
PIX_CN_SMALL = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 23)
PIX_CN_TAG = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 21)
PIX_LABEL = ImageFont.truetype(_SANS, 24)
PIX_FORMULA = ImageFont.truetype(_SANS, 30)


def _make_vignette():
    yy, xx = np.mgrid[0:RES_H, 0:RES_W]
    r = np.sqrt(((xx - RES_W / 2) / (RES_W * 0.72)) ** 2
                + ((yy - RES_H / 2) / (RES_H * 0.72)) ** 2)
    a = np.clip((r - 0.35) * 70.0, 0.0, 42.0).astype(np.uint8)
    arr = np.zeros((RES_H, RES_W, 4), dtype=np.uint8)
    arr[..., 3] = a
    return Image.fromarray(arr, mode="RGBA")


VIGNETTE = _make_vignette()


# ---------------------------------------------------------------------------
# 无 LaTeX 公式预渲染（matplotlib mathtext → PNG，同时落盘 formulas/）
# ---------------------------------------------------------------------------
_MATH_CACHE: dict[tuple, Image.Image] = {}


def math_png(expr: str, px: int) -> Image.Image:
    key = (expr, px)
    if key in _MATH_CACHE:
        return _MATH_CACHE[key]
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig = Figure(figsize=(7.0, 1.2), dpi=180)
    fig.patch.set_alpha(0.0)
    canvas = FigureCanvasAgg(fig)
    fig.text(0.01, 0.5, expr, fontsize=px, color="#ECE8DC",
             ha="left", va="center")
    canvas.draw()
    arr = np.asarray(canvas.buffer_rgba()).copy()
    im = Image.fromarray(arr, mode="RGBA")
    bbox = im.getchannel("A").getbbox()
    im = im.crop(bbox) if bbox else Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    _MATH_CACHE[key] = im
    return im


FORMULA_SPECS = {
    "f_mean":  (r"$H=\frac{1}{2}(\kappa_1+\kappa_2)=0$", 30),
    "f_param": (r"$x=a\cosh\frac{z}{a}\cos\theta,\quad y=a\cosh\frac{z}{a}\sin\theta$", 28),
    "f_kappa": (r"$\kappa_1=-\kappa_2=\frac{1}{a\cosh^2(z/a)}$", 29),
    "f_area":  (r"$S=2\pi a^2\int_{-z_0}^{z_0}\cosh^2(z/a)\,\frac{dz}{a}$", 28),
    "f_kneg":  (r"$\kappa_\theta=-1$", 26),
    "f_kpos":  (r"$\kappa_z=+1$", 26),
}
FORMULAS: dict[str, Image.Image] = {}
for _key, (_expr, _px) in FORMULA_SPECS.items():
    _im = math_png(_expr, _px)          # expr 改动后重跑即覆盖同名旧 PNG
    _im.save(FORMULA_DIR / f"{_key}.png")
    FORMULAS[_key] = _im


def paste_formula(img: Image.Image, key: str, center_x: float, top_y: float,
                  height: float, alpha: int = 255, max_width: int = 980):
    src = FORMULAS[key]
    scale = height / src.height
    w = max(1, int(src.width * scale))
    h = max(1, int(src.height * scale))
    if w > max_width:
        w2 = max_width
        h2 = max(1, int(h * w2 / w))
        w, h = w2, h2
    tile = src.resize((w, h), Image.Resampling.LANCZOS)
    if alpha < 255:
        tile = tile.copy()
        tile.putalpha(tile.getchannel("A").point(lambda v: v * alpha // 255))
    img.alpha_composite(tile, (int(center_x - w / 2), int(top_y + (height - h) / 2)))


def text_img(text: str, px: int, color=C_TEXT, height=0.3) -> ImageMobject:
    img = Image.new("RGBA", (1900, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((20, 20), text, font=ImageFont.truetype(_SERIF, px), fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


def cn_text(text: str, px: int, color=C_TEXT, height=0.3) -> ImageMobject:
    img = Image.new("RGBA", (1900, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((20, 16), text, font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", px),
           fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


# ---------------------------------------------------------------------------
# 时间轴 / 分镜
# ---------------------------------------------------------------------------
PHASES = [
    ("appear",  0.00,  4.00),   # ① 曲面出现并缓慢旋转（镜头推进）
    ("rings",   4.00,  7.00),   # ② 两边界圆环出现
    ("curv",    7.00, 11.00),   # ③ 主曲率方向箭头（一正一负）
    ("normal", 11.00, 15.00),   # ④ 法线与 H=0 标注
    ("disk",   15.00, 19.00),   # ⑤ 平面圆盘对比
    ("final",  19.00, DURATION),# ⑥ 旋转定格
]

NARR = [
    ("appear", "肥皂膜在两只圆环之间绷出一张悬链面：它处处平均曲率为零", C_TEXT),
    ("rings",  "固定住这两只圆环，膜面自己找到最省面积的那张形状", C_CYAN),
    ("curv",   "过腰部一点：纬线方向向内弯、经线方向向外弯，恰好抵消", C_ORANGE),
    ("normal", "两个主曲率一正一负，法线方向上的平均曲率 H 等于零", C_CYAN),
    ("disk",   "单只圆环的平面圆盘面积更小却连不起两只环，悬链面才是答案", C_TEXT),
    ("final",  "极小曲面不是没有曲率，而是每个方向的弯曲彼此抵消", C_CYAN),
]


def phase_info(t: float):
    for name, t0, t1 in PHASES:
        if t < t1:
            return name, t0, t1
    return "final", 19.0, DURATION


def smooth(x: float) -> float:
    x = float(np.clip(x, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


def rise(t: float, start: float, dur: float = 0.9) -> float:
    return smooth((t - start) / dur)


def rot_angle(t: float) -> float:
    """持续 0.11 rad/s = 6.3°/s，末段缓停定格。"""
    if t <= 20.0:
        return -0.45 + 0.11 * t
    e = smooth((t - 20.0) / 1.4)
    return -0.45 + 0.11 * (20.0 + 1.4 * e)


def surf_point(th: float, z: float):
    c = A * math.cosh(z / A)
    return np.array([c * math.cos(th), c * math.sin(th), z])


def surf_normal(th: float, z: float):
    """单位外法线（指向 tube 外侧）。"""
    c = A * math.cosh(z / A)
    return np.array([math.cos(th) / c, math.sin(th) / c, -math.tanh(z / A)])


# ---------------------------------------------------------------------------
# 逐帧绘制
# ---------------------------------------------------------------------------
def draw_catenoid(img: Image.Image, cx: float, cy: float, width: float,
                  t: float, alpha: int, *, n_th: int = 46, n_z: int = 26):
    """实心渐变悬链面：逐格朗伯着色 + polygon 填充 + 背面降亮 + 细网格。"""
    d = ImageDraw.Draw(img, "RGBA")
    ang = rot_angle(t)
    ca, sa = math.cos(ang), math.sin(ang)
    s = width / (2 * R_MAX)          # px / unit
    sz = 0.94 * s
    tilt = 0.34

    def project_xyz(X: float, Y: float, Z: float):
        Xr = X * ca - Y * sa
        Yr = X * sa + Y * ca
        return (cx + Xr * s,
                cy - Z * sz + Yr * s * tilt,
                Yr + 0.42 * Z)        # depth：越大越靠近观察者

    def project(th: float, z: float):
        return project_xyz(*surf_point(th, z))

    # ① 下沉的浅薄荷半透明投影平面（与曲面拉开 BASE_GAP 的可见间隙）
    mint = (150, 206, 194)
    for k in range(1, 11):
        rr = R_MAX * (0.18 + 0.82 * k / 10)
        seg = []
        for i in range(121):
            th = 2 * math.pi * i / 120
            seg.append(project_xyz(rr * math.cos(th), rr * math.sin(th), BASE_Z)[:2])
        d.line(seg + [seg[0]], fill=(*mint, int(alpha * 0.13)), width=1)
    ring = [project_xyz(R_MAX * math.cos(2 * math.pi * i / 120),
                        R_MAX * math.sin(2 * math.pi * i / 120), BASE_Z)[:2]
            for i in range(121)]
    d.line(ring, fill=(*mint, int(alpha * 0.26)), width=1)

    # ② 采样曲面 + 法线着色
    ths = np.linspace(0.0, 2 * math.pi, n_th, endpoint=False)
    zs = np.linspace(-Z_MAX, Z_MAX, n_z)
    P = np.empty((n_th, n_z, 2), dtype=float)
    DEPTH = np.empty((n_th, n_z), dtype=float)
    TONE = np.empty((n_th, n_z), dtype=float)
    lx, ly, lz = -0.42, 0.58, 0.70     # 左前上方光源
    nl = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / nl, ly / nl, lz / nl
    for i, th in enumerate(ths):
        for j, z in enumerate(zs):
            px, py, dp = project(th, z)
            P[i, j] = (px, py)
            DEPTH[i, j] = dp
            n = surf_normal(th, z)
            nx = n[0] * ca - n[1] * sa
            ny = n[0] * sa + n[1] * ca
            nz = n[2]
            facing = ny + 0.42 * nz
            if facing < 0:            # 双面渲染：背面法线翻转，稍后降亮
                nx, ny, nz = -nx, -ny, -nz
            lam = max(0.0, nx * lx + ny * ly + nz * lz)
            zr = (z + Z_MAX) / (2 * Z_MAX)
            TONE[i, j] = (0.30 * zr + 0.70 * lam) * (0.72 if facing < 0 else 1.0)

    lo = np.array((56, 136, 132), dtype=float)
    hi = np.array((206, 240, 228), dtype=float)
    fill_a = int(alpha * 0.84)

    # ③ 深度排序（画家算法）：远处先画，近处覆盖 → 背面自然剔除
    faces = []
    for i in range(n_th):
        i2 = (i + 1) % n_th
        for j in range(n_z - 1):
            dep = 0.25 * (DEPTH[i, j] + DEPTH[i2, j]
                          + DEPTH[i2, j + 1] + DEPTH[i, j + 1])
            s_tone = float(TONE[i, j] * 0.6 + TONE[i2, j + 1] * 0.4)
            spec = max(0.0, (s_tone - 0.86) / 0.14) ** 2 * 42.0
            col = lo + (hi - lo) * min(1.0, s_tone) + spec
            c = tuple(int(np.clip(v, 0, 255)) for v in col)
            poly = [tuple(P[i, j]), tuple(P[i2, j]),
                    tuple(P[i2, j + 1]), tuple(P[i, j + 1])]
            faces.append((dep, poly, c))
    faces.sort(key=lambda f: f[0])
    for _, poly, col in faces:
        d.polygon(poly, fill=(*col, fill_a))

    # ④ 双线性插值加密的极细网格（alpha 0.09~0.22, 1px）
    fine_th = 2 * n_th
    fine_z = 2 * (n_z - 1)

    def bilinear(ii: int, jj: int):
        i0, fi = divmod(ii, 2)
        j0, fj = divmod(jj, 2)
        f, g = 0.5 * fi, 0.5 * fj
        i0 %= n_th; i1 = (i0 + 1) % n_th
        j0 = min(j0, n_z - 1); j1 = min(j0 + 1, n_z - 1)
        return ((1 - f) * (1 - g) * P[i0, j0] + f * (1 - g) * P[i1, j0]
                + (1 - f) * g * P[i0, j1] + f * g * P[i1, j1]), DEPTH[i0, j0]

    for ii in range(fine_th):
        pts, dep = [], []
        for jj in range(fine_z + 1):
            p, dp = bilinear(ii, jj)
            pts.append(tuple(p)); dep.append(dp)
        a_line = int(alpha * (0.09 + 0.13 * (np.mean(dep) + 2.2) / 4.4))
        d.line(pts, fill=(206, 244, 232, max(0, min(255, a_line))), width=1)
    for jj in range(fine_z + 1):
        pts, dep = [], []
        for ii in range(fine_th + 1):
            p, dp = bilinear(ii % fine_th, jj)
            pts.append(tuple(p)); dep.append(dp)
        a_line = int(alpha * (0.09 + 0.13 * (np.mean(dep) + 2.2) / 4.4))
        d.line(pts, fill=(206, 244, 232, max(0, min(255, a_line))), width=1)

    # ⑤ 暗琥珀等高线 10 层（提亮）：z = const 的纬圈
    for k in range(1, 11):
        z = -Z_MAX + 2 * Z_MAX * k / 11
        seg = [project(2 * math.pi * i / 180, z) for i in range(181)]
        dep_mean = float(np.mean([p[2] for p in seg]))
        ca_ = int(alpha * (0.36 + 0.34 * (dep_mean + 2.2) / 4.4))
        d.line([p[:2] for p in seg],
               fill=(*C_AMBER, max(0, min(255, ca_))), width=1)

    # ⑥ 两条边界轮廓提亮
    for z in (-Z_MAX, Z_MAX):
        seg = [project(2 * math.pi * i / 180, z)[:2] for i in range(181)]
        d.line(seg, fill=(176, 238, 228, int(alpha * 0.62)), width=1)

    return project_xyz, project, surf_point, surf_normal, s, sz


def draw_arrow(d, p0, p1, col, alpha, width=3):
    d.line([p0, p1], fill=(*col, alpha), width=width)
    a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for sgn in (-1, 1):
        q = (p1[0] - 13 * math.cos(a + sgn * 0.42),
             p1[1] - 13 * math.sin(a + sgn * 0.42))
        d.line([p1, q], fill=(*col, alpha), width=width)


def draw_rings(img, project, alpha):
    d = ImageDraw.Draw(img, "RGBA")
    for z in (-Z_MAX, Z_MAX):
        seg = [project(2 * math.pi * i / 180, z)[:2] for i in range(181)]
        d.line(seg, fill=(232, 220, 190, int(alpha * 0.90)), width=4)
        d.line(seg, fill=(250, 244, 224, int(alpha * 0.55)), width=1)


def draw_callout(img, key: str, center_x: float, top_y: float,
                 height: float, alpha: int, panel_w: float,
                 leader=None):
    """暗底标注面板 + 细引导线：避免公式压在曲面网格上看不清。"""
    d = ImageDraw.Draw(img, "RGBA")
    x0, y0 = center_x - panel_w / 2, top_y - 9
    x1, y1 = center_x + panel_w / 2, top_y + height + 9
    d.rounded_rectangle([x0, y0, x1, y1], radius=8,
                        fill=(13, 14, 15, int(alpha * 0.90)),
                        outline=(96, 102, 104, int(alpha * 0.72)), width=1)
    paste_formula(img, key, center_x, top_y, height, alpha,
                  max_width=int(panel_w - 26))
    if leader:
        d.line(leader, fill=(226, 230, 220, int(alpha * 0.48)), width=1)


def draw_principal_arrows(img, project_xyz, project, surf_point, ang, alpha):
    """腰部一点：纬线方向 κ<0（青），经线方向 κ>0（橙）。"""
    d = ImageDraw.Draw(img, "RGBA")
    th = math.pi / 2 - ang          # 旋转后位于正前方（Yr 最大）的点
    z = 0.0
    p = project(th, z)
    c = A * math.cosh(z / A)
    tt = np.array([-c * math.sin(th), c * math.cos(th), 0.0])
    tt /= np.linalg.norm(tt)                       # 纬线切向 r_θ
    tz = np.array([math.sinh(z / A) * math.cos(th),
                   math.sinh(z / A) * math.sin(th), 1.0])
    tz /= np.linalg.norm(tz)                       # 经线切向 r_z
    p0 = np.array(surf_point(th, z))
    p_theta = project_xyz(*(p0 + 0.82 * tt))
    p_z = project_xyz(*(p0 + 0.82 * tz))
    draw_arrow(d, p[:2], p_theta[:2], C_CYAN, int(alpha * 0.96), 4)
    draw_arrow(d, p[:2], p_z[:2], C_ORANGE, int(alpha * 0.96), 4)
    d.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4],
              fill=(244, 240, 220, int(alpha * 0.95)))
    draw_callout(img, "f_kneg", 128, 636, 28, int(alpha * 0.95), 218,
                 leader=[tuple(p_theta[:2]), (238, 650)])
    draw_callout(img, "f_kpos", 952, 636, 28, int(alpha * 0.95), 218,
                 leader=[tuple(p_z[:2]), (842, 650)])


def draw_normal(img, project_xyz, surf_point, surf_normal, ang, alpha):
    """法线箭头 + H=0 标注（标注移到投影面下方空白区）。"""
    d = ImageDraw.Draw(img, "RGBA")
    th = math.pi / 2 - ang
    z = 0.45
    p0w = surf_point(th, z)
    n = surf_normal(th, z)
    p = project_xyz(*p0w)
    p1 = project_xyz(*(p0w + 1.02 * n))
    draw_arrow(d, p[:2], p1[:2], (240, 238, 226), int(alpha * 0.95), 4)
    tx, ty = p1[0] + 14, p1[1] - 30
    d.rounded_rectangle([tx - 7, ty - 5, tx + 76, ty + 27], radius=6,
                        fill=(13, 14, 15, int(alpha * 0.92)),
                        outline=(96, 102, 104, int(alpha * 0.7)), width=1)
    d.text((tx, ty), "法线 n", font=PIX_CN_TAG,
           fill=(240, 236, 222, int(alpha * 0.94)))
    draw_callout(img, "f_mean", RES_W / 2, 1108, 40, int(alpha * 0.96), 440,
                 leader=[tuple(p1[:2]), (RES_W / 2, 1102)])


def draw_disk(img, project, alpha):
    """单只上圆环的平面圆盘：面积比悬链面小，却连不到下环。

    PIL 13 的 ImageDraw 在 RGBA 图上是「替换像素」而非 alpha 混合，
    因此圆盘单独建层再 alpha_composite，才能透出下方曲面。
    """
    z = Z_MAX
    pts = [project(2 * math.pi * i / 120, z)[:2] for i in range(121)]
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(layer, "RGBA")
    dd.polygon(pts, fill=(150, 150, 146, int(alpha * 0.30)))
    dd.line(pts, fill=(206, 206, 196, int(alpha * 0.75)), width=2)
    img.alpha_composite(layer)
    d = ImageDraw.Draw(img, "RGBA")
    d.text((RES_W // 2 - 44, int(min(p[1] for p in pts) - 32)),
           "平面圆盘", font=PIX_CN_TAG, fill=(236, 232, 220, int(alpha * 0.92)))


def render_frame(t: float) -> Image.Image:
    img = Image.new("RGBA", (RES_W, RES_H), (*BG_RGB, 255))
    d = ImageDraw.Draw(img, "RGBA")

    name, _, _ = phase_info(t)
    a_surf = rise(t, 0.0, 1.1)

    # 镜头推进 370 → 594 px（曲面占画面中部约 55% 宽）
    width = 370.0 + 224.0 * smooth(t / 3.8)
    cx, cy = RES_W / 2.0, 700.0

    ang = rot_angle(t)
    if a_surf > 0.004:
        project_xyz, project, surf_point, surf_normal, _, _ = draw_catenoid(
            img, cx, cy, width, t, int(255 * a_surf))

        a_ring = rise(t, 4.0, 0.9)
        if a_ring > 0.004:
            draw_rings(img, project, 255 * a_ring)
        a_curv = rise(t, 7.0, 0.8)
        if a_curv > 0.004 and name == "curv":
            draw_principal_arrows(img, project_xyz, project, surf_point,
                                  ang, 255 * a_curv)
        a_norm = rise(t, 11.0, 0.9)
        if a_norm > 0.004 and name in ("normal", "disk", "final"):
            draw_normal(img, project_xyz, surf_point, surf_normal,
                        ang, 255 * a_norm)
        a_disk = rise(t, 15.0, 1.0)
        if a_disk > 0.004 and name in ("disk", "final"):
            draw_disk(img, project, 255 * a_disk)

    # 固定公式链（顶部标题下方，不随镜头移动；无底部长条）
    paste_formula(img, "f_mean", RES_W / 2, 140, 42, 218)
    paste_formula(img, "f_param", RES_W / 2, 196, 36, 196)
    paste_formula(img, "f_kappa", RES_W / 2, 246, 40, 210)
    paste_formula(img, "f_area", RES_W / 2, 300, 38, 196)

    # 底部 23px 单行讲述
    _, text, col = next(item for item in NARR if item[0] == name)
    box = d.textbbox((0, 0), text, font=PIX_CN_SMALL)
    d.text((RES_W // 2 - (box[2] - box[0]) / 2, 1252), text,
           font=PIX_CN_SMALL, fill=(*col, 205))

    img.alpha_composite(VIGNETTE)
    return img


BASE_IMG = render_frame(0.0)


class MinimalSurfacePlane(ImageMobject):
    def __init__(self):
        super().__init__(np.asarray(BASE_IMG).copy())
        self.scale(config.frame_height / self.height)

    def redraw(self, t: float):
        self.pixel_array[:] = np.asarray(render_frame(t))


class MinimalSurface(Scene):
    def construct(self):
        cn_title = cn_text("极小曲面", 49, C_TEXT, 0.30).move_to([0, 4.68, 0])
        en_title = text_img("M I N I M A L   S U R F A C E", 17, C_CYAN, 0.11) \
            .move_to([0, 4.37, 0])
        watermark = text_img("AIMaker-Lab", 17, C_GRID, 0.09).move_to([3.05, 4.68, 0])
        title = Group(cn_title, en_title, watermark)

        plane = MinimalSurfacePlane()
        self.add(plane)
        self.play(FadeIn(title), run_time=0.7)

        class Timeline(Animation):
            def __init__(self, mobject, **kw):
                super().__init__(mobject, run_time=DURATION, **kw)

            def interpolate_mobject(self, alpha):
                plane.redraw(alpha * DURATION)

        self.play(Timeline(plane), rate_func=linear)
        plane.redraw(DURATION - 1 / config.frame_rate)
        self.wait(0.08)
