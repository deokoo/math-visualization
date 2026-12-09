# -*- coding: utf-8 -*-
"""每日数学动画 · 线性代数入门 · 张成空间与线性相关（风格 B 实心曲面复刻）

1080x1350 / 30fps / 22s。纯 numpy + PIL 逐帧，无 Manim、无 LaTeX。
实心张成面：P(s,t)=s·a + t·b，s,t∈[-1,1]，b 的方向随 θ 从 78° 转到 3°；
θ 大 → a,b 线性无关 → 张成一个平面（dim 2，det≠0）；
θ→0 → a,b 共线 → 张成面塌缩成一条直线（dim 1，det→0）。
逐格朗伯着色 + 1px 极细网格 + 暗琥珀等值圈 + 6.3°/s 持续旋转。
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

AX = 1.30
BX = 1.10
BZ = 0.55
A = np.array([AX, 0.0, 0.0])

NS, NT = 40, 28
S = np.linspace(-1.0, 1.0, NS)
T = np.linspace(-1.0, 1.0, NT)
SS, TT = np.meshgrid(S, T, indexing="ij")


def b_vec(deg):
    th = np.deg2rad(deg)
    return BX * np.array([np.cos(th), np.sin(th), BZ * np.sin(th)])


def theta_at(t):
    def sm(x):
        x = float(np.clip(x, 0.0, 1.0))
        return x * x * (3.0 - 2.0 * x)
    if t < 8.0:
        return 78.0
    if t < 13.0:
        return 78.0 - 53.0 * sm((t - 8.0) / 5.0)
    if t < 17.5:
        return 25.0 - 22.0 * sm((t - 13.0) / 4.5)
    return 3.0 + 3.0 * sm((t - 17.5) / 2.0)  # 结论阶段保持塌缩（近共线）


def math_png(expr: str, path: str, fontsize: int = 26) -> Image.Image:
    fig = Figure(figsize=(0.01, 0.01), dpi=320)
    fig.patch.set_alpha(0.0)
    fig.text(0.0, 0.0, expr, fontsize=fontsize, color="#ffffff",
             ha="left", va="bottom")
    fig.savefig(path, dpi=320, transparent=True, bbox_inches="tight", pad_inches=0.02)
    return Image.open(path).convert("RGBA")


FORMULA_TEX = {
    "f1": r"$V=\mathrm{span}\{a,b\}=\{sa+tb\;:\;s,t\in\mathbb{R}\}$",
    "f2": r"$s=2,\ t=3\ \Rightarrow\ 2a+3b\in V$",
    "f3": r"$b=\lambda a\ \Rightarrow\ \det=0,\ \dim V=1$",
    "f4": r"$b\neq\lambda a\ \Rightarrow\ \det\neq0,\ \dim V=2$",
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


PHASES = [
    ("intro", 0.0, 4.0, "a,b 不共线：所有 s·a+t·b 铺满一个平面，就是它们的张成空间", "TWO NON-COLLINEAR VECTORS SPAN A PLANE"),
    ("comb", 4.0, 8.0, "两个自由参数 s,t：任意伸缩再相加，仍落在同一张平面里", "TWO FREE PARAMETERS SWEEP THE WHOLE PLANE"),
    ("tilt", 8.0, 13.0, "把 b 转向 a：夹角变小，张开面积缩小，平面正在收窄", "TILT b TOWARD a: THE SPANNED AREA SHRINKS"),
    ("collapse", 13.0, 17.5, "b = λa 共线：只剩一个方向，张成空间塌缩成一条直线", "b = λa: THE PLANE COLLAPSES TO A LINE"),
    ("final", 17.5, DURATION, "无关→平面(dim2, det≠0)；相关→直线(dim1, det=0)", "INDEPENDENT → PLANE (dim 2) / DEPENDENT → LINE (dim 1)"),
]


def phase(t):
    for name, t0, t1, cap, sub in PHASES:
        if t < t1:
            return name, t0, t1, cap, sub
    return PHASES[-1]


CX, CY, SCALE = 540.0, 600.0, 175.0


def project(P, phi):
    ca, sa = np.cos(phi), np.sin(phi)
    Xr = P[..., 0] * ca - P[..., 1] * sa
    Yr = P[..., 0] * sa + P[..., 1] * ca
    px = CX + Xr * SCALE
    py = CY - P[..., 2] * SCALE * 0.92 + Yr * SCALE * 0.38
    return px, py, Yr + 0.42 * P[..., 2]


def draw_base(d, phi, alpha):
    z0 = -0.95
    mint = (148, 204, 192)
    for k in range(1, 9):
        rr = 0.28 + 1.30 * k / 9
        th = np.linspace(0, 2 * np.pi, 145)
        pts = np.stack((rr * np.cos(th), rr * np.sin(th), np.full_like(th, z0)), axis=-1)
        px, py, _ = project(pts, phi)
        d.line(np.stack((px, py), axis=-1).tolist(),
               fill=(*mint, int(alpha * (0.03 + 0.06 * k / 9))), width=1)


def draw_span_surface(img, t, alpha, b):
    d = ImageDraw.Draw(img, "RGBA")
    phi = np.deg2rad(55.0 + 6.3 * t)

    P = SS[..., None] * A + TT[..., None] * b
    px, py, depth = project(P, phi)

    n = np.cross(A, b)
    n = n / (np.linalg.norm(n) + 1e-12)
    nrx = n[0] * np.cos(phi) - n[1] * np.sin(phi)
    nry = n[0] * np.sin(phi) + n[1] * np.cos(phi)
    nz = n[2]
    facing = nry + 0.42 * nz
    flip = facing < 0
    nrx, nry, nz = [np.where(flip, -v, v) for v in (nrx, nry, nz)]
    lx, ly, lz = -0.40, 0.55, 0.72
    nl = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / nl, ly / nl, lz / nl
    lam = np.maximum(0.0, nrx * lx + nry * ly + nz * lz)
    zr = (P[..., 2] + 0.7) / 1.4
    tone = np.clip((0.26 * zr + 0.74 * lam) * np.where(flip, 0.72, 1.0), 0.0, 1.15)

    draw_base(d, phi, alpha)

    lo = np.array((38, 106, 110), dtype=float)
    hi = np.array((178, 224, 212), dtype=float)
    fill_alpha = int(alpha * 0.86)
    faces = []
    for i in range(NS - 1):
        for j in range(NT - 1):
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

    # 1px 极细网格（alpha 0.09~0.22）
    for s0 in S[::2]:
        pts = s0 * A + T[:, None] * b
        x, y, dep = project(pts, phi)
        a = int(alpha * (0.08 + 0.13 * (float(np.mean(dep)) + 1.0) / 2.0))
        d.line(np.stack((x, y), axis=-1).tolist(),
               fill=(206, 244, 232, int(np.clip(a, 0, 255))), width=1)
    for t0 in T[::2]:
        pts = S[:, None] * A + t0 * b
        x, y, dep = project(pts, phi)
        a = int(alpha * (0.08 + 0.13 * (float(np.mean(dep)) + 1.0) / 2.0))
        d.line(np.stack((x, y), axis=-1).tolist(),
               fill=(206, 244, 232, int(np.clip(a, 0, 255))), width=1)

    # 暗琥珀等值圈：ρ(s,t)=const，随共线过程被压成线段
    psi = np.linspace(0, 2 * np.pi, 181)
    for idx, rho in enumerate((0.30, 0.52, 0.74, 0.96)):
        ss = rho * np.cos(psi)
        tt = rho * np.sin(psi)
        pts = ss[:, None] * A + tt[:, None] * b
        x, y, dep = project(pts, phi)
        a = int(alpha * (0.34 + 0.26 * (float(np.mean(dep)) + 1.0) / 2.0))
        if idx == 3:
            a = int(a * 1.18)
        d.line(np.stack((x, y), axis=-1).tolist(),
               fill=(*AMBER, int(np.clip(a, 0, 255))), width=1)
    return phi, n


def draw_arrow(d, phi, vec, color, width=4, alpha=255):
    p0 = project(np.array([[0.0, 0.0, 0.0]]), phi)
    p1 = project(vec[None, :], phi)
    x0, y0 = float(p0[0][0]), float(p0[1][0])
    x1, y1 = float(p1[0][0]), float(p1[1][0])
    d.line([(x0, y0), (x1, y1)], fill=(*color, alpha), width=width)
    ang = math.atan2(y1 - y0, x1 - x0)
    L = 16
    for off in (2.55, -2.55):
        d.line([(x1, y1), (x1 + L * math.cos(ang + off), y1 + L * math.sin(ang + off))],
               fill=(*color, alpha), width=width)


def draw_comb_point(img, t, phi, b, alpha):
    d = ImageDraw.Draw(img, "RGBA")
    name = phase(t)[0]
    if name != "comb":
        return
    u = (t - 4.0) / 4.0
    s_now = -1.0 + 2.0 * u
    t_now = 0.85 * math.sin(2 * math.pi * 1.5 * u)
    P = s_now * A + t_now * b
    x, y, _ = project(P[None, :], phi)
    cx, cy = float(x[0]), float(y[0])
    d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=(*GOLD, 48))
    d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=(*GOLD, int(alpha * 0.95)))


def draw_geometry(img, t, phi, b, alpha, det):
    d = ImageDraw.Draw(img, "RGBA")
    name = phase(t)[0]
    # a 固定（青），b 转动（红）
    draw_arrow(d, phi, A, CYAN, width=4, alpha=int(alpha * 0.95))
    ba = int(alpha * 0.95)
    draw_arrow(d, phi, b, RED, width=4, alpha=ba)

    # 原点
    ox, oy, _ = project(np.array([[0.0, 0.0, 0.0]]), phi)
    d.ellipse((float(ox[0]) - 4, float(oy[0]) - 4, float(ox[0]) + 4, float(oy[0]) + 4),
              fill=(*TEXT, int(alpha * 0.9)))

    # 向量标签
    ax, ay, _ = project((A * 1.08)[None, :], phi)
    cn(d, (float(ax[0]), float(ay[0]) - 8), "a", 26, CYAN, anchor="mm")
    bx, by, _ = project((b * 1.12)[None, :], phi)
    cn(d, (float(bx[0]), float(by[0]) - 8), "b", 26, RED, anchor="mm")

    # 夹角提示（tilt 阶段）
    if name == "tilt":
        cn(d, (540, 258), "b 正在转向 a · 面积收紧", 21, AMBER, anchor="mm")
    if name == "collapse":
        cn(d, (540, 258), "b = λa ：共线 → 张成退化", 23, RED, anchor="mm")

    draw_comb_point(img, t, phi, b, alpha)

    # 行列式读数框（中下方）：张开面积 ∝ det
    deg = theta_at(t)
    det_max = 1.43 * math.sin(math.radians(78.0))
    frac = det / det_max if det_max > 0 else 0.0
    box = (150, 900, 930, 958)
    d.rounded_rectangle(box, radius=7, fill=(24, 25, 27, 220),
                        outline=(*GRID, 120), width=1)
    cn(d, (196, 929), "张开面积", 21, DIM, anchor="lm")
    # 面积条
    bx0, bx1, by = 330, 610, 929
    d.rounded_rectangle((bx0, by - 7, bx1, by + 7), radius=5, fill=(45, 47, 50, 255))
    if frac > 0.005:
        d.rounded_rectangle((bx0, by - 7, bx0 + int((bx1 - bx0) * min(1.0, frac)), by + 7),
                            radius=5, fill=(*CYAN, 235))
    col = CYAN if frac > 0.12 else RED
    en(d, (900, 929), "det = %+.3f" % det, 21, col, anchor="rm")
    return d


def render_frame(idx: int) -> Image.Image:
    t = min(idx / FPS, DURATION - 1.0 / FPS)
    name, t0, t1, cap, sub = phase(t)
    img = Image.new("RGBA", (W, H), (*BG, 255))
    d = ImageDraw.Draw(img, "RGBA")
    fonts()

    deg = theta_at(t)
    b = b_vec(deg)
    det = AX * b[1] - 0.0 * b[0]

    surf_a = int(255 * rise(t, 0.15, 1.4))
    phi, n = draw_span_surface(img, t, surf_a, b)
    draw_geometry(img, t, phi, b, surf_a, det)

    # 双语标题（整体淡入后常亮，无打字机竖线）
    ta = rise(t, 0.0, 0.7)
    d.text((540, 80), "张成空间与线性相关", font=CN_FONT[46],
           fill=(*TEXT, int(255 * ta)), anchor="mm")
    d.text((540, 141), "S P A N   /   L I N E A R   I N D E P E N D E N C E", font=EN_FONT[17],
           fill=(*CYAN, int(255 * ta)), anchor="mm")
    d.text((968, 83), "AIMaker-Lab", font=EN_FONT[17],
           fill=(*GRID, int(255 * ta)), anchor="rm")
    d.line([(70, 176), (1010, 176)], fill=(*GRID, int(120 * ta)), width=1)

    # 固定公式链：只切换高亮
    fy = [975, 1019, 1063, 1107]
    hot_key = {"intro": "f1", "comb": "f2", "tilt": "f4",
               "collapse": "f3", "final": "f3"}[name]
    for row, key in enumerate(("f1", "f2", "f3", "f4")):
        hot = (key == hot_key)
        d.rounded_rectangle((52, fy[row] - 3, W - 52, fy[row] + 30), radius=5,
                            fill=(28, 30, 34, 210 if hot else 0),
                            outline=(*CYAN, 110) if hot else (0, 0, 0, 0), width=1)
        paste_formula(img, key, W // 2, fy[row], 26, alpha=255 if hot else 165)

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
    out = os.path.join(HERE, "span_silent.mp4")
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
