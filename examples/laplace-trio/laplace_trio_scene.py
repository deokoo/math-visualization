#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Manim 数学动画：拉普拉斯算子与三大方程（复刻参考视频）
  Laplace / heat / wave：三格并排 → 依次特写 → 回到三格。

与系列前作同风格：
  - 1080x1350 竖屏、30fps、约 22.3s
  - 公式全程固定（mathtext 预渲染 PNG），只动曲面 / 等高线 / 参数
  - 无 LaTeX；暗色底 #101113；青绿网格曲面 + 橙/灰等高线底面
  - 顶部中文主题 + 英文标题，整体淡入后常亮，无打字机竖线
  - 品牌水印 AIMaker-Lab

运行：
    python precheck.py
    manim -pql preview_scene.py LaplaceTrio
    python check_frames.py
    manim -pqh laplace_trio_scene.py LaplaceTrio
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

DURATION = 32.00
RES_W, RES_H = 1080, 1350
BG_RGB = (19, 18, 17)


def _make_vignette():
    yy, xx = np.mgrid[0:RES_H, 0:RES_W]
    r = np.sqrt(((xx - RES_W / 2) / (RES_W * 0.72)) ** 2
                + ((yy - RES_H / 2) / (RES_H * 0.72)) ** 2)
    a = np.clip((r - 0.35) * 70.0, 0.0, 42.0).astype(np.uint8)
    arr = np.zeros((RES_H, RES_W, 4), dtype=np.uint8)
    arr[..., 3] = a
    return Image.fromarray(arr, mode="RGBA")


VIGNETTE = _make_vignette()

C_TEXT = (236, 232, 220)
C_GRID = (104, 110, 114)
C_GRID_DIM = (66, 70, 74)
C_CYAN = (74, 214, 200)
C_RED = (232, 96, 82)
C_ORANGE = (238, 148, 72)

M_CYAN = "#4AD6C8"
M_TEXT = "#ECE8DC"

_SERIF = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSerif.ttf")
_SANS = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf")

PIX_LABEL = ImageFont.truetype(_SANS, 25)
PIX_LABEL_BIG = ImageFont.truetype(_SANS, 34)
PIX_LABEL_HUGE = ImageFont.truetype(
    str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans-Bold.ttf"), 64)
PIX_FORMULA = ImageFont.truetype(_SANS, 30)
PIX_FORMULA_BIG = ImageFont.truetype(_SANS, 42)
PIX_CN = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 28)
PIX_CN_SMALL = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 23)

# ---------------------------------------------------------------------------
# 无 LaTeX 公式预渲染（matplotlib mathtext → PNG）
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
    fig.text(0.01, 0.5, expr, fontsize=px,
             color="#ECE8DC", ha="left", va="center")
    canvas.draw()
    arr = np.asarray(canvas.buffer_rgba()).copy()
    im = Image.fromarray(arr, mode="RGBA")
    bbox = im.getchannel("A").getbbox()
    im = im.crop(bbox) if bbox else Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    _MATH_CACHE[key] = im
    return im


FORMULAS = {
    "laplace": math_png(r"$\nabla^2 u=0$", 30),
    "heat": math_png(r"$\nabla^2 u=\frac{\partial u}{\partial t}$", 30),
    "wave": math_png(r"$\nabla^2 u=\frac{\partial^2 u}{\partial t^2}$", 30),
}


def paste_formula(img: Image.Image, key: str, center_x: int, top_y: int,
                  height: int, alpha: int = 255):
    src = FORMULAS[key]
    scale = height / src.height
    w = max(1, int(src.width * scale))
    h = max(1, int(src.height * scale))
    tile = src.resize((w, h), Image.Resampling.LANCZOS)
    if alpha < 255:
        tile = tile.copy()
        a = tile.getchannel("A").point(lambda v: v * alpha // 255)
        tile.putalpha(a)
    img.alpha_composite(tile, (int(center_x - w / 2), int(top_y)))


def paste_label_formula(img: Image.Image, key: str, center_x: float,
                        top_y: float, height: float, alpha: int = 255):
    """原片底部是「标签 + 公式」同一行，不是只有公式。"""
    names = {"laplace": "Laplace", "heat": "heat", "wave": "wave"}
    d = ImageDraw.Draw(img, "RGBA")
    font = PIX_LABEL if height < 55 else PIX_LABEL_BIG
    label = names[key]
    box = d.textbbox((0, 0), label, font=font)
    lw = box[2] - box[0]
    gap = 14 if height < 55 else 20
    src = FORMULAS[key]
    fw = max(1, int(src.width * height / src.height))
    x0 = int(center_x - (lw + gap + fw) / 2)
    d.text((x0, top_y + (height - (box[3] - box[1])) / 2 - box[1]),
           label, font=font, fill=(*C_TEXT, alpha))
    paste_formula(img, key, x0 + lw + gap + fw / 2, top_y, height, alpha)


def text_img(text: str, px: int, color=C_TEXT, height=0.3) -> ImageMobject:
    img = Image.new("RGBA", (1600, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(_SERIF, px)
    d.text((20, 20), text, font=font, fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


def cn_text(text: str, px: int, color=C_TEXT, height=0.3) -> ImageMobject:
    img = Image.new("RGBA", (1900, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", px)
    d.text((20, 16), text, font=font, fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


# ---------------------------------------------------------------------------
# 分镜时间轴（场景内时间；成片约晚 1s 因片头淡入）
# ---------------------------------------------------------------------------
# 时间轴与原片一致：三格 0-5s → Laplace 特写 5-11s → heat 11-16s
# → wave 16-22s → 拉回三格 22-32s；每次切换用 1s 镜头推进而非淡入淡出。
PHASES = [
    ("trio",      0.00,  5.00),
    ("zoom_lap",  5.00,  6.00),
    ("laplace",   6.00, 11.00),
    ("zoom_heat",11.00, 12.00),
    ("heat",     12.00, 16.00),
    ("zoom_wave",16.00, 17.00),
    ("wave",     17.00, 22.00),
    ("unzoom",   22.00, 23.00),
    ("trio2",    23.00, DURATION),
]

NARR = [
    ("trio",    "同一个拉普拉斯算子写出三种命运：稳态、扩散与振动", C_TEXT),
    ("laplace", "u_xx+u_yy=0 没有时间项：曲面像绷紧的膜，处处曲率平衡", C_CYAN),
    ("heat",    "u_t=u_xx+u_yy 只有一阶时间：热量从峰值向外抹平", C_ORANGE),
    ("wave",    "u_tt=u_xx+u_yy 带二阶时间：扰动往返传播，形成驻波环", C_CYAN),
    ("trio2",   "三行方程只差时间导数的阶数，却决定完全不同的世界", C_TEXT),
]

TRIO_KINDS = ("laplace", "heat", "wave")
TRIO_SLOT = {"laplace": (195.0, 700.0), "heat": (545.0, 700.0),
             "wave": (895.0, 700.0)}
TRIO_SIZE = (280.0, 380.0)
CLOSE_POS = (540.0, 570.0)
CLOSE_SIZE = (520.0, 420.0)


def phase_info(t: float):
    for name, t0, t1 in PHASES:
        if t < t1:
            return name, (t - t0) / (t1 - t0)
    return "trio2", 1.0


def smooth(x: float) -> float:
    x = float(np.clip(x, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


def layout(t: float):
    """返回 {kind: (cx, cy, w, h, alpha, n)}，镜头推进靠几何插值实现。"""
    name, prog = phase_info(t)
    p = smooth(prog)
    out = {}
    if name in ("trio", "trio2"):
        for k in TRIO_KINDS:
            cx, cy = TRIO_SLOT[k]
            out[k] = (cx, cy, *TRIO_SIZE, 1.0, 26)
        return out
    focus = {"zoom_lap": "laplace", "laplace": "laplace",
             "zoom_heat": "heat", "heat": "heat",
             "zoom_wave": "wave", "wave": "wave", "unzoom": "wave"}[name]
    z = p if name.startswith("zoom_") else (0.0 if name == "unzoom" else 1.0)
    for k in TRIO_KINDS:
        cx, cy = TRIO_SLOT[k]
        if k == focus:
            a = z
            out[k] = (cx + (CLOSE_POS[0] - cx) * a,
                      cy + (CLOSE_POS[1] - cy) * a,
                      TRIO_SIZE[0] + (CLOSE_SIZE[0] - TRIO_SIZE[0]) * a,
                      TRIO_SIZE[1] + (CLOSE_SIZE[1] - TRIO_SIZE[1]) * a,
                      1.0, 26 + 10 * a)
        else:
            out[k] = (cx, cy, *TRIO_SIZE, 1.0 - z, 26)
    return out


def active_kind(t: float):
    name, _ = phase_info(t)
    if name in ("laplace", "heat", "wave"):
        return name
    return None


def z_value(kind: str, x: float, y: float, t: float) -> float:
    r2 = x * x + y * y
    if kind == "laplace":
        return 0.45 * (x * x - y * y)
    if kind == "heat":
        # 原片：平坦方片上的局部高斯峰，随时间单调摊平、向外扩散
        p = float(np.clip((t - 11.0) / 5.0, 0.0, 1.0))
        amp = 1.00 * (1.0 - 0.82 * p)
        sig = 0.28 + 0.18 * p
        return amp * math.exp(-r2 / (2.0 * sig * sig))
    # wave：平坦方片中心的平滑环形凹陷（墨西哥帽），随时间往返振荡
    p = float(np.clip((t - 16.0) / 6.0, 0.0, 1.0))
    sig2 = 0.42 ** 2
    shape = (1.0 - 2.4 * r2 / sig2) * math.exp(-r2 / sig2)
    return 0.50 * (1.0 - 0.35 * p) * shape * math.cos(2.2 * (t - 16.0))


def draw_surface(img: Image.Image, kind: str, cx: float, cy: float,
                 w: float, h: float, t: float, alpha: int, *,
                 span: float = 1.12, n: int = 38):
    """原片质感：实心渐变青绿曲面 + 极细网格 + 暗琥珀色等高线底面。"""
    d = ImageDraw.Draw(img, "RGBA")
    a = -0.45 + 0.11 * t  # 原片持续绕竖轴旋转，约 6.3°/s；Laplace 特写保持经典鞍形视角
    ca, sa = math.cos(a), math.sin(a)
    # 原片：曲面是一整张平坦方片，形变只集中在中心，底面圆环靠高度差露出
    span_s = span
    xs = np.linspace(-span_s, span_s, n)
    ys = np.linspace(-span_s, span_s, n)
    sx_scale = w / 2.75
    sy_scale = h / 2.75

    def proj(x, y, z):
        X = x * ca - y * sa
        Y = x * sa + y * ca
        return (cx + X * sx_scale,
                cy + Y * sy_scale * 0.46 - z * h * 0.36)

    # 底面：原片的关键特征是「悬浮在曲面下方的投影平面」，必须拉开高度差
    base_z = -0.80
    plane_gray = (168, 164, 154)
    plane_warm = (182, 114, 82)

    if kind == "laplace":
        # 两族双曲线铺满整个投影菱形：x²−y²=c（灰）与 y²−x²=c（暖）
        for level in (0.06, 0.13, 0.22, 0.33, 0.46, 0.61, 0.78, 0.97):
            for sgn in (-1, 1):
                seg = []
                for i in range(161):
                    xx = -span + 2 * span * i / 160
                    v = xx * xx - level
                    if v < 0:
                        continue
                    yy = sgn * math.sqrt(v)
                    if abs(yy) > span:
                        continue
                    seg.append(proj(xx, yy, base_z))
                if len(seg) > 1:
                    d.line(seg, fill=(*plane_gray, int(alpha * 0.52)), width=1)
            for sgn in (-1, 1):
                seg = []
                for i in range(161):
                    yy = -span + 2 * span * i / 160
                    v = yy * yy - level
                    if v < 0:
                        continue
                    xx = sgn * math.sqrt(v)
                    if abs(xx) > span:
                        continue
                    seg.append(proj(xx, yy, base_z))
                if len(seg) > 1:
                    d.line(seg, fill=(*plane_warm, int(alpha * 0.44)), width=1)
    else:
        # heat 是明亮的橙色同心圆，wave 是灰白同心圆
        col = (238, 120, 66) if kind == "heat" else plane_gray
        rings = 10 if kind == "heat" else 7
        # 原片圆环集中在中心很小一片区域，不是铺满整个底面
        rmax = span * (0.40 if kind == "heat" else 0.50)
        for k in range(1, rings + 1):
            rr = span * 0.035 + rmax * k / rings
            seg = []
            for i in range(161):
                th = 2 * math.pi * i / 160
                xx, yy = rr * math.cos(th), rr * math.sin(th)
                if abs(xx) <= span and abs(yy) <= span:
                    seg.append(proj(xx, yy, base_z))
            if len(seg) > 1:
                d.line(seg + [seg[0]],
                       fill=(*col, int(alpha * (0.88 if kind == "heat" else 0.58))),
                       width=2 if kind == "heat" else 1)

    # 投影平面的菱形边框（清晰但细）
    corners = [proj(-span, -span, base_z), proj(span, -span, base_z),
               proj(span, span, base_z), proj(-span, span, base_z)]
    d.line(corners + [corners[0]], fill=(*plane_gray, int(alpha * 0.58)), width=1)
    for a0, b0, a1, b1 in ((-span, 0, span, 0), (0, -span, 0, span)):
        d.line([proj(a0, b0, base_z), proj(a1, b1, base_z)],
               fill=(*plane_gray, int(alpha * 0.16)), width=1)

    # 采样曲面与投影
    Z = np.array([[z_value(kind, float(x), float(y), t) for y in ys] for x in xs])
    P = np.empty((n, n, 2), dtype=float)
    Ydepth = np.empty((n, n), dtype=float)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            X = x * ca - y * sa
            Y = x * sa + y * ca
            P[i, j] = (cx + X * sx_scale,
                       cy + Y * sy_scale * 0.46 - Z[i, j] * h * 0.36)
            Ydepth[i, j] = Y

    # 朗伯着色 + 高度渐变 + 轻微高光，得到原片那种半透明绸缎质感
    dzdx, dzdy = np.gradient(Z, xs, ys)
    nx, ny, nz = -dzdx, -dzdy, np.ones_like(Z)
    norm = np.sqrt(nx * nx + ny * ny + 1.0)
    lx, ly, lz = -0.42, -0.58, 0.70
    lam = np.clip((nx * lx + ny * ly + nz * lz) / norm, 0.0, 1.0)
    zr = np.clip((Z - Z.min()) / (Z.max() - Z.min() + 1e-6), 0.0, 1.0)
    tone = np.clip(0.32 * zr + 0.68 * lam, 0.0, 1.0)
    spec = np.clip((lam - 0.84) / 0.16, 0.0, 1.0) ** 2 * 48.0
    # 原片是浅薄荷绿、半透明：透出暗底，而不是饱和青绿实色
    lo = np.array((56, 136, 132), dtype=float)
    hi = np.array((206, 240, 228), dtype=float)
    fill_a = int(alpha * 0.72)
    for i in range(n - 1):
        for j in range(n - 1):
            s = float(tone[i, j] * 0.65 + tone[i + 1, j + 1] * 0.35)
            col = lo + (hi - lo) * s + spec[i, j]
            col = tuple(int(np.clip(v, 0, 255)) for v in col)
            d.polygon([tuple(P[i, j]), tuple(P[i + 1, j]),
                       tuple(P[i + 1, j + 1]), tuple(P[i, j + 1])],
                      fill=(*col, fill_a))

    # 极细网格：在着色网格上双线性插值出 2 倍密度丝线，不增加面片数
    fine = 2 * (n - 1)
    for ii in range(fine + 1):
        i0, fi = divmod(ii, 2)
        f = 0.5 * fi
        i0 = min(i0, n - 1)
        i1 = min(i0 + 1, n - 1)
        pts = []
        for jj in range(fine + 1):
            j0, fj = divmod(jj, 2)
            g = 0.5 * fj
            j0 = min(j0, n - 1)
            j1 = min(j0 + 1, n - 1)
            p = ((1 - f) * (1 - g) * P[i0, j0] + f * (1 - g) * P[i1, j0]
                 + (1 - f) * g * P[i0, j1] + f * g * P[i1, j1])
            pts.append(tuple(p))
        depth = float(np.mean(Ydepth[i0, :]))
        a_line = int(alpha * (0.09 + 0.12 * (depth + span_s) / (2 * span_s)))
        d.line(pts, fill=(206, 244, 232, a_line), width=1)
    for jj in range(fine + 1):
        j0, fj = divmod(jj, 2)
        g = 0.5 * fj
        j0 = min(j0, n - 1)
        j1 = min(j0 + 1, n - 1)
        pts = []
        for ii in range(fine + 1):
            i0, fi = divmod(ii, 2)
            f = 0.5 * fi
            i0 = min(i0, n - 1)
            i1 = min(i0 + 1, n - 1)
            p = ((1 - f) * (1 - g) * P[i0, j0] + f * (1 - g) * P[i1, j0]
                 + (1 - f) * g * P[i0, j1] + f * g * P[i1, j1])
            pts.append(tuple(p))
        depth = float(np.mean(Ydepth[:, j0]))
        a_line = int(alpha * (0.09 + 0.12 * (depth + span_s) / (2 * span_s)))
        d.line(pts, fill=(206, 244, 232, a_line), width=1)

    # 曲面边界轮廓提亮，保持立体剪影
    border = ([tuple(P[0, j]) for j in range(n)]
              + [tuple(P[i, n - 1]) for i in range(1, n)]
              + [tuple(P[n - 1, j]) for j in range(n - 2, -1, -1)]
              + [tuple(P[i, 0]) for i in range(n - 2, 0, -1)])
    d.line(border + [border[0]], fill=(176, 238, 228, int(alpha * 0.56)), width=1)


def render_frame(t: float) -> Image.Image:
    img = Image.new("RGBA", (RES_W, RES_H), (*BG_RGB, 255))
    d = ImageDraw.Draw(img, "RGBA")
    lay = layout(t)
    labels = {"laplace": "Laplace", "heat": "heat", "wave": "wave"}

    def zoom_of(k):
        w = lay[k][2]
        return float(np.clip((w - TRIO_SIZE[0]) /
                             (CLOSE_SIZE[0] - TRIO_SIZE[0]), 0.0, 1.0))

    # 面板分隔线随镜头推进淡出
    sep = int(255 * (1.0 - max(zoom_of(k) for k in TRIO_KINDS)))
    if sep > 2:
        for x in (365, 715):
            d.line([(x, 448), (x, 1010)], fill=(*C_GRID_DIM, sep), width=1)

    # 每个面板的位置/尺寸连续插值 → 镜头推进，而不是交叉淡化
    for k in TRIO_KINDS:
        cx, cy, w, h, al, n = lay[k]
        if al <= 0.005:
            continue
        a = int(255 * al)
        z = zoom_of(k)
        font = PIX_LABEL if z < 0.5 else PIX_LABEL_HUGE
        box = d.textbbox((0, 0), labels[k], font=font)
        ly = cy - (270.0 * (1 - z) + 320.0 * z)
        d.text((cx - (box[2] - box[0]) / 2, ly), labels[k],
               font=font, fill=(*C_TEXT, a))
        draw_surface(img, k, cx, cy, w, h, t, a, n=int(n))
        # 原片特写只有大标签，没有底部公式；公式随镜头推进淡出
        fa = int(a * (1.0 - z))
        if fa > 8:
            paste_label_formula(img, k, cx, cy + 266.0 * (1 - z) + 390.0 * z,
                                44 + 20 * z, fa)

    # 中文讲述行：跟随阶段切换，缩放阶段沿用目标方程说明
    name, _ = phase_info(t)
    key = {"zoom_lap": "laplace", "zoom_heat": "heat",
           "zoom_wave": "wave", "unzoom": "trio2"}.get(name, name)
    _, text, col = next(item for item in NARR if item[0] == key)
    box = d.textbbox((0, 0), text, font=PIX_CN_SMALL)
    d.text((RES_W // 2 - (box[2] - box[0]) / 2, 1252), text,
           font=PIX_CN_SMALL, fill=(*col, 205))
    img.alpha_composite(VIGNETTE)
    return img


BASE_IMG = render_frame(0.0)


class LaplaceTrioPlane(ImageMobject):
    def __init__(self):
        super().__init__(np.asarray(BASE_IMG).copy())
        # ImageMobject 默认按 100px/unit 解释，须缩放到 8×10 的 Manim 画幅
        self.scale(config.frame_height / self.height)

    def redraw(self, t: float):
        self.pixel_array[:] = np.asarray(render_frame(t))


class LaplaceTrio(Scene):
    def construct(self):
        cn_title = cn_text("拉普拉斯算子与三大方程", 49, C_TEXT, 0.20).move_to([0, 4.72, 0])
        en_title = text_img("L A P L A C E   T R I O   /   H A R M O N I C   H E A T   W A V E",
                            17, C_CYAN, 0.07).move_to([0, 4.50, 0])
        watermark = text_img("AIMaker-Lab", 17, C_GRID, 0.07).move_to([3.15, 4.72, 0])
        title = Group(cn_title, en_title, watermark)

        plane = LaplaceTrioPlane()

        dynamic = Group(title, plane)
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
