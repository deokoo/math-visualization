# -*- coding: utf-8 -*-
"""每日数学动画 · 线性代数入门 · 秩-零化度定理（风格 B 实心曲面复刻）

1080x1350 / 30fps / 22s。纯 numpy + PIL 逐帧，无 Manim、无 LaTeX。
实心柱面：q(x)=||Ax||^2=(x+y)^2+(y+z)^2=1 的等值面是以核为轴的椭圆柱；
沿核滑动像不变（零化度 1），垂直于核的横截面是椭圆（秩 2），1+2=3。
逐格朗伯着色 + 1px 极细网格 + 暗琥珀等高线 + 6.3°/s 持续旋转。
"""
from __future__ import annotations

import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

W, H = 1080, 1350
FPS = 30
DURATION = 22.0
NFRAMES = int(FPS * DURATION)

HERE = os.path.dirname(os.path.abspath(__file__))
FORM = os.path.join(HERE, "formulas")
os.makedirs(FORM, exist_ok=True)

BG = (19, 18, 17)
TEXT = (236, 232, 220)
DIM = (126, 132, 141)
GRID = (104, 110, 114)
CYAN = (74, 214, 200)
RED = (232, 104, 88)
AMBER = (222, 150, 96)
GOLD = (240, 210, 150)

FONT_CN = "C:/Windows/Fonts/msyh.ttc"
_MPL_TTF = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

A = np.array([[1.0, 1.0, 0.0], [0.0, 1.0, 1.0]])
K = np.array([-1.0, 1.0, -1.0]) / np.sqrt(3.0)
E1 = np.array([1.0, 0.0, -1.0]) / np.sqrt(2.0)
E2 = np.array([-1.0, -2.0, -1.0]) / np.sqrt(6.0)

NU, NV = 48, 20
TH = np.linspace(0.0, 2.0 * np.pi, NU, endpoint=False)
SV = np.linspace(-1.4, 1.4, NV)
RHO = 1.0 / np.sqrt(np.cos(TH) ** 2 + 3.0 * np.sin(TH) ** 2)
U = RHO[:, None] * (np.cos(TH)[:, None] * E1 + np.sin(TH)[:, None] * E2)
RHO_D = -2.0 * np.sin(TH) * np.cos(TH) * RHO ** 3
DU = RHO_D[:, None] * (np.cos(TH)[:, None] * E1 + np.sin(TH)[:, None] * E2) \
     + RHO[:, None] * (-np.sin(TH)[:, None] * E1 + np.cos(TH)[:, None] * E2)
NORM = np.cross(DU, np.broadcast_to(K, DU.shape))
NORM /= np.linalg.norm(NORM, axis=-1, keepdims=True)
NORM = np.broadcast_to(NORM[:, None, :], (NU, NV, 3))
SURF = U[:, None, :] + SV[None, :, None] * K[None, None, :]


def math_png(expr: str, path: str, fontsize: int = 26) -> Image.Image:
    fig = Figure(figsize=(0.01, 0.01), dpi=320)
    fig.patch.set_alpha(0.0)
    fig.text(0.0, 0.0, expr, fontsize=fontsize, color="#ffffff",
             ha="left", va="bottom")
    fig.savefig(path, dpi=320, transparent=True, bbox_inches="tight", pad_inches=0.02)
    return Image.open(path).convert("RGBA")


FORMULA_TEX = {
    "f1": r"$T(x,y,z)=(x+y,\;y+z)$",
    "f2": r"$\mathrm{ker}\,T=\{t(-1,1,-1):t\in\mathbb{R}\}$",
    "f3": r"$\|T\mathbf{x}\|^2=(x+y)^2+(y+z)^2=1$",
    "f4": r"$\mathrm{dim}\,\mathrm{ker}\,T+\mathrm{dim}\,\mathrm{im}\,T=1+2=3$",
}
FORMULAS = {}


def ensure_formulas():
    for key, tex in FORMULA_TEX.items():
        path = os.path.join(FORM, key + ".png")
        if not os.path.exists(path):
            FORMULAS[key] = math_png(tex, path)
        else:
            FORMULAS[key] = Image.open(path).convert("RGBA")


def paste_formula(img: Image.Image, key: str, cx: float, top: float,
                  height: float, alpha: int = 255, maxw: int = 940):
    src = FORMULAS[key]
    scale = height / src.height
    fw, fh = src.width * scale, src.height * scale
    if fw > maxw:
        scale *= maxw / fw
        fw, fh = src.width * scale, src.height * scale
    tile = src.resize((max(1, int(fw)), max(1, int(fh))), Image.Resampling.LANCZOS)
    if alpha < 255:
        tile = tile.copy()
        tile.putalpha(tile.getchannel("A").point(lambda v: v * alpha // 255))
    img.alpha_composite(tile, (int(cx - tile.width / 2), int(top + (height - tile.height) / 2)))


CN_FONT = {}
EN_FONT = {}


def fonts():
    if not CN_FONT:
        for px in (48, 26, 23, 21, 19):
            CN_FONT[px] = ImageFont.truetype(FONT_CN, px)
        for px in (17, 14, 12):
            EN_FONT[px] = ImageFont.truetype(FONT_EN, px)


def cn(draw, xy, text, px, color, anchor="mm"):
    draw.text(xy, text, font=CN_FONT[px], fill=(*color, 255), anchor=anchor)


def en(draw, xy, text, px, color, anchor="mm"):
    draw.text(xy, text, font=EN_FONT[px], fill=(*color, 255), anchor=anchor)


def smooth(x):
    x = float(np.clip(x, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


def rise(t, start, dur=0.9):
    return smooth((t - start) / dur)


PHASES = [
    ("intro", 0.0, 4.0, "把三维空间压到二维：哪些方向被压没了？", "T(x,y,z) = (x+y, y+z)"),
    ("kernel", 4.0, 8.0, "沿 (−1,1,−1) 滑动，像完全不变 → 零化度 1", "SLIDING ALONG THE KERNEL CHANGES NOTHING"),
    ("image", 8.0, 12.0, "垂直核的横截面被拉成椭圆 → 秩 2", "THE CROSS-SECTION BECOMES AN ELLIPSE"),
    ("fiber", 12.0, 17.0, "同一条平行核的纤维，塌成同一个像点", "ONE KERNEL FIBER COLLAPSES TO ONE IMAGE POINT"),
    ("final", 17.0, DURATION, "1 + 2 = 3：压掉的方向数 + 留下的方向数 = 定义域维数", "NULLITY + RANK = DIMENSION OF THE DOMAIN"),
]


def phase(t):
    for name, t0, t1, cap, sub in PHASES:
        if t < t1:
            return name, t0, t1, cap, sub
    return PHASES[-1]


def project(P, phi, cx=540.0, cy=595.0, scale=205.0):
    ca, sa = np.cos(phi), np.sin(phi)
    Xr = P[..., 0] * ca - P[..., 1] * sa
    Yr = P[..., 0] * sa + P[..., 1] * ca
    px = cx + Xr * scale
    py = cy - P[..., 2] * scale * 0.92 + Yr * scale * 0.38
    return px, py, Yr + 0.42 * P[..., 2]


def draw_base(d, phi, alpha):
    z0 = -1.18
    mint = (148, 204, 192)
    for k in range(1, 9):
        rr = 0.32 + 1.55 * k / 9
        th = np.linspace(0, 2 * np.pi, 145)
        pts = np.stack((rr * np.cos(th), rr * np.sin(th), np.full_like(th, z0)), axis=-1)
        px, py, _ = project(pts, phi)
        d.line(np.stack((px, py), axis=-1).tolist(),
               fill=(*mint, int(alpha * (0.03 + 0.07 * k / 9))), width=1)


def draw_cylinder(img, t, alpha):
    d = ImageDraw.Draw(img, "RGBA")
    phi = np.deg2rad(6.3 * t)
    px, py, depth = project(SURF, phi)

    nrx = NORM[..., 0] * np.cos(phi) - NORM[..., 1] * np.sin(phi)
    nry = NORM[..., 0] * np.sin(phi) + NORM[..., 1] * np.cos(phi)
    nz = NORM[..., 2]
    facing = nry + 0.42 * nz
    flip = facing < 0
    nrx, nry, nz = [np.where(flip, -v, v) for v in (nrx, nry, nz)]
    lx, ly, lz = -0.42, 0.58, 0.70
    nl = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / nl, ly / nl, lz / nl
    lam = np.maximum(0.0, nrx * lx + nry * ly + nz * lz)
    zr = (SURF[..., 2] + 1.4) / 2.8
    tone = np.clip((0.30 * zr + 0.70 * lam) * np.where(flip, 0.70, 1.0), 0.0, 1.15)

    draw_base(d, phi, alpha)

    lo = np.array((40, 108, 112), dtype=float)
    hi = np.array((180, 226, 214), dtype=float)
    fill_alpha = int(alpha * 0.88)
    faces = []
    for i in range(NU - 1):
        for j in range(NV - 1):
            dep = float(0.25 * (depth[i, j] + depth[i + 1, j]
                                + depth[i + 1, j + 1] + depth[i, j + 1]))
            tone_c = float(0.6 * tone[i, j] + 0.4 * tone[i + 1, j + 1])
            spec = max(0.0, (tone_c - 0.88) / 0.27) ** 2 * 26.0
            col = lo + (hi - lo) * min(1.0, tone_c) + spec
            c = tuple(int(np.clip(v, 0, 255)) for v in col)
            poly = [(px[i, j], py[i, j]), (px[i + 1, j], py[i + 1, j]),
                    (px[i + 1, j + 1], py[i + 1, j + 1]), (px[i, j + 1], py[i, j + 1])]
            faces.append((dep, poly, c))
    faces.sort(key=lambda f: f[0])
    for _, poly, col in faces:
        d.polygon(poly, fill=(*col, fill_alpha))

    # 1px 极细网格（alpha 0.09~0.22）
    th_fine = np.linspace(0, 2 * np.pi, 2 * NU - 1)
    s_fine = np.linspace(-1.4, 1.4, 2 * NV - 1)
    for u0 in th_fine[::3]:
        pts = RHO_ITEM(u0) * (np.cos(u0) * E1 + np.sin(u0) * E2) + s_fine[:, None] * K
        x, y, dep = project(pts, phi)
        a = int(alpha * (0.07 + 0.12 * (float(np.mean(dep)) + 1.6) / 3.2))
        d.line(np.stack((x, y), axis=-1).tolist(),
               fill=(206, 244, 232, int(np.clip(a, 0, 255))), width=1)
    for s0 in s_fine[::3]:
        pts = U + s0 * K
        x, y, dep = project(pts, phi)
        a = int(alpha * (0.07 + 0.12 * (float(np.mean(dep)) + 1.6) / 3.2))
        d.line(np.stack((x, y), axis=-1).tolist(),
               fill=(206, 244, 232, int(np.clip(a, 0, 255))), width=1)

    # 暗琥珀等高线：沿柱轴 9 层椭圆截面
    th_c = np.linspace(0, 2 * np.pi, 181)
    for idx, s0 in enumerate(np.linspace(-1.24, 1.24, 9)):
        pts = RHO_ITEM(th_c)[:, None] * (np.cos(th_c)[:, None] * E1 + np.sin(th_c)[:, None] * E2) + s0 * K
        x, y, dep = project(pts, phi)
        a = int(alpha * (0.30 + 0.30 * (float(np.mean(dep)) + 1.6) / 3.2))
        if idx % 3 == 0:
            a = int(a * 1.2)
        d.line(np.stack((x, y), axis=-1).tolist(),
               fill=(*AMBER, int(np.clip(a, 0, 255))), width=1)
    return phi


def RHO_ITEM(th):
    return 1.0 / np.sqrt(np.cos(th) ** 2 + 3.0 * np.sin(th) ** 2)


def draw_geometry(img, t, phi, alpha):
    d = ImageDraw.Draw(img, "RGBA")
    name = phase(t)[0]
    kernel_a = int(alpha * (0.45 if name == "intro" else 1.0))
    axis = np.linspace(-1.55, 1.55, 60)[:, None] * K
    x, y, _ = project(axis, phi)
    d.line(np.stack((x, y), axis=-1).tolist(), fill=(*RED, kernel_a), width=3)

    im_a = int(alpha * rise(t, 8.0) * 0.95)
    if im_a > 4:
        th = np.linspace(0, 2 * np.pi, 181)
        pts = RHO_ITEM(th)[:, None] * (np.cos(th)[:, None] * E1 + np.sin(th)[:, None] * E2)
        x, y, _ = project(pts, phi)
        d.line(np.stack((x, y), axis=-1).tolist(), fill=(*CYAN, im_a), width=3)

    fib_a = int(alpha * rise(t, 12.0) * 0.85)
    if fib_a > 4:
        ss = np.linspace(-1.35, 1.35, 40)[:, None]
        for th0 in (0.35 * np.pi, 1.05 * np.pi, 1.65 * np.pi):
            base = RHO_ITEM(th0) * (np.cos(th0) * E1 + np.sin(th0) * E2)
            x, y, _ = project(base + ss * K, phi)
            d.line(np.stack((x, y), axis=-1).tolist(), fill=(*RED, fib_a), width=2)

    if 4.0 <= t < 8.0:
        s_now = -1.35 + 2.7 * ((t - 4.0) / 4.0)
        pts = np.array([s_now * K])
        x, y, _ = project(pts, phi)
        cx, cy = float(x[0]), float(y[0])
        d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=(*RED, 46))
        d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=(*RED, 235))

    # 轴端标签
    end = np.array([1.42 * K])
    x, y, _ = project(end, phi)
    lx, ly = float(x[0]) + 22, float(y[0]) - 6
    d.rounded_rectangle((lx - 6, ly - 16, lx + 60, ly + 15), radius=4,
                        fill=(19, 18, 17, 205))
    cn(d, (lx, ly), "核方向", 21, RED, anchor="lm")
    if name == "image" or name == "fiber" or name == "final":
        cn(d, (540, 250), "像：椭圆截面", 21, CYAN, anchor="mm")
    return d


def draw_budget(d, alpha, t):
    x0, x1, y0, y1 = 340, 740, 1114, 1146
    w_k = int((x1 - x0) * (1.0 / 3.0))
    r = smooth((t - 17.0) / 1.6)
    d.rounded_rectangle((x0, y0, x0 + w_k, y1), radius=5,
                        fill=(70, 34, 32, int(alpha * 0.85)), outline=(*RED, int(alpha * 0.8)), width=1)
    if r > 0.01:
        right = max(x0 + w_k + 2, int(x0 + (x1 - x0) * r))
        d.rounded_rectangle((x0 + w_k, y0, right, y1), radius=5,
                            fill=(28, 66, 64, int(alpha * 0.85)), outline=(*CYAN, int(alpha * 0.8)), width=1)
    cn(d, (x0 + w_k // 2, (y0 + y1) // 2), "零化度 1", 19, RED)
    if r > 0.45:
        cn(d, ((x0 + w_k + x1) // 2, (y0 + y1) // 2), "秩 2", 19, CYAN)
    cn(d, (x1 + 24, (y0 + y1) // 2), "= 3", 21, TEXT, anchor="lm")


def render_frame(idx: int) -> Image.Image:
    t = min(idx / FPS, DURATION - 1.0 / FPS)
    name, t0, t1, cap, sub = phase(t)
    img = Image.new("RGBA", (W, H), (*BG, 255))
    d = ImageDraw.Draw(img, "RGBA")
    fonts()

    surf_a = int(255 * rise(t, 0.15, 1.5))
    phi = draw_cylinder(img, t, surf_a)
    draw_geometry(img, t, phi, surf_a)

    # 双语标题（整体淡入后常亮，无打字机竖线）
    ta = rise(t, 0.0, 0.7)
    d.text((540, 80), "秩–零化度定理", font=CN_FONT[48],
           fill=(*TEXT, int(255 * ta)), anchor="mm")
    d.text((540, 141), "R A N K  –  N U L L I T Y   T H E O R E M", font=EN_FONT[17],
           fill=(*CYAN, int(255 * ta)), anchor="mm")
    d.text((968, 83), "AIMaker-Lab", font=EN_FONT[17],
           fill=(*GRID, int(255 * ta)), anchor="rm")
    d.line([(70, 176), (1010, 176)], fill=(*GRID, int(120 * ta)), width=1)

    # 固定公式链：只切换高亮
    fy = [970, 1018, 1066]
    for row, key in enumerate(("f2", "f3", "f4")):
        hot = (key == {"intro": "f3", "kernel": "f2", "image": "f3",
                       "fiber": "f3", "final": "f4"}[name])
        d.rounded_rectangle((52, fy[row] - 3, W - 52, fy[row] + 34), radius=5,
                            fill=(28, 30, 34, 210 if hot else 0),
                            outline=(*CYAN, 110) if hot else (0, 0, 0, 0), width=1)
        paste_formula(img, key, W // 2, fy[row], 30, alpha=255 if hot else 170)

    draw_budget(d, 255, t)

    # 底部讲述
    d.rectangle((0, 1170, W, H), fill=(21, 22, 25, 255))
    d.line([(0, 1170), (W, 1170)], fill=(*GRID, 150), width=1)
    d.rectangle((60, 1185, W - 60, 1187), fill=(*GRID, 180))
    d.rectangle((60, 1185, 60 + int((W - 120) * idx / max(1, NFRAMES - 1)), 1187),
                fill=(*CYAN, 230))
    cn(d, (W // 2, 1221), cap, 23, TEXT)
    en(d, (W // 2, 1268), sub, 14, DIM)
    return img.convert("RGB")


def render_preview():
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i * (NFRAMES - 1) / 20)
        render_frame(idx).resize((W // 2, H // 2), Image.LANCZOS).save(
            os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21 ->", out)


def render_full():
    out = os.path.join(HERE, "rn_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-preset", "veryfast", "-crf", "19", out]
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
    ensure_formulas()
    if "--preview" in sys.argv:
        render_preview()
    elif "--frame" in sys.argv:
        n = int(sys.argv[sys.argv.index("--frame") + 1])
        render_frame(n).save(os.path.join(HERE, "frame_%03d.png" % n))
        print("frame saved", n)
    else:
        render_full()
