# -*- coding: utf-8 -*-
"""每日数学动画 · 组合离散 · 鸽巢原理（风格 B 实心曲面复刻）

1080x1350 / 30fps / 22s。纯 numpy + PIL 逐帧，无 Manim、无 LaTeX。
实心曲面：平均负载 z = N/k，横轴盒子数 k，纵轴物品数 N。
暗琥珀等高线 N/k = m 是「保证下限」的临界线：越过第 m 条，必有一盒 >= m+1 件。
逐格朗伯着色 + 1px 极细网格 + 8 层暗琥珀等高线 + 6.3°/s 持续旋转。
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

# ---------- 曲面定义 ----------
KMIN, KMAX = 1.0, 12.0
NMIN, NMAX = 1.0, 24.0
UK, UN = 52, 44
KGRID = np.linspace(KMIN, KMAX, UK)
NGRID = np.linspace(NMIN, NMAX, UN)
KK, NN = np.meshgrid(KGRID, NGRID, indexing="ij")
RR = NN / KK

XW = -1.30 + 2.60 * (KK - KMIN) / (KMAX - KMIN)
YW = -1.30 + 2.60 * (NN - NMIN) / (NMAX - NMIN)
ZW = 1.75 * RR / (RR + 3.0)          # 压缩显示高度；等高线仍按真实 N/k=m 画

CX, CY, SCALE = 540.0, 596.0, 168.0
LEVELS = (1.0, 2.0, 3.0, 4.0, 5.0, 7.0, 10.0, 14.0)   # 8 层暗琥珀等高线

CN_FONT = {}
EN_FONT = {}


def fonts():
    if not CN_FONT:
        for px in (46, 26, 23, 21, 19, 17):
            CN_FONT[px] = ImageFont.truetype(FONT_CN, px)
        for px in (21, 17, 14, 12):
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


def math_png(expr: str, path: str, fontsize: int = 26) -> Image.Image:
    fig = Figure(figsize=(0.01, 0.01), dpi=320)
    fig.patch.set_alpha(0.0)
    fig.text(0.0, 0.0, expr, fontsize=fontsize, color="#ffffff",
             ha="left", va="bottom")
    fig.savefig(path, dpi=320, transparent=True, bbox_inches="tight", pad_inches=0.02)
    return Image.open(path).convert("RGBA")


FORMULA_TEX = {
    "f1": r"$n+1\ \mathrm{pigeons},\ n\ \mathrm{holes}\ \Rightarrow\ \exists\,\mathrm{hole}\geq 2$",
    "f2": r"$\mathrm{average}\ \bar{x}=N/k\ \Rightarrow\ \exists\,\mathrm{box}\ x_i\geq\bar{x}$",
    "f3": r"$N>k(m-1)\ \Rightarrow\ \exists\,\mathrm{box}\ x_i\geq m$",
    "f4": r"$\mathrm{guarantee}=\left\lceil N/k\right\rceil\ \Rightarrow\ m=\lfloor(N-1)/k\rfloor+1$",
    "f5": r"$N=10,\ k=3\ \Rightarrow\ \lceil 10/3\rceil=4:\ 4,3,3$",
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
                  height: float, alpha: int = 255, maxw: int = 960):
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


PHASES = [
    ("intro", 0.0, 4.0,
     "n+1 只鸽子飞进 n 个鸽巢：必有一个巢里至少 2 只",
     "N+1 PIGEONS INTO N HOLES: ONE HOLE HOLDS AT LEAST TWO"),
    ("average", 4.0, 8.0,
     "平均负载 N/k：不管怎么放，总有一个巢不低于平均值",
     "AVERAGE LOAD N/K: SOME HOLE REACHES AT LEAST THE AVERAGE"),
    ("contour", 8.0, 13.0,
     "等高线 N/k = m：越过第 m 条，保证下限就升到 m+1",
     "LEVEL SETS N/K = M: THE GUARANTEED BOUND STEPS UP"),
    ("bins", 13.0, 17.5,
     "最均匀的放法也要堆到 ceil(N/k)：10 只进 3 巢 = 4,3,3",
     "EVEN THE BALANCED PACKING REACHES CEIL(N/K): 10 INTO 3 = 4,3,3"),
    ("final", 17.5, DURATION,
     "推广：N 件物品放进 k 个盒子，必有一盒至少 ceil(N/k) 件",
     "GENERALIZED: N ITEMS INTO K BOXES, SOME BOX HOLDS AT LEAST CEIL(N/K)"),
]


def phase_at(t):
    for p in PHASES:
        if t < p[1]:
            return p
    return PHASES[-1]


KEYS = [(0.0, 12.0, 13.0), (4.0, 12.0, 13.0), (7.5, 3.0, 8.0),
        (11.0, 3.0, 10.0), (DURATION, 3.0, 10.0)]


def marker_at(t):
    for i in range(len(KEYS) - 1):
        t0, k0, n0 = KEYS[i]
        t1, k1, n1 = KEYS[i + 1]
        if t <= t1:
            u = smooth((t - t0) / (t1 - t0)) if t1 > t0 else 0.0
            return k0 + (k1 - k0) * u, n0 + (n1 - n0) * u
    return KEYS[-1][1], KEYS[-1][2]


def guarantee(k, N):
    return int(math.ceil(N / k - 1e-9))


def balanced(k, N):
    k = int(round(k)); N = int(round(N))
    q, r = divmod(N, k)
    return [q + 1] * r + [q] * (k - r)


def project(P, phi):
    ca, sa = np.cos(phi), np.sin(phi)
    Xr = P[..., 0] * ca - P[..., 1] * sa
    Yr = P[..., 0] * sa + P[..., 1] * ca
    px = CX + Xr * SCALE
    py = CY - P[..., 2] * SCALE * 0.92 + Yr * SCALE * 0.38
    return px, py, Yr + 0.45 * P[..., 2]


def surface_normals(phi):
    dZdX, dZdY = np.gradient(ZW, XW[:, 0], YW[0, :])
    nx, ny, nz = -dZdX, -dZdY, np.ones_like(ZW)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    ca, sa = np.cos(phi), np.sin(phi)
    nrx = nx * ca - ny * sa
    nry = nx * sa + ny * ca
    nrz = nz
    facing = nry + 0.42 * nrz
    flip = facing < 0
    nrx, nry, nrz = [np.where(flip, -v, v) for v in (nrx, nry, nrz)]
    return nrx, nry, nrz, flip


def draw_base(d, phi, alpha):
    z0 = -0.06
    mint = (148, 204, 192)
    for i in range(9):
        x = -1.30 + 2.60 * i / 8
        pts = np.stack((np.full(41, x), np.linspace(-1.3, 1.3, 41), np.full(41, z0)), axis=-1)
        px, py, _ = project(pts, phi)
        d.line(np.stack((px, py), axis=-1).tolist(), fill=(*mint, int(alpha * 0.05)), width=1)
    for j in range(9):
        y = -1.30 + 2.60 * j / 8
        pts = np.stack((np.linspace(-1.3, 1.3, 41), np.full(41, y), np.full(41, z0)), axis=-1)
        px, py, _ = project(pts, phi)
        d.line(np.stack((px, py), axis=-1).tolist(), fill=(*mint, int(alpha * 0.05)), width=1)


def contour_points(m):
    k0 = max(KMIN, NMIN / m)
    k1 = min(KMAX, NMAX / m)
    if k1 <= k0:
        return None
    kk = np.linspace(k0, k1, 120)
    nn = m * kk
    xw = -1.30 + 2.60 * (kk - KMIN) / (KMAX - KMIN)
    yw = -1.30 + 2.60 * (nn - NMIN) / (NMAX - NMIN)
    zw = 1.75 * m / (m + 3.0)
    return np.stack((xw, yw, np.full_like(kk, zw)), axis=-1)


def draw_surface(img, t, alpha, hot_level=None):
    d = ImageDraw.Draw(img, "RGBA")
    phi = np.deg2rad(52.0 + 6.3 * t)

    P = np.stack((XW, YW, ZW), axis=-1)
    px, py, depth = project(P, phi)
    nrx, nry, nrz, flip = surface_normals(phi)
    lx, ly, lz = -0.40, 0.55, 0.72
    nl = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / nl, ly / nl, lz / nl
    lam = np.maximum(0.0, nrx * lx + nry * ly + nrz * lz)
    zr = (RR - RR.min()) / (RR.max() - RR.min() + 1e-9)
    tone = np.clip((0.24 * zr + 0.76 * lam) * np.where(flip, 0.70, 1.0), 0.0, 1.15)

    draw_base(d, phi, alpha)

    lo = np.array((38, 106, 110), dtype=float)
    hi = np.array((178, 224, 212), dtype=float)
    fill_alpha = int(alpha * 0.86)
    faces = []
    for i in range(UK - 1):
        for j in range(UN - 1):
            dep = float(0.25 * (depth[i, j] + depth[i + 1, j]
                                + depth[i + 1, j + 1] + depth[i, j + 1]))
            tone_c = float(0.6 * tone[i, j] + 0.4 * tone[i + 1, j + 1])
            spec = max(0.0, (tone_c - 0.86) / 0.29) ** 2 * 24.0
            col = lo + (hi - lo) * min(1.0, tone_c) + spec
            c = tuple(int(np.clip(v, 0, 255)) for v in col)
            poly = [(px[i, j], py[i, j]), (px[i + 1, j], py[i + 1, j]),
                    (px[i + 1, j + 1], py[i + 1, j + 1]), (px[i, j + 1], py[i, j + 1])]
            faces.append((dep, poly, c))
    faces.sort(key=lambda f: f[0])
    for _, poly, col in faces:
        d.polygon(poly, fill=(*col, fill_alpha))

    # 1px 极细网格
    for k0 in KGRID[::3]:
        xw = -1.30 + 2.60 * (k0 - KMIN) / (KMAX - KMIN)
        pts = np.stack((np.full(UN, xw), YW[0, :], 1.75 * (NGRID / k0) / (NGRID / k0 + 3.0)), axis=-1)
        x, y, dep = project(pts, phi)
        a = int(alpha * (0.08 + 0.13 * (float(np.mean(dep)) + 1.0) / 2.0))
        d.line(np.stack((x, y), axis=-1).tolist(),
               fill=(206, 244, 232, int(np.clip(a, 0, 255))), width=1)
    for n0 in NGRID[::3]:
        yw = -1.30 + 2.60 * (n0 - NMIN) / (NMAX - NMIN)
        zz = 1.75 * (n0 / KGRID) / (n0 / KGRID + 3.0)
        pts = np.stack((XW[:, 0], np.full(UK, yw), zz), axis=-1)
        x, y, dep = project(pts, phi)
        a = int(alpha * (0.08 + 0.13 * (float(np.mean(dep)) + 1.0) / 2.0))
        d.line(np.stack((x, y), axis=-1).tolist(),
               fill=(206, 244, 232, int(np.clip(a, 0, 255))), width=1)

    # 暗琥珀等高线：N/k = m（保证下限临界线）
    for idx, m in enumerate(LEVELS):
        pts = contour_points(m)
        if pts is None:
            continue
        x, y, dep = project(pts, phi)
        base_a = 0.30 + 0.26 * (float(np.mean(dep)) + 1.0) / 2.0
        if hot_level is not None and abs(m - hot_level) < 1e-6:
            a = int(alpha * min(1.0, base_a + 0.45))
            d.line(np.stack((x, y), axis=-1).tolist(),
                   fill=(*GOLD, int(np.clip(a, 0, 255))), width=3)
            # 底座投影
            zp = np.stack((pts[..., 0], pts[..., 1], np.full(len(pts), -0.06)), axis=-1)
            bx, by, _ = project(zp, phi)
            d.line(np.stack((bx, by), axis=-1).tolist(), fill=(*AMBER, int(alpha * 0.22)), width=1)
        else:
            a = int(alpha * base_a)
            if idx == len(LEVELS) - 1:
                a = int(a * 1.18)
            d.line(np.stack((x, y), axis=-1).tolist(),
                   fill=(*AMBER, int(np.clip(a, 0, 255))), width=1)
    return phi


def draw_marker(img, t, phi, alpha):
    d = ImageDraw.Draw(img, "RGBA")
    k, N = marker_at(t)
    xw = -1.30 + 2.60 * (k - KMIN) / (KMAX - KMIN)
    yw = -1.30 + 2.60 * (N - NMIN) / (NMAX - NMIN)
    z = 1.75 * (N / k) / (N / k + 3.0)
    px, py, _ = project(np.array([[xw, yw, z]]), phi)
    bx, by, _ = project(np.array([[xw, yw, -0.06]]), phi)
    mx, my = float(px[0]), float(py[0])
    d.line([(mx, my), (float(bx[0]), float(by[0]))], fill=(*GOLD, int(alpha * 0.45)), width=1)
    d.ellipse((mx - 11, my - 11, mx + 11, my + 11), fill=(*GOLD, 46))
    d.ellipse((mx - 5, my - 5, mx + 5, my + 5), fill=(*GOLD, int(alpha * 0.96)))
    g = guarantee(k, N)
    cn(d, (mx, my - 24), "%d 件 / %d 盒, 下限 %d" % (int(round(N)), int(round(k)), g),
       19, GOLD, anchor="mm")
    return k, N


def draw_bins(img, t, alpha):
    d = ImageDraw.Draw(img, "RGBA")
    k, N = marker_at(t)
    ki = int(round(k)); Ni = int(round(N))
    vals = balanced(ki, Ni)
    mx = max(vals)
    g = guarantee(ki, Ni)
    box = (70, 836, 1010, 960)
    d.rounded_rectangle(box, radius=7, fill=(24, 25, 27, 224), outline=(*GRID, 130), width=1)
    cn(d, (94, 857), "最均匀分配（最满的盒子 = ceil(N/k) = %d）" % g, 19, DIM, anchor="lm")
    en(d, (986, 858), "k=%d  N=%d  max>=%d" % (ki, Ni, g), 14, DIM, anchor="rm")

    n = len(vals)
    if n <= 4:
        bw, gap = 34, 18
    elif n <= 6:
        bw, gap = 24, 12
    elif n <= 9:
        bw, gap = 15, 8
    else:
        bw, gap = 9, 5
    total = n * bw + (n - 1) * gap
    x0 = 540 - total / 2
    ytop = 882
    rowh = 15
    rows_cap = max(4, mx)
    for i, v in enumerate(vals):
        bx0 = x0 + i * (bw + gap)
        full = (v == mx)
        col = RED if full else CYAN
        d.rounded_rectangle((bx0, ytop, bx0 + bw, ytop + rowh * rows_cap), radius=2,
                            fill=(40, 42, 46, 220), outline=(*GRID, 110), width=1)
        br = min(6.0, (bw - 4) / 2.0)
        bcx = bx0 + bw / 2.0
        for r in range(v):
            cy = ytop + rowh * rows_cap - 8 - r * rowh
            d.ellipse((bcx - br, cy - br, bcx + br, cy + br), fill=(*col, int(alpha * 0.95)))
        if full:
            d.line([(bx0 - 1, ytop - 2), (bx0 + bw + 1, ytop - 2)], fill=(*RED, int(alpha * 0.9)), width=2)


def hot_level_at(t):
    name = phase_at(t)[0]
    if name == "contour":
        u = (t - 8.0) / 5.0
        return LEVELS[min(len(LEVELS) - 1, int(u * len(LEVELS)))]
    return None


def hot_formula(name):
    return {"intro": "f1", "average": "f2", "contour": "f3",
            "bins": "f5", "final": "f4"}[name]


def render_frame(idx: int) -> Image.Image:
    t = min(idx / FPS, DURATION - 1.0 / FPS)
    name, t0, t1, cap, sub = phase_at(t)
    img = Image.new("RGBA", (W, H), (*BG, 255))
    d = ImageDraw.Draw(img, "RGBA")
    fonts()

    surf_a = int(255 * rise(t, 0.15, 1.4))
    phi = draw_surface(img, t, surf_a, hot_level_at(t))
    draw_marker(img, t, phi, surf_a)
    draw_bins(img, t, surf_a)

    # 双语标题（整体淡入后常亮，无打字机竖线）
    ta = rise(t, 0.0, 0.7)
    d.text((540, 80), "鸽巢原理", font=CN_FONT[46],
           fill=(*TEXT, int(255 * ta)), anchor="mm")
    d.text((540, 141), "P I G E O N H O L E   P R I N C I P L E", font=EN_FONT[17],
           fill=(*CYAN, int(255 * ta)), anchor="mm")
    d.text((968, 83), "AIMaker-Lab", font=EN_FONT[17],
           fill=(*GRID, int(255 * ta)), anchor="rm")
    d.line([(70, 176), (1010, 176)], fill=(*GRID, int(120 * ta)), width=1)

    # 固定公式链：只切换高亮
    fy = [978, 1020, 1062, 1104, 1146]
    hot = hot_formula(name)
    for row, key in enumerate(("f1", "f2", "f3", "f4", "f5")):
        on = (key == hot)
        d.rounded_rectangle((52, fy[row] - 3, W - 52, fy[row] + 30), radius=5,
                            fill=(28, 30, 34, 210 if on else 0),
                            outline=(*CYAN, 110) if on else (0, 0, 0, 0), width=1)
        paste_formula(img, key, W // 2, fy[row], 26, alpha=255 if on else 165)

    # 底部讲述
    d.rectangle((0, 1194, W, H), fill=(21, 22, 25, 255))
    d.line([(0, 1194), (W, 1194)], fill=(*GRID, 150), width=1)
    d.rectangle((60, 1208, W - 60, 1210), fill=(*GRID, 180))
    d.rectangle((60, 1208, 60 + int((W - 120) * idx / max(1, NFRAMES - 1)), 1210),
                fill=(*CYAN, 230))
    cn(d, (W // 2, 1243), cap, 23, TEXT)
    en(d, (W // 2, 1290), sub, 14, DIM)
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
    out = os.path.join(HERE, "pigeonhole_silent.mp4")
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
