#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""风格 B 逐帧绘制：实心朗伯着色曲面 + 极细网格 + 暗琥珀等高线。"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
from PIL import Image, ImageDraw, ImageFont

from mobius_geometry import (CONTOURS, NV, NU, R, US, VS, W,
                             make_projector, normal, rot_angle, surf, twist_q)

HERE = Path(__file__).resolve().parent
FORMULA_DIR = HERE / "formulas"
FORMULA_DIR.mkdir(exist_ok=True)

RES_W, RES_H = 1080, 1350
BG_RGB = (19, 18, 17)
DURATION = 22.0

C_TEXT = (236, 232, 220)
C_GRID = (104, 110, 114)
C_CYAN = (74, 214, 200)
C_ORANGE = (238, 148, 72)
C_AMBER = (222, 150, 96)
C_GOLD = (240, 210, 150)

_SANS = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf")
PIX_CN = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 27)
PIX_CN_SMALL = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 23)
PIX_CN_TAG = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 21)
PIX_EN = ImageFont.truetype(_SANS, 22)


def _math_png(expr: str, px: int) -> Image.Image:
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig = Figure(figsize=(7.5, 1.2), dpi=180)
    fig.patch.set_alpha(0.0)
    canvas = FigureCanvasAgg(fig)
    fig.text(0.01, 0.5, expr, fontsize=px, color="#ECE8DC", ha="left", va="center")
    canvas.draw()
    im = Image.fromarray(np.asarray(canvas.buffer_rgba()).copy(), mode="RGBA")
    bbox = im.getchannel("A").getbbox()
    return im.crop(bbox) if bbox else Image.new("RGBA", (1, 1), (0, 0, 0, 0))


FORMULA_SPECS = {
    "f_param": (r"$\rho=R+v\cos\frac{u}{2},\quad (x,y)=\rho(\cos u,\sin u)$", 27),
    "f_z":     (r"$z=v\sin\frac{u}{2},\quad -w\leq v\leq w$", 28),
    "f_seam":  (r"$\mathbf{r}(2\pi,v)=\mathbf{r}(0,-v)$", 29),
    "f_twist": (r"$u:0\to2\pi\quad\Longrightarrow\quad \frac{u}{2}:0\to\pi$", 27),
    "f_edge":  (r"$\partial S:\ u:0\to4\pi$", 28),
    "f_normal": (r"$\mathbf{n}(2\pi)=-\mathbf{n}(0)$", 27),
}
FORMULAS = {}
for _k, (_e, _p) in FORMULA_SPECS.items():
    _im = _math_png(_e, _p)
    _im.save(FORMULA_DIR / f"{_k}.png")
    FORMULAS[_k] = _im


def paste_formula(img: Image.Image, key: str, center_x: float, top_y: float,
                  height: float, alpha: int = 255, max_width: int = 980):
    src = FORMULAS[key]
    scale = height / src.height
    w = max(1, int(src.width * scale))
    h = max(1, int(src.height * scale))
    if w > max_width:
        h = max(1, int(h * max_width / w))
        w = max_width
    tile = src.resize((w, h), Image.Resampling.LANCZOS)
    if alpha < 255:
        tile = tile.copy()
        tile.putalpha(tile.getchannel("A").point(lambda v: v * alpha // 255))
    img.alpha_composite(tile, (int(center_x - w / 2), int(top_y + (height - h) / 2)))


def _smooth(x: float) -> float:
    x = float(np.clip(x, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


def rise(t: float, start: float, dur: float = 0.9) -> float:
    return _smooth((t - start) / dur)


PHASES = [
    ("twist",   0.0,  4.0),
    ("seam",    4.0,  8.0),
    ("lap1",    8.0, 12.0),
    ("lap2",   12.0, 16.0),
    ("edge",   16.0, 19.0),
    ("final",  19.0, DURATION),
]

NARR = [
    ("twist",  "把一条纸带扭转半圈，再把两端粘合", C_TEXT),
    ("seam",   "粘合处 v 变成 −v：这就是单侧的含义", C_CYAN),
    ("lap1",   "沿带面走一圈，会落在出发点的背面", C_ORANGE),
    ("lap2",   "再走一圈才回到原点：带面只有一侧", C_CYAN),
    ("edge",   "沿边缘走两圈才闭合：它只有一条边", C_GOLD),
    ("final",  "单侧、单边、不可定向：莫比乌斯带", C_TEXT),
]


def phase_info(t: float):
    for name, t0, t1 in PHASES:
        if t < t1:
            return name, t0, t1
    return "final", 19.0, DURATION


def _vignette():
    yy, xx = np.mgrid[0:RES_H, 0:RES_W]
    r = np.sqrt(((xx - RES_W / 2) / (RES_W * 0.72)) ** 2
                + ((yy - RES_H / 2) / (RES_H * 0.72)) ** 2)
    a = np.clip((r - 0.35) * 70.0, 0.0, 42.0).astype(np.uint8)
    arr = np.zeros((RES_H, RES_W, 4), dtype=np.uint8)
    arr[..., 3] = a
    return Image.fromarray(arr, mode="RGBA")


VIGNETTE = _vignette()


def draw_base(img: Image.Image, from_xyz, alpha: int):
    """下沉投影面：极淡薄荷同心椭圆，给曲面留出可见间隙。"""
    d = ImageDraw.Draw(img, "RGBA")
    z0 = -1.18
    mint = (148, 204, 192)
    for k in range(1, 9):
        rr = (R - W) + (2 * W + 0.15) * k / 9
        th = np.linspace(0, 2 * math.pi, 145)
        pts = np.stack((rr * np.cos(th), rr * np.sin(th),
                        np.full_like(th, z0)), axis=-1)
        x, y, _ = from_xyz(pts)
        a = int(alpha * (0.05 + 0.11 * k / 9))
        d.line(np.stack((x, y), axis=-1).tolist(), fill=(*mint, a), width=1)


def draw_surface(img: Image.Image, t: float, alpha: int, width: float,
                 cx: float, cy: float):
    """逐格朗伯着色 + 画家算法 + 双线性加密细网格 + 暗琥珀等高线。"""
    d = ImageDraw.Draw(img, "RGBA")
    q = twist_q(t)
    from_xyz, from_uv, (ca, sa, s, sz) = make_projector(cx, cy, width, t)

    U = US[:, None]
    VV = VS[None, :]
    P = surf(U, VV, q)
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
    Xr = X * ca - Y * sa
    Yr = X * sa + Y * ca
    PX = cx + Xr * s
    PY = cy - Z * sz + Yr * s * 0.42
    DEPTH = Yr + 0.42 * Z

    N = normal(U, VV, q)
    nxr = N[..., 0] * ca - N[..., 1] * sa
    nyr = N[..., 0] * sa + N[..., 1] * ca
    nz = N[..., 2]
    facing = nyr + 0.42 * nz
    flip = facing < 0
    nxr = np.where(flip, -nxr, nxr)
    nyr = np.where(flip, -nyr, nyr)
    nz = np.where(flip, -nz, nz)
    lx, ly, lz = -0.42, 0.58, 0.70
    nl = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / nl, ly / nl, lz / nl
    lam = np.maximum(0.0, nxr * lx + nyr * ly + nz * lz)
    zr = (Z + W) / (2 * W)
    TONE = (0.30 * zr + 0.70 * lam) * np.where(flip, 0.70, 1.0)
    TONE = np.clip(TONE, 0.0, 1.15)

    draw_base(img, from_xyz, alpha)

    lo = np.array((48, 126, 126), dtype=float)
    hi = np.array((206, 240, 228), dtype=float)
    fill_alpha = int(alpha * 0.88)
    faces = []
    for i in range(NU - 1):
        for j in range(NV - 1):
            dep = float(0.25 * (DEPTH[i, j] + DEPTH[i + 1, j]
                                + DEPTH[i + 1, j + 1] + DEPTH[i, j + 1]))
            tone = float(0.6 * TONE[i, j] + 0.4 * TONE[i + 1, j + 1])
            spec = max(0.0, (tone - 0.88) / 0.27) ** 2 * 38.0
            col = lo + (hi - lo) * min(1.0, tone) + spec
            c = tuple(int(np.clip(v, 0, 255)) for v in col)
            poly = [(PX[i, j], PY[i, j]), (PX[i + 1, j], PY[i + 1, j]),
                    (PX[i + 1, j + 1], PY[i + 1, j + 1]), (PX[i, j + 1], PY[i, j + 1])]
            faces.append((dep, poly, c))
    faces.sort(key=lambda f: f[0])
    for _, poly, col in faces:
        d.polygon(poly, fill=(*col, fill_alpha))

    # 加密到两倍的极细网格（1px，alpha 0.09~0.22）
    u_fine = np.linspace(0, 2 * math.pi, 2 * NU - 1)
    v_fine = np.linspace(-W, W, 2 * NV - 1)
    for u0 in u_fine[::3]:
        x, y, dep = from_uv(np.full_like(v_fine, u0), v_fine, q)
        a = int(alpha * (0.06 + 0.09 * (float(np.mean(dep)) + 2.6) / 5.2))
        d.line(np.stack((x, y), axis=-1).tolist(),
               fill=(206, 244, 232, int(np.clip(a, 0, 255))), width=1)
    for v0 in v_fine[::3]:
        x, y, dep = from_uv(u_fine, np.full_like(u_fine, v0), q)
        a = int(alpha * (0.06 + 0.09 * (float(np.mean(dep)) + 2.6) / 5.2))
        d.line(np.stack((x, y), axis=-1).tolist(),
               fill=(206, 244, 232, int(np.clip(a, 0, 255))), width=1)

    # 暗琥珀等高线：z = const（参数域 marching squares，9 层）
    uu_c = np.array([pt[0] for p in CONTOURS for pt in (p[1], p[2])], dtype=float)
    vv_c = np.array([pt[1] for p in CONTOURS for pt in (p[1], p[2])], dtype=float)
    x, y, dep = from_uv(uu_c, vv_c, q)
    for i, (k, _, _) in enumerate(CONTOURS):
        a = int(alpha * (0.32 + 0.30 * (float(dep[i]) + 2.6) / 5.2))
        if k % 3 == 0:
            a = int(a * 1.22)
        d.line([(x[2 * i], y[2 * i]), (x[2 * i + 1], y[2 * i + 1])],
               fill=(*C_AMBER, int(np.clip(a, 0, 255))), width=1)

    # 两条几何边缘（两端重合后构成同一条闭合曲线）
    for v0 in (-W, W):
        x, y, dep = from_uv(u_fine, np.full_like(u_fine, v0), q)
        d.line(np.stack((x, y), axis=-1).tolist(),
               fill=(180, 236, 226, int(alpha * 0.55)), width=2)

    return from_uv, q


def draw_seam(img: Image.Image, from_uv, t: float, alpha: int):
    """在粘合处标出 r(2π,v) 与 r(0,−v) 重合。"""
    d = ImageDraw.Draw(img, "RGBA")
    # 两个重合点：青圈 = r(0,±v)，橙圈 = r(2π,∓v)
    for v in (0.44, -0.44):
        x, y, _ = from_uv(np.array([0.0]), np.array([v]), 1.0)
        px, py = float(x[0]), float(y[0])
        d.ellipse([px - 14, py - 14, px + 14, py + 14],
                  outline=(*C_CYAN, int(alpha * 0.95)), width=3)
        d.ellipse([px - 8, py - 8, px + 8, py + 8],
                  outline=(*C_ORANGE, int(alpha * 0.98)), width=3)
        d.ellipse([px - 2, py - 2, px + 2, py + 2],
                  fill=(250, 244, 228, int(alpha)))
    x, y, _ = from_uv(np.array([0.0]), np.array([0.0]), 1.0)
    d.text((float(x[0]) - 30, float(y[0]) + 26), "粘合", font=PIX_CN_TAG,
           fill=(240, 232, 210, int(alpha * 0.95)))


def draw_tracer(img: Image.Image, from_uv, t: float, alpha: int):
    """v=+0.45 的质点走两圈：先青后橙，第二圈回到起点。"""
    d = ImageDraw.Draw(img, "RGBA")
    u_max = 4 * math.pi * _smooth((t - 8.0) / 7.6)
    if u_max < 0.01:
        return
    v0 = 0.45
    first = np.linspace(0.0, min(u_max, 2 * math.pi), max(2, int(160 * min(u_max, 2 * math.pi) / (2 * math.pi))))
    second = np.linspace(2 * math.pi, u_max, max(2, int(160 * (u_max - 2 * math.pi) / (2 * math.pi)))) if u_max > 2 * math.pi else None
    for uu, col in ((first, C_CYAN), (second, C_ORANGE)):
        if uu is None:
            continue
        x, y, _ = from_uv(uu, np.full_like(uu, v0), 1.0)
        pts = np.stack((x, y), axis=-1).tolist()
        d.line(pts, fill=(*col, int(alpha * 0.22)), width=10)
        d.line(pts, fill=(*col, int(alpha * 0.95)), width=4)
    x, y, _ = from_uv(np.array([u_max]), np.array([v0]), 1.0)
    px, py = float(x[0]), float(y[0])
    col = C_CYAN if u_max < 2 * math.pi else C_ORANGE
    d.ellipse([px - 16, py - 16, px + 16, py + 16], fill=(*col, int(alpha * 0.20)))
    d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(255, 250, 236, int(alpha)))
    if t < 12.0:
        tag = "走到背面"
    elif t < 15.2:
        tag = "继续走"
    else:
        tag = "回到起点"
    box = d.textbbox((0, 0), tag, font=PIX_CN_TAG)
    tx = int(np.clip(px + 18, 10, RES_W - (box[2] - box[0]) - 18))
    ty = int(np.clip(py - 34, 340, 1150))
    d.rounded_rectangle([tx - 8, ty - 5, tx + box[2] + 8, ty + box[3] + 7],
                        radius=6, fill=(13, 14, 15, int(alpha * 0.92)),
                        outline=(96, 102, 104, int(alpha * 0.7)), width=1)
    d.text((tx, ty), tag, font=PIX_CN_TAG, fill=(240, 236, 222, int(alpha)))


def draw_boundary(img: Image.Image, from_uv, t: float, alpha: int):
    """一条边界曲线走两圈才闭合。"""
    d = ImageDraw.Draw(img, "RGBA")
    u_max = 4 * math.pi * _smooth((t - 16.0) / 2.5)
    if u_max < 0.01:
        return
    uu = np.linspace(0.0, u_max, max(2, int(320 * u_max / (4 * math.pi))))
    x, y, _ = from_uv(uu, np.full_like(uu, W), 1.0)
    pts = np.stack((x, y), axis=-1).tolist()
    d.line(pts, fill=(240, 206, 146, int(alpha * 0.22)), width=11)
    d.line(pts, fill=(*C_GOLD, int(alpha * 0.98)), width=4)
    x, y, _ = from_uv(np.array([u_max]), np.array([W]), 1.0)
    d.ellipse([float(x[0]) - 7, float(y[0]) - 7, float(x[0]) + 7, float(y[0]) + 7],
              fill=(255, 246, 224, int(alpha)))


def draw_callout(img: Image.Image, key: str, center_x: float, top_y: float,
                 height: float, alpha: int, panel_w: float, highlight=False):
    d = ImageDraw.Draw(img, "RGBA")
    x0, y0 = center_x - panel_w / 2, top_y - 9
    x1, y1 = center_x + panel_w / 2, top_y + height + 9
    edge = (238, 168, 92) if highlight else (96, 102, 104)
    d.rounded_rectangle([x0, y0, x1, y1], radius=8,
                        fill=(13, 14, 15, int(alpha * 0.90)),
                        outline=(*edge, int(alpha * 0.75)), width=1)
    paste_formula(img, key, center_x, top_y, height, alpha,
                  max_width=int(panel_w - 26))


def draw_summary(img: Image.Image, alpha: int):
    d = ImageDraw.Draw(img, "RGBA")
    labels = [("单侧", C_CYAN), ("单边", C_GOLD), ("不可定向", C_ORANGE)]
    x0 = 540 - 280
    for i, (lab, col) in enumerate(labels):
        x = x0 + i * 192
        d.rounded_rectangle([x, 1086, x + 168, 1138], radius=9,
                            fill=(16, 17, 18, int(alpha * 0.92)),
                            outline=(*col, int(alpha * 0.8)), width=2)
        box = d.textbbox((0, 0), lab, font=PIX_CN)
        d.text((x + (168 - (box[2] - box[0])) / 2, 1097), lab,
               font=PIX_CN, fill=(*col, int(alpha)))


def render_frame(t: float) -> Image.Image:
    img = Image.new("RGBA", (RES_W, RES_H), (*BG_RGB, 255))
    d = ImageDraw.Draw(img, "RGBA")
    name, _, _ = phase_info(t)
    a_surf = rise(t, 0.0, 1.0)

    # 镜头推进 360 → 606 px；曲面占画面中部约 56% 宽
    width = 360.0 + 246.0 * _smooth(t / 3.8)
    cx, cy = RES_W / 2.0, 742.0

    if a_surf > 0.004:
        from_uv, q = draw_surface(img, t, int(255 * a_surf), width, cx, cy)
        if name != "twist" and rise(t, 4.0, 0.8) > 0.004:
            draw_seam(img, from_uv, t, int(255 * rise(t, 4.0, 0.8)))
        if name in ("lap1", "lap2", "final") and t > 8.0:
            draw_tracer(img, from_uv, t, int(255 * rise(t, 8.0, 0.6)))
        if name in ("edge", "final") and t > 16.0:
            draw_boundary(img, from_uv, t, int(255 * rise(t, 16.0, 0.6)))

    # 固定公式链（顶部标题下方；不随镜头移动）
    paste_formula(img, "f_param", RES_W / 2, 140, 38, 208, max_width=1004)
    paste_formula(img, "f_z", RES_W / 2, 191, 34, 196)
    paste_formula(img, "f_twist", RES_W / 2, 238, 34, 200)
    paste_formula(img, "f_seam", RES_W / 2, 286, 34, 188)

    # 阶段说明（动态：只在对应阶段高亮）
    key = {"twist": "f_twist", "seam": "f_seam", "lap1": "f_z",
           "lap2": "f_z", "edge": "f_edge", "final": "f_normal"}[name]
    if name in ("seam", "edge", "final"):
        draw_callout(img, key, RES_W / 2, 1188, 36, 242, 460, highlight=True)

    if name == "final":
        draw_summary(img, int(255 * rise(t, 19.0, 0.8)))

    text, col = next(item[1:] for item in NARR if item[0] == name)
    box = d.textbbox((0, 0), text, font=PIX_CN_SMALL)
    d.text((RES_W // 2 - (box[2] - box[0]) / 2, 1252), text,
           font=PIX_CN_SMALL, fill=(*col, 210))

    img.alpha_composite(VIGNETTE)
    return img
