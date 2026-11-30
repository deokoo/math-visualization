#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Manim 数学动画：二元函数极值与海森矩阵判别法（Hessian / Second Derivative Test）

沿用参考视频复刻的范式：
  - 三格并排（极小 / 极大 / 鞍点）→ 依次镜头推进特写 → 回到三格
  - 1080x1350 竖屏、30fps、约 26s；实心渐变浅薄荷曲面 + 极细网格
  - 曲面下方悬浮投影平面，等高线：极小/极大同心圆，鞍点两族双曲线
  - 公式全程固定（mathtext 预渲染 PNG），只动曲面 / 等高线 / 相机
  - 顶部中文主题 + 英文标题，AIMaker-Lab 水印，底部一行中文讲述
运行：
    python precheck.py
    manim -pql preview_scene.py Hessian
    python check_frames.py
    manim -pqh hessian_scene.py Hessian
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

DURATION = 26.00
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
C_ORANGE = (238, 148, 72)

_SERIF = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSerif.ttf")
_SANS = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf")
_BOLD = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans-Bold.ttf")

PIX_LABEL = ImageFont.truetype(_SANS, 25)
PIX_LABEL_HUGE = ImageFont.truetype(_BOLD, 64)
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
    "min": math_png(r"$D>0,\ f_{xx}>0$", 29),
    "max": math_png(r"$D>0,\ f_{xx}<0$", 29),
    "saddle": math_png(r"$D<0$", 29),
}
F_CHAIN = math_png(r"$\nabla f=0,\quad D=f_{xx}f_{yy}-f_{xy}^{2}$", 27)


def paste_formula(img: Image.Image, key: str, center_x: float, top_y: float,
                  height: float, alpha: int = 255):
    src = FORMULAS[key]
    scale = height / src.height
    w = max(1, int(src.width * scale))
    h = max(1, int(src.height * scale))
    tile = src.resize((w, h), Image.Resampling.LANCZOS)
    if alpha < 255:
        tile = tile.copy()
        tile.putalpha(tile.getchannel("A").point(lambda v: v * alpha // 255))
    img.alpha_composite(tile, (int(center_x - w / 2), int(top_y)))


def paste_label_formula(img: Image.Image, key: str, center_x: float,
                        top_y: float, height: float, alpha: int = 255):
    """原片范式：底部是「标签 + 公式」同一行，特写时整体淡出。"""
    names = {"min": "min", "max": "max", "saddle": "saddle"}
    d = ImageDraw.Draw(img, "RGBA")
    label = names[key]
    box = d.textbbox((0, 0), label, font=PIX_LABEL)
    lw = box[2] - box[0]
    gap = 10
    src = FORMULAS[key]
    fw = max(1, int(src.width * height / src.height))
    x0 = int(center_x - (lw + gap + fw) / 2)
    d.text((x0, top_y + (height - (box[3] - box[1])) / 2 - box[1]),
           label, font=PIX_LABEL, fill=(*C_TEXT, alpha))
    paste_formula(img, key, x0 + lw + gap + fw / 2, top_y, height, alpha)


def paste_chain(img: Image.Image, center_x: float, top_y: float,
                height: float, alpha: int = 255):
    src = F_CHAIN
    w = max(1, int(src.width * height / src.height))
    tile = src.resize((w, int(height)), Image.Resampling.LANCZOS)
    if alpha < 255:
        tile = tile.copy()
        tile.putalpha(tile.getchannel("A").point(lambda v: v * alpha // 255))
    img.alpha_composite(tile, (int(center_x - w / 2), int(top_y)))


def _math_tile(expr: str, px: int, height: float, alpha: int = 255) -> Image.Image:
    """按目标高度缩放 mathtext PNG，并施加透明度。"""
    src = math_png(expr, px)
    h = max(1, int(round(height)))
    w = max(1, int(src.width * h / src.height))
    tile = src.resize((w, h), Image.Resampling.LANCZOS)
    if alpha < 255:
        tile = tile.copy()
        tile.putalpha(tile.getchannel("A").point(lambda v: v * alpha // 255))
    return tile


def draw_hessian_matrix(img: Image.Image, center_x: float, top_y: float,
                        alpha: int = 255):
    """在标题下方的固定空白区画出 2×2 海森矩阵与 D=det H。"""
    d = ImageDraw.Draw(img, "RGBA")
    entry_h = 46
    entries = ((r"$f_{xx}$", r"$f_{xy}$"),
               (r"$f_{yx}$", r"$f_{yy}$"))
    tiles = [[_math_tile(e, 30, entry_h, alpha) for e in row] for row in entries]
    col_w = max(max(t.width for t in row) for row in tiles)
    row_gap, col_gap = 10, 26
    grid_w = 2 * col_w + col_gap
    grid_h = 2 * entry_h + row_gap

    h_tile = _math_tile(r"$H=$", 30, entry_h, alpha)
    grid_x = center_x - (h_tile.width + 24 + 14 + grid_w + 14) / 2 \
        + h_tile.width + 24 + 14
    x0 = grid_x - h_tile.width - 24
    img.alpha_composite(h_tile, (int(x0), int(top_y + (entry_h - h_tile.height) / 2)))

    y_top = top_y + 1
    y_bot = top_y + grid_h - 1
    bx_l = grid_x - 7
    bx_r = grid_x + grid_w + 7
    d.line([(bx_l, y_top), (bx_l, y_bot)],
           fill=(*C_TEXT, int(alpha * 0.78)), width=2)
    d.line([(bx_l, y_top), (bx_l + 8, y_top)],
           fill=(*C_TEXT, int(alpha * 0.78)), width=2)
    d.line([(bx_l, y_bot), (bx_l + 8, y_bot)],
           fill=(*C_TEXT, int(alpha * 0.78)), width=2)
    d.line([(bx_r, y_top), (bx_r, y_bot)],
           fill=(*C_TEXT, int(alpha * 0.78)), width=2)
    d.line([(bx_r - 8, y_top), (bx_r, y_top)],
           fill=(*C_TEXT, int(alpha * 0.78)), width=2)
    d.line([(bx_r - 8, y_bot), (bx_r, y_bot)],
           fill=(*C_TEXT, int(alpha * 0.78)), width=2)

    for i in range(2):
        for j in range(2):
            t = tiles[i][j]
            tx = grid_x + j * (col_w + col_gap) + (col_w - t.width) / 2
            ty = top_y + i * (entry_h + row_gap) + (entry_h - t.height) / 2
            img.alpha_composite(t, (int(tx), int(ty)))

    det = _math_tile(r"$D=\det H$", 25, 28, int(alpha * 0.82))
    img.alpha_composite(det, (int(center_x - det.width / 2),
                              int(top_y + grid_h + 12)))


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
# 分镜时间轴：三格 0-4s → 极小 → 极大 → 鞍点 → 回三格，切换镜头推进 1s
# ---------------------------------------------------------------------------
PHASES = [
    ("trio",        0.00,  4.00),
    ("zoom_min",    4.00,  5.00),
    ("min",         5.00,  9.00),
    ("zoom_max",    9.00, 10.00),
    ("max",        10.00, 14.00),
    ("zoom_saddle",14.00, 15.00),
    ("saddle",     15.00, 19.00),
    ("unzoom",     19.00, 20.00),
    ("trio2",      20.00, DURATION),
]

NARR = [
    ("trio",    "驻点只满足 ∇f=0：是极小、极大还是鞍点？二阶项来决定", C_TEXT),
    ("min",     "D>0 且 f_xx>0：沿任何方向都向上弯，是局部极小值", C_CYAN),
    ("max",     "D>0 且 f_xx<0：沿任何方向都向下弯，是局部极大值", C_ORANGE),
    ("saddle",  "D<0：两个方向一上一下，是鞍点，驻点却不是极值", C_CYAN),
    ("trio2",   "海森矩阵的行列式 D=det H，把驻点分成三种命运", C_TEXT),
]

KINDS = ("min", "max", "saddle")
SLOT = {"min": (195.0, 700.0), "max": (545.0, 700.0), "saddle": (895.0, 700.0)}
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
    """镜头推进靠位置/尺寸连续插值，不是交叉淡化。"""
    name, prog = phase_info(t)
    p = smooth(prog)
    out = {}
    if name in ("trio", "trio2"):
        for k in KINDS:
            cx, cy = SLOT[k]
            out[k] = (cx, cy, *TRIO_SIZE, 1.0, 26)
        return out
    focus = {"zoom_min": "min", "min": "min",
             "zoom_max": "max", "max": "max",
             "zoom_saddle": "saddle", "saddle": "saddle",
             "unzoom": "saddle"}[name]
    z = p if name.startswith("zoom_") else (0.0 if name == "unzoom" else 1.0)
    for k in KINDS:
        cx, cy = SLOT[k]
        if k == focus:
            out[k] = (cx + (CLOSE_POS[0] - cx) * z,
                      cy + (CLOSE_POS[1] - cy) * z,
                      TRIO_SIZE[0] + (CLOSE_SIZE[0] - TRIO_SIZE[0]) * z,
                      TRIO_SIZE[1] + (CLOSE_SIZE[1] - TRIO_SIZE[1]) * z,
                      1.0, 26 + 10 * z)
        else:
            out[k] = (cx, cy, *TRIO_SIZE, 1.0 - z, 26)
    return out


def z_value(kind: str, x: float, y: float, t: float) -> float:
    """三类驻点的标准二次型：中心局部形变 + 平坦外缘。"""
    r2 = x * x + y * y
    w = math.exp(-r2 / 1.05)
    if kind == "min":
        return 0.82 * r2 * w            # 向上的碗，中心最低
    if kind == "max":
        return -0.82 * r2 * w           # 向下的帽，中心最高
    return 0.72 * (x * x - y * y) * w   # 一上一下的鞍面


def draw_surface(img: Image.Image, kind: str, cx: float, cy: float,
                 w: float, h: float, t: float, alpha: int, *,
                 span: float = 1.12, n: int = 38):
    """实心渐变浅薄荷曲面 + 极细网格 + 悬浮投影平面上的等高线。"""
    d = ImageDraw.Draw(img, "RGBA")
    a = -0.32 + 0.085 * t
    ca, sa = math.cos(a), math.sin(a)
    span_s = span
    xs = np.linspace(-span_s, span_s, n)
    ys = np.linspace(-span_s, span_s, n)
    sx_scale, sy_scale = w / 2.75, h / 2.75

    def proj(x, y, z):
        X = x * ca - y * sa
        Y = x * sa + y * ca
        return (cx + X * sx_scale,
                cy + Y * sy_scale * 0.46 - z * h * 0.36)

    # 悬浮投影平面：z 明显低于曲面，等高线才看得见
    base_z = -0.80
    gray = (168, 164, 154)
    warm = (190, 116, 78)

    if kind == "saddle":
        # x²−y²=c 两族双曲线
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
                    d.line(seg, fill=(*gray, int(alpha * 0.52)), width=1)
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
                    d.line(seg, fill=(*warm, int(alpha * 0.34)), width=1)
    else:
        # 极小/极大：同心圆；极小灰白、极大暖橙
        col = warm if kind == "max" else gray
        rings = 10 if kind == "max" else 8
        rmax = span * 0.52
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
                       fill=(*col, int(alpha * (0.86 if kind == "max" else 0.58))),
                       width=2 if kind == "max" else 1)

    # 投影平面边框与中心十字线
    corners = [proj(-span, -span, base_z), proj(span, -span, base_z),
               proj(span, span, base_z), proj(-span, span, base_z)]
    d.line(corners + [corners[0]], fill=(*gray, int(alpha * 0.58)), width=1)
    for a0, b0, a1, b1 in ((-span, 0, span, 0), (0, -span, 0, span)):
        d.line([proj(a0, b0, base_z), proj(a1, b1, base_z)],
               fill=(*gray, int(alpha * 0.16)), width=1)

    # 采样曲面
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

    # 朗伯着色 + 高度渐变 + 轻微高光
    dzdx, dzdy = np.gradient(Z, xs, ys)
    nx, ny, nz = -dzdx, -dzdy, np.ones_like(Z)
    norm = np.sqrt(nx * nx + ny * ny + 1.0)
    lx, ly, lz = -0.42, -0.58, 0.70
    lam = np.clip((nx * lx + ny * ly + nz * lz) / norm, 0.0, 1.0)
    zr = np.clip((Z - Z.min()) / (Z.max() - Z.min() + 1e-6), 0.0, 1.0)
    tone = np.clip(0.32 * zr + 0.68 * lam, 0.0, 1.0)
    spec = np.clip((lam - 0.84) / 0.16, 0.0, 1.0) ** 2 * 48.0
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

    # 双线性插值加密的丝状细网格
    fine = 2 * (n - 1)
    for ii in range(fine + 1):
        i0, fi = divmod(ii, 2)
        f = 0.5 * fi
        i0 = min(i0, n - 1); i1 = min(i0 + 1, n - 1)
        pts = []
        for jj in range(fine + 1):
            j0, fj = divmod(jj, 2)
            g = 0.5 * fj
            j0 = min(j0, n - 1); j1 = min(j0 + 1, n - 1)
            pts.append(tuple((1 - f) * (1 - g) * P[i0, j0] + f * (1 - g) * P[i1, j0]
                             + (1 - f) * g * P[i0, j1] + f * g * P[i1, j1]))
        depth = float(np.mean(Ydepth[i0, :]))
        a_line = int(alpha * (0.09 + 0.12 * (depth + span_s) / (2 * span_s)))
        d.line(pts, fill=(206, 244, 232, a_line), width=1)
    for jj in range(fine + 1):
        j0, fj = divmod(jj, 2)
        g = 0.5 * fj
        j0 = min(j0, n - 1); j1 = min(j0 + 1, n - 1)
        pts = []
        for ii in range(fine + 1):
            i0, fi = divmod(ii, 2)
            f = 0.5 * fi
            i0 = min(i0, n - 1); i1 = min(i0 + 1, n - 1)
            pts.append(tuple((1 - f) * (1 - g) * P[i0, j0] + f * (1 - g) * P[i1, j0]
                             + (1 - f) * g * P[i0, j1] + f * g * P[i1, j1]))
        depth = float(np.mean(Ydepth[:, j0]))
        a_line = int(alpha * (0.09 + 0.12 * (depth + span_s) / (2 * span_s)))
        d.line(pts, fill=(206, 244, 232, a_line), width=1)

    border = ([tuple(P[0, j]) for j in range(n)]
              + [tuple(P[i, n - 1]) for i in range(1, n)]
              + [tuple(P[n - 1, j]) for j in range(n - 2, -1, -1)]
              + [tuple(P[i, 0]) for i in range(n - 2, 0, -1)])
    d.line(border + [border[0]], fill=(176, 238, 228, int(alpha * 0.56)), width=1)


def draw_direction_arrows(img: Image.Image, kind: str, cx: float, cy: float,
                          w: float, h: float, t: float, alpha: int):
    """特写阶段：沿两条坐标轴画箭头，直观看清「都向上 / 都向下 / 一上一下」。"""
    d = ImageDraw.Draw(img, "RGBA")
    a = -0.32 + 0.085 * t
    ca, sa = math.cos(a), math.sin(a)
    sx_scale, sy_scale = w / 2.75, h / 2.75

    def proj(x, y, z):
        X = x * ca - y * sa
        Y = x * sa + y * ca
        return (cx + X * sx_scale,
                cy + Y * sy_scale * 0.46 - z * h * 0.36)

    def arrow(x0, y0, x1, y1, col):
        p0 = proj(x0, y0, z_value(kind, x0, y0, t) + 0.16)
        p1 = proj(x1, y1, z_value(kind, x1, y1, t) + 0.16)
        d.line([p0, p1], fill=(*col, int(alpha * 0.92)), width=3)
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        for s in (-1, 1):
            q = (p1[0] - 13 * math.cos(ang + s * 0.42),
                 p1[1] - 13 * math.sin(ang + s * 0.42))
            d.line([p1, q], fill=(*col, int(alpha * 0.92)), width=3)

    if kind == "min":
        arrow(-0.08, 0.0, 0.72, 0.0, C_ORANGE)
        arrow(0.0, -0.08, 0.0, 0.72, C_ORANGE)
    elif kind == "max":
        arrow(0.72, 0.0, 0.08, 0.0, C_CYAN)
        arrow(0.0, 0.72, 0.0, 0.08, C_CYAN)
    else:
        arrow(-0.08, 0.0, 0.72, 0.0, C_ORANGE)
        arrow(0.0, 0.72, 0.0, 0.08, C_CYAN)


def render_frame(t: float) -> Image.Image:
    img = Image.new("RGBA", (RES_W, RES_H), (*BG_RGB, 255))
    d = ImageDraw.Draw(img, "RGBA")
    lay = layout(t)
    labels = {"min": "minimum", "max": "maximum", "saddle": "saddle"}

    def zoom_of(k):
        return float(np.clip((lay[k][2] - TRIO_SIZE[0]) /
                             (CLOSE_SIZE[0] - TRIO_SIZE[0]), 0.0, 1.0))

    sep = int(255 * (1.0 - max(zoom_of(k) for k in KINDS)))
    if sep > 2:
        for x in (365, 715):
            d.line([(x, 448), (x, 1010)], fill=(*C_GRID_DIM, sep), width=1)

    # 海森矩阵固定在标题下方的空白区，不随镜头推进移动
    draw_hessian_matrix(img, RES_W // 2, 108)

    for k in KINDS:
        cx, cy, w, h, al, n = lay[k]
        if al <= 0.005:
            continue
        a = int(255 * al)
        z = zoom_of(k)
        font = PIX_LABEL if z < 0.5 else PIX_LABEL_HUGE
        box = d.textbbox((0, 0), labels[k], font=font)
        ly = cy - (270.0 * (1 - z) + 245.0 * z)
        d.text((cx - (box[2] - box[0]) / 2, ly), labels[k],
               font=font, fill=(*C_TEXT, a))
        draw_surface(img, k, cx, cy, w, h, t, a, n=int(n))
        if z > 0.35:
            draw_direction_arrows(img, k, cx, cy, w, h, t, int(a * smooth((z - 0.35) / 0.65)))
        # 固定公式链：三格阶段可见，特写时随镜头推进淡出
        fa = int(a * (1.0 - z))
        if fa > 8:
            paste_label_formula(img, k, cx, cy + 266.0 * (1 - z) + 390.0 * z,
                                34 + 30 * z, fa)

    # 主公式链固定在三格下方，特写时消失
    name, _ = phase_info(t)
    cfa = int(255 * (1.0 - max(zoom_of(k) for k in KINDS)))
    if cfa > 8:
        paste_chain(img, RES_W // 2, 1082, 34, cfa)

    key = {"zoom_min": "min", "zoom_max": "max",
           "zoom_saddle": "saddle", "unzoom": "trio2"}.get(name, name)
    _, text, col = next(item for item in NARR if item[0] == key)
    box = d.textbbox((0, 0), text, font=PIX_CN_SMALL)
    d.text((RES_W // 2 - (box[2] - box[0]) / 2, 1252), text,
           font=PIX_CN_SMALL, fill=(*col, 205))
    img.alpha_composite(VIGNETTE)
    return img


BASE_IMG = render_frame(0.0)


class HessianPlane(ImageMobject):
    def __init__(self):
        super().__init__(np.asarray(BASE_IMG).copy())
        self.scale(config.frame_height / self.height)

    def redraw(self, t: float):
        self.pixel_array[:] = np.asarray(render_frame(t))


class Hessian(Scene):
    def construct(self):
        cn_title = cn_text("二元函数极值与海森矩阵", 49, C_TEXT, 0.20).move_to([0, 4.72, 0])
        en_title = text_img("H E S S I A N   /   S E C O N D   D E R I V A T I V E   T E S T",
                            17, C_CYAN, 0.07).move_to([0, 4.50, 0])
        watermark = text_img("AIMaker-Lab", 17, C_GRID, 0.07).move_to([3.15, 4.72, 0])
        title = Group(cn_title, en_title, watermark)
        plane = HessianPlane()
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
