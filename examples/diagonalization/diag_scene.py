# -*- coding: utf-8 -*-
"""
对角化 (Diagonalization) — 风格 C 多面板仪表盘
1080x1350 (4:5) 30fps 70s = 2100 frames. Layout 3+3+2 (eight panels).
Self-contained: numpy numeric + PIL drawing + matplotlib mathtext PNG.
No Manim, no LaTeX. Frames streamed straight into an H.264 yuv420p silent mp4.

主线固定矩阵 A = [[4,2],[1,3]]: 特征值 lam1=5 (v1=(2,1)), lam2=2 (v2=(-1,1)).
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
DURATION = 70.0
NFRAMES = int(FPS * DURATION)          # 2100

TOP = 112
ROW_H = [340, 340, 352]
ROW_Y = [TOP, TOP + ROW_H[0] + 12, TOP + ROW_H[0] + ROW_H[1] + 24]
CAPTION_H = 162
MARGIN = 20
GUTTER = 12
HEADER_H = 68

HERE = os.path.dirname(os.path.abspath(__file__))
FORM = os.path.join(HERE, "formulas")
os.makedirs(FORM, exist_ok=True)

BG = (16, 17, 19)
PANEL_BG = (22, 24, 28)
GRID = (52, 56, 63)
TEXT = (214, 219, 226)
DIMTEXT = (130, 136, 145)
CYAN = (80, 214, 224)
RED = (232, 96, 92)
GOLD = (240, 186, 84)
VIOLET = (172, 138, 226)
GREEN = (120, 206, 146)
WHITE = (238, 240, 243)

import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else "ffmpeg"
FFMPEG = os.environ.get("FFMPEG", FFMPEG)

# 主线固定矩阵与谱分解
A = np.array([[4.0, 2.0], [1.0, 3.0]])
L1, L2 = 5.0, 2.0
V1 = np.array([2.0, 1.0]) / math.sqrt(5.0)
V2 = np.array([-1.0, 1.0]) / math.sqrt(2.0)
P = np.column_stack([V1, V2])
P_INV = np.linalg.inv(P)
D = np.diag([L1, L2])

FORMULAS = {
    "dir":     r"$A v=\lambda v\quad (v\neq 0)$",
    "stretch": r"$\lambda_1=5,\quad\lambda_2=2$",
    "basis":   r"$P=[v_1\ v_2]$",
    "diag":    r"$D=\mathrm{diag}(5,2)$",
    "steps":   r"$A=PDP^{-1}$",
    "verify":  r"$\|A-PDP^{-1}\|_F=0$",
    "powers":  r"$A^n=PD^nP^{-1}$",
    "fails":   r"$\dim E_\lambda<\mathrm{alg.mult}$",
}
PANEL_CN = {
    "dir": "特征方向", "stretch": "伸缩倍率", "basis": "特征基 P",
    "diag": "对角作用", "steps": "三步分解", "verify": "重建验证",
    "powers": "矩阵幂", "fails": "失效情形",
}
PANEL_EN = {
    "dir": "EIGEN DIRECTION", "stretch": "STRETCH", "basis": "EIGEN BASIS",
    "diag": "DIAGONAL ACTION", "steps": "FACTORIZATION", "verify": "RECONSTRUCTION",
    "powers": "MATRIX POWERS", "fails": "DEFECTIVE",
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


_FORMULA_CACHE = {}


def formula_img(key):
    if key not in _FORMULA_CACHE:
        _FORMULA_CACHE[key] = Image.open(_fname(key)).convert("RGBA")
    return _FORMULA_CACHE[key]


# ---------------- drawing helpers ----------------
def cn_text(d, text, xy, size, fill, anchor=None):
    d.text(xy, text, font=ImageFont.truetype(FONT_CN, size), fill=fill, anchor=anchor)


def en_text(d, text, xy, size=11, fill=DIMTEXT, anchor=None):
    d.text(xy, text, font=ImageFont.truetype(FONT_EN, size), fill=fill, anchor=anchor)


def panel_base(d, box):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0, x1, y1), radius=8, fill=PANEL_BG, outline=GRID, width=1)


def draw_header(d, im, key, box):
    x0, y0, x1, y1 = box
    cn_text(d, PANEL_CN[key], (x0 + 12, y0 + 16), 22, WHITE, anchor="lm")
    en_text(d, PANEL_EN[key], (x1 - 12, y0 + 16), 10, DIMTEXT, anchor="rm")
    fimg = formula_img(key)
    fw, fh = fimg.size
    maxw = (x1 - x0) - 24
    maxh = 38
    scale = min(1.0, maxw / fw, maxh / fh)
    if scale < 1.0:
        nw, nh = max(1, int(fw * scale)), max(1, int(fh * scale))
        fimg = fimg.resize((nw, nh), Image.LANCZOS)
        fw, fh = fimg.size
    im.paste(fimg, (x0 + 12, y0 + 29 + (maxh - fh) // 2), fimg)
    d.line([(x0 + 10, y0 + HEADER_H), (x1 - 10, y0 + HEADER_H)], fill=GRID, width=1)


def graph_box(box):
    x0, y0, x1, y1 = box
    return (x0 + 30, y0 + HEADER_H + 12, x1 - 14, y1 - 36)


def frame_graph(d, gb, xr=(-2.6, 2.6), yr=(-2.0, 2.0)):
    gx0, gy0, gx1, gy1 = gb
    d.rectangle((gx0, gy0, gx1, gy1), outline=GRID, width=1)
    for i in range(1, 4):
        yy = gy0 + (gy1 - gy0) * i // 4
        d.line([(gx0, yy), (gx1, yy)], fill=(36, 39, 44), width=1)
    for i in range(1, 5):
        xx = gx0 + (gx1 - gx0) * i // 5
        d.line([(xx, gy0), (xx, gy1)], fill=(36, 39, 44), width=1)
    return pxmap(gb, xr, yr)


def pxmap(gb, xr, yr):
    gx0, gy0, gx1, gy1 = gb
    sx = (gx1 - gx0) / (xr[1] - xr[0])
    sy = (gy1 - gy0) / (yr[1] - yr[0])
    def f(x, y):
        return (gx0 + (x - xr[0]) * sx, gy1 - (y - yr[0]) * sy)
    return f


def fill_poly(im, box, pts, col, alpha=46):
    x0, y0, x1, y1 = box
    ov = Image.new("RGBA", (x1 - x0 + 1, y1 - y0 + 1), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon([(int(x - x0), int(y - y0)) for x, y in pts], fill=col + (alpha,))
    im.paste(ov, (x0, y0), ov)


def arrow(d, p0, p1, col, width=2, head=7):
    x0, y0 = p0
    x1, y1 = p1
    d.line([(x0, y0), (x1, y1)], fill=col, width=width)
    ang = math.atan2(y1 - y0, x1 - x0)
    for da in (2.55, -2.55):
        d.line([(x1, y1), (x1 + head * math.cos(ang + da), y1 + head * math.sin(ang + da))],
               fill=col, width=width)


def readout(d, box, text, col=TEXT, size=14):
    cn_text(d, text, (box[0] + 12, box[3] - 22), size, col, anchor="lm")


def axes(m, d, gb):
    o = m(0, 0)
    d.line([(m(-2.6, 0)[0], int(o[1])), (m(2.6, 0)[0], int(o[1]))], fill=(58, 63, 70), width=1)
    d.line([(int(o[0]), m(0, -2.0)[1]), (int(o[0]), m(0, 2.0)[1])], fill=(58, 63, 70), width=1)
    return o


# ---------------- eight panels ----------------
def dir_panel(im, d, box, data, t):
    """格1 特征方向：单位圆上普通向量转向，v1/v2 方向不变只伸缩。"""
    gb = graph_box(box)
    m = frame_graph(d, gb)
    o = axes(m, d, gb)
    # 单位圆
    circ = [m(1.25 * math.cos(a), 1.25 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 72)]
    d.line(circ + [circ[0]], fill=(72, 78, 86), width=1)
    # 两条特征方向虚线（延长）
    for v, col in ((V1, CYAN), (V2, GOLD)):
        far = m(2.3 * v[0], 2.3 * v[1])
        d.line([o, far], fill=tuple(int(c * 0.42) for c in col), width=1)
    # 旋转测试向量 u；经 A 作用后一般转向
    th = 2 * math.pi * t / 21.0
    u = np.array([math.cos(th), math.sin(th)])
    Au = A @ u
    # 归一化显示长度，突出"方向"而非"长度"
    def unit_show(vec, L=1.4):
        nrm = np.linalg.norm(vec)
        return vec / nrm * L if nrm > 1e-9 else vec
    us, Aus = unit_show(u, 1.25), unit_show(Au, 1.4)
    arrow(d, o, m(*us), TEXT, 2, 6)
    arrow(d, o, m(*Aus), RED, 2, 6)
    # 夹角读数（度）
    cosang = float(np.dot(u, Au) / (np.linalg.norm(u) * np.linalg.norm(Au)))
    ang = math.degrees(math.acos(max(-1.0, min(1.0, cosang))))
    en_text(d, "u", (m(*us)[0] + 5, m(*us)[1] - 4), 12, TEXT)
    en_text(d, "Au", (m(*Aus)[0] + 5, m(*Aus)[1] - 4), 12, RED)
    d.ellipse((o[0] - 2, o[1] - 2, o[0] + 2, o[1] + 2), fill=WHITE)
    readout(d, box, "转向角 = %.1f°   特征线上为 0°" % ang)


def stretch_panel(im, d, box, data, t):
    """格2 伸缩倍率：沿 v1 拉 5 倍、v2 拉 2 倍，单位圆变椭圆。"""
    gb = graph_box(box)
    m = frame_graph(d, gb)
    o = axes(m, d, gb)
    # 场景混合系数：从圆缓慢过渡到完整椭圆
    g = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 24.0))
    l1, l2 = 1.0 + (L1 - 1.0) * g, 1.0 + (L2 - 1.0) * g
    # 显示压缩：把长半轴压进画幅，读数仍反映真实倍数
    disp = min(1.0, 1.85 / l1)
    pts = [m(disp * (l1 * V1[0] * math.cos(a) + l2 * V2[0] * math.sin(a)),
             disp * (l1 * V1[1] * math.cos(a) + l2 * V2[1] * math.sin(a)))
           for a in np.linspace(0, 2 * math.pi, 90)]
    fill_poly(im, box, pts, CYAN, 34)
    d.line(pts + [pts[0]], fill=CYAN, width=2)
    # 两条特征向量上的伸缩箭头（同样压缩显示）
    arrow(d, o, m(0.7 * V1[0], 0.7 * V1[1]), (110, 120, 130), 2, 6)
    arrow(d, o, m(disp * l1 * V1[0], disp * l1 * V1[1]), CYAN, 2, 7)
    arrow(d, o, m(0.7 * V2[0], 0.7 * V2[1]), (110, 120, 130), 2, 6)
    arrow(d, o, m(disp * l2 * V2[0], disp * l2 * V2[1]), GOLD, 2, 7)
    d.ellipse((o[0] - 2, o[1] - 2, o[0] + 2, o[1] + 2), fill=WHITE)
    readout(d, box, "v1 方向 ×%.2f   v2 方向 ×%.2f   面积 ×%.2f" % (l1, l2, l1 * l2))


def basis_panel(im, d, box, data, t):
    """格3 特征基 P：同一向量在标准基(灰格)与特征基(青格)下的分解。"""
    gb = graph_box(box)
    m = frame_graph(d, gb)
    o = axes(m, d, gb)
    # 特征基斜格
    for i in range(-2, 3):
        for j in range(-2, 3):
            p = m(i * V1[0] + j * V2[0], i * V1[1] + j * V2[1])
            if gb[0] < p[0] < gb[2] and gb[1] < p[1] < gb[3]:
                d.ellipse((p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1), fill=(64, 96, 100))
    # 两组基向量
    arrow(d, o, m(1.0, 0.0), (110, 120, 130), 2, 6)
    arrow(d, o, m(0.0, 1.0), (110, 120, 130), 2, 6)
    arrow(d, o, m(1.5 * V1[0], 1.5 * V1[1]), CYAN, 2, 7)
    arrow(d, o, m(1.2 * V2[0], 1.2 * V2[1]), GOLD, 2, 7)
    # 待分解向量 x（随时间在两坐标间变化）
    c1 = 0.8 + 0.5 * math.sin(2 * math.pi * t / 19.0)
    c2 = 0.5 + 0.5 * math.sin(2 * math.pi * t / 26.0 + 1.0)
    x = c1 * V1 + c2 * V2
    px = m(*x)
    # 分解虚线（平行四边形）
    p1 = m(c1 * V1[0], c1 * V1[1])
    p2 = m(c2 * V2[0], c2 * V2[1])
    d.line([p1, px, p2], fill=(90, 130, 134), width=1)
    arrow(d, o, px, RED, 2, 7)
    en_text(d, "v1", (m(1.5 * V1[0], 1.5 * V1[1])[0] + 4, m(1.5 * V1[0], 1.5 * V1[1])[1] - 3), 12, CYAN)
    en_text(d, "v2", (m(1.2 * V2[0], 1.2 * V2[1])[0] + 4, m(1.2 * V2[0], 1.2 * V2[1])[1] - 3), 12, GOLD)
    d.ellipse((o[0] - 2, o[1] - 2, o[0] + 2, o[1] + 2), fill=WHITE)
    readout(d, box, "[x]_E=(%.2f, %.2f)   [x]_B=(%.2f, %.2f)" % (x[0], x[1], c1, c2))


def diag_panel(im, d, box, data, t):
    """格4 对角作用：在特征坐标里只沿两轴分别拉伸，没有剪切。"""
    gb = graph_box(box)
    m = frame_graph(d, gb)
    o = axes(m, d, gb)
    g = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 22.0))
    sx, sy = 1.0 + (L1 - 1.0) * g, 1.0 + (L2 - 1.0) * g
    disp = min(1.0, 1.75 / (sx * 0.7))
    # 特征坐标下的单位方格（用 v1/v2 作轴）
    a_v, b_v = 0.7, 0.7
    quad0 = [o, m(a_v * V1[0], a_v * V1[1]),
             m(a_v * V1[0] + b_v * V2[0], a_v * V1[1] + b_v * V2[1]),
             m(b_v * V2[0], b_v * V2[1])]
    d.line(quad0 + [quad0[0]], fill=(96, 104, 112), width=1)
    # 作用后：a 沿 v1 ×sx，b 沿 v2 ×sy（显示压缩）
    qa = np.array([disp * sx * a_v * V1[0], disp * sx * a_v * V1[1]])
    qb = np.array([disp * sy * b_v * V2[0], disp * sy * b_v * V2[1]])
    quad1 = [o, m(*qa), m(*(qa + qb)), m(*qb)]
    fill_poly(im, box, quad1, VIOLET, 40)
    d.line(quad1 + [quad1[0]], fill=VIOLET, width=2)
    arrow(d, o, m(*qa), CYAN, 2, 6)
    arrow(d, o, m(*qb), GOLD, 2, 6)
    d.ellipse((o[0] - 2, o[1] - 2, o[0] + 2, o[1] + 2), fill=WHITE)
    readout(d, box, "沿 v1 ×%.2f，沿 v2 ×%.2f   无剪切" % (sx, sy), VIOLET)


def steps_panel(im, d, box, data, t):
    """格5 三步分解：x --P inv--> c --D--> Dc --P--> Ax（流水线高亮）。"""
    x0, y0, x1, y1 = box
    stage = int(t / (DURATION / 3.0)) % 3
    labels = ["x", "[x]_B", "D[x]_B", "Ax"]
    sub = ["标准坐标", "P inv 换入", "D 拉伸", "P 换回"]
    x = np.array([1.0, 0.3])
    c = P_INV @ x
    dc = D @ c
    ax_ = A @ x
    vals = [
        "(%.2f,%.2f)" % (x[0], x[1]),
        "(%.2f,%.2f)" % (c[0], c[1]),
        "(%.2f,%.2f)" % (dc[0], dc[1]),
        "(%.2f,%.2f)" % (ax_[0], ax_[1]),
    ]
    n = 4
    inner = x1 - x0 - 32
    step = inner / n
    cy = y0 + HEADER_H + 74
    for i in range(n):
        cx = x0 + 16 + step * (i + 0.5)
        active = (i == stage or i == stage + 1)
        col = CYAN if active else (96, 102, 110)
        r = 24
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=2,
                  fill=(28, 34, 40) if active else PANEL_BG)
        en_text(d, labels[i], (cx, cy - 5), 14, col, anchor="mm")
        cn_text(d, sub[i], (cx, cy + r + 9), 12, col if active else DIMTEXT, anchor="mm")
        en_text(d, vals[i], (cx, cy + r + 27), 11, TEXT, anchor="mm")
        if i < n - 1:
            ax = x0 + 16 + step * (i + 1)
            arrow(d, (cx + r + 2, cy), (ax + r - 5, cy), GOLD if i == stage else GRID, 2, 5)
    readout(d, box, "第 %d 步：%s" % (stage + 1, sub[stage + 1]))


def verify_panel(im, d, box, data, t):
    """格6 重建验证：现场重算 P D P inv，逐元素与 A 比较。"""
    x0, y0, x1, y1 = box
    rec = P @ D @ P_INV
    err = float(np.linalg.norm(A - rec, "fro"))
    # 画 2x2 矩阵网格：左 A，右 PDPinv
    top = y0 + HEADER_H + 16
    cell = 54
    lx = x0 + 46
    rx = x1 - 46 - 2 * cell
    reveal = int(4 * min(1.0, (t % 12.0) / 8.0))  # 逐元素点亮 0..4
    for k, (mat, mx, tag) in enumerate(((A, lx, "A"), (rec, rx, "P D P inv"))):
        en_text(d, tag, (mx + cell, top - 8), 14, CYAN if k == 0 else GOLD, anchor="mm")
        for i in range(2):
            for j in range(2):
                idx = i * 2 + j
                bx = mx + j * cell
                by = top + i * cell
                col = WHITE if (k == 0 or idx < reveal) else (70, 76, 84)
                d.rectangle((bx, by, bx + cell - 4, by + cell - 4), outline=GRID, width=1)
                en_text(d, "%.2f" % mat[i, j], (bx + cell / 2 - 2, by + cell / 2 - 2),
                        18, col, anchor="mm")
    readout(d, box, "Frobenius 误差 = %.4f   → 分解精确成立" % err, GREEN)


def powers_panel(im, d, box, data, t):
    """格7 矩阵幂：n 增大，An=PDnP inv 把任意向量甩向主特征方向 v1。"""
    gb = graph_box(box)
    m = frame_graph(d, gb)
    o = axes(m, d, gb)
    n = 1.0 + 9.0 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 26.0))
    # 取 v0=(1,0.3)，算 A^n v0 = P diag(5^n,2^n) P inv v0
    v0 = np.array([1.0, 0.3])
    c = P_INV @ v0
    cn_ = np.array([(L1 ** n) * c[0], (L2 ** n) * c[1]])
    An_v = P @ cn_
    An_v = An_v / np.linalg.norm(An_v) * 1.6
    # 主特征线
    d.line([o, m(1.9 * V1[0], 1.9 * V1[1])], fill=tuple(int(x * 0.42) for x in CYAN), width=1)
    arrow(d, o, m(*An_v), RED, 2, 7)
    arrow(d, o, m(1.6 * V1[0], 1.6 * V1[1]), CYAN, 2, 6)
    cosang = abs(float(np.dot(An_v, V1) / np.linalg.norm(An_v)))
    ang = math.degrees(math.acos(max(-1.0, min(1.0, cosang))))
    d.ellipse((o[0] - 2, o[1] - 2, o[0] + 2, o[1] + 2), fill=WHITE)
    readout(d, box, "n=%.1f   5^n/2^n=%.0f   与 v1 夹角=%.1f°" % (n, (L1 / L2) ** n, ang))


def fails_panel(im, d, box, data, t):
    """格8 失效情形：剪切 Jordan 块只有一条特征线，凑不齐基。"""
    gb = graph_box(box)
    m = frame_graph(d, gb)
    o = axes(m, d, gb)
    J = np.array([[1.0, 1.0], [0.0, 1.0]])
    # 剪切量随时间
    k = 0.35 + 0.55 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 20.0))
    Jk = np.array([[1.0, k], [0.0, 1.0]])
    # 单位方格
    q0 = [o, m(1.1, 0), m(1.1, 1.1), m(0, 1.1)]
    d.line(q0 + [q0[0]], fill=(96, 104, 112), width=1)
    # 剪切后
    e1 = Jk @ np.array([1.1, 0.0]); e2 = Jk @ np.array([0.0, 1.1])
    q1 = [o, m(*e1), m(*(e1 + e2)), m(*e2)]
    fill_poly(im, box, q1, RED, 40)
    d.line(q1 + [q1[0]], fill=RED, width=2)
    arrow(d, o, m(*e1), CYAN, 2, 7)
    arrow(d, o, m(*e2), GOLD, 2, 7)
    # 唯一特征线 y=0
    d.line([o, m(2.3, 0)], fill=CYAN, width=2)
    cn_text(d, "唯一的特征线 y=0", (gb[0] + 8, gb[1] + 12), 11, CYAN)
    d.ellipse((o[0] - 2, o[1] - 2, o[0] + 2, o[1] + 2), fill=WHITE)
    readout(d, box, "几何重数 1 < 代数重数 2 → 不可对角化", RED)


# ---------------- title layers ----------------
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
    TITLE_LAYER = _text_layer("对角化", FONT_CN, 36, WHITE)
    SUB_LAYER = _text_layer("D I A G O N A L I Z A T I O N   /   E I G E N B A S I S   D E C O M P O S I T I O N", FONT_EN, 11, DIMTEXT)
    WATER_LAYER = _text_layer("AIMaker-Lab", FONT_EN, 12, (120, 126, 136))


def paste_faded(im, layer, cx, cy, fade):
    w, h = layer.size
    xy = (int(cx - w / 2), int(cy - h / 2))
    if fade >= 0.999:
        im.paste(layer, xy, layer)
    else:
        tmp = layer.copy()
        tmp.putalpha(layer.getchannel("A").point(lambda p: int(p * fade)))
        im.paste(tmp, xy, tmp)


CAPTIONS = [
    "对角化的灵魂：找到一组特殊方向，矩阵作用时它们只被拉伸、不转向。",
    "这些方向叫特征向量，拉伸倍数就是特征值：这里 lambda1=5、lambda2=2。",
    "把特征向量并排组成矩阵 P，它记录了从标准坐标到特征坐标的换基翻译。",
    "在特征坐标这个新视角里，同一个变换只剩沿两轴分别拉伸，矩阵变成对角阵 D。",
    "于是任意作用拆成三步：P 换入、D 拉伸、P 逆换回，合起来就是 A=P D P 逆。",
    "现场重算 P D P 逆，四个元素与 A 逐一吻合，Frobenius 误差为零——分解不是近似。",
    "算高次幂时对角形式显威力：A 的 n 次方等于 P D 的 n 次方 P 逆，主特征值迅速压倒另一个。",
    "但不是所有矩阵都幸运：剪切矩阵只有一条特征线，凑不齐一组基，就无法对角化。",
]

SPECS = [
    ("dir", 0, 0, 3, dir_panel),
    ("stretch", 0, 1, 3, stretch_panel),
    ("basis", 0, 2, 3, basis_panel),
    ("diag", 1, 0, 3, diag_panel),
    ("steps", 1, 1, 3, steps_panel),
    ("verify", 1, 2, 3, verify_panel),
    ("powers", 2, 0, 2, powers_panel),
    ("fails", 2, 1, 2, fails_panel),
]


def render_frame(data, idx):
    t = idx / FPS
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.6)
    paste_faded(im, TITLE_LAYER, W // 2, 38, fade)
    paste_faded(im, SUB_LAYER, W // 2, 82, fade)
    w, h = WATER_LAYER.size
    paste_faded(im, WATER_LAYER, W - 8 - w // 2, 40, fade)

    for key, row, col, ncols, painter in SPECS:
        y0 = ROW_Y[row]
        rh = ROW_H[row]
        total = W - 2 * MARGIN - (ncols - 1) * GUTTER
        pw = total // ncols
        x0 = MARGIN + col * (pw + GUTTER)
        box = (x0, y0, x0 + pw, y0 + rh)
        panel_base(d, box)
        draw_header(d, im, key, box)
        painter(im, d, box, data, t)

    seg = DURATION / len(CAPTIONS)
    ci = min(int(t / seg), len(CAPTIONS) - 1)
    top = H - CAPTION_H
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((MARGIN, top + 16, W - MARGIN, top + 18), fill=(48, 52, 58))
    d.rectangle((MARGIN, top + 16,
                 MARGIN + int((W - 2 * MARGIN) * idx / NFRAMES), top + 18), fill=CYAN)
    cn_text(d, CAPTIONS[ci], (W // 2, top + 38), 20, WHITE, anchor="mt")
    cn_text(d, "八格并行 · 数值随视频时间连续演化", (W // 2, top + 84), 13, DIMTEXT, anchor="mt")
    en_text(d, "8 PANELS   ·   LIVE DIAGONALIZATION", (W // 2, top + 116), 12, DIMTEXT, anchor="mt")
    return im


# ---------------- render entry points ----------------
def render_preview():
    data = None
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i * (NFRAMES - 1) / 20)
        render_frame(data, idx).resize((W // 2, H // 2), Image.LANCZOS).save(
            os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21", out)


def render_full():
    ensure_formulas()
    init_layers()
    data = None
    out = os.path.join(HERE, "diagonalization_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-preset", "veryfast", "-crf", "20", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for idx in range(NFRAMES):
        proc.stdin.write(render_frame(data, idx).tobytes())
        if idx % 300 == 0:
            print("frame", idx, flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError("ffmpeg failed: %s" % rc)
    print("rendered", out, os.path.getsize(out))
    print("NS total frames:", NFRAMES)


if __name__ == "__main__":
    ensure_formulas()
    init_layers()
    if "--preview" in sys.argv:
        render_preview()
    else:
        render_full()
