# -*- coding: utf-8 -*-
"""
特征值与特征向量 (Eigenvalues and Eigenvectors) — 风格 D 双面板教程
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.
左栏 = 几何：单位圆 -> 椭圆，旋转向量与它的像，两条方向不变的特征向量射线。
右栏 = 解析：特征多项式 det(A-lambda I)=lambda^2-4lambda+3 曲线与根游标。
固定公式链全程不动，只动向量 / 游标 / 数值。无 Manim、无 LaTeX。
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
PANEL_BG = (22, 24, 28)
GRID = (48, 52, 58)
TEXT = (214, 219, 226)
DIMTEXT = (126, 132, 141)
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
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

A = np.array([[2.0, 1.0], [1.0, 2.0]])

FORMULAS = {
    "eig":  r"$A\mathbf{v}=\lambda\mathbf{v}$",
    "char": r"$\det(A-\lambda I)=\lambda^2-4\lambda+3=0$",
    "det":  r"$(\lambda-1)(\lambda-3)=0$",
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


def cn_text(im, d, text, xy, size, fill, anchor=None, font=None):
    f = ImageFont.truetype(font or FONT_CN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def en_text(im, d, text, xy, size, fill, anchor=None, bold=False):
    f = ImageFont.truetype(FONT_EN_B if bold else FONT_EN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def paste_fit(im, img, xy, maxw, maxh, anchor="lt"):
    fw, fh = img.size
    scale = min(1.0, maxw / fw, maxh / fh)
    if scale < 1.0:
        img = img.resize((max(1, int(fw*scale)), max(1, int(fh*scale))), Image.LANCZOS)
    w, h = img.size
    x, y = xy
    if anchor == "mt":
        x -= w // 2
    elif anchor == "rt":
        x -= w
    elif anchor == "mm":
        x -= w // 2; y -= h // 2
    im.paste(img, (int(x), int(y)), img)
    return w, h


def dashed(d, p0, p1, color, width=1, dash=7, gap=5):
    x0, y0 = p0; x1, y1 = p1
    dx, dy = x1-x0, y1-y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    n = int(L / (dash+gap)) + 1
    for i in range(n):
        s = i*(dash+gap); e = min(s+dash, L)
        if s >= L:
            break
        d.line([(x0+dx*s/L, y0+dy*s/L), (x0+dx*e/L, y0+dy*e/L)], fill=color, width=width)


def arrow(d, p0, p1, color, width=3, head=11):
    x0, y0 = p0; x1, y1 = p1
    d.line([(x0, y0), (x1, y1)], fill=color, width=width)
    ang = math.atan2(y1-y0, x1-x0)
    a1 = ang + math.pi*0.83
    a2 = ang - math.pi*0.83
    d.polygon([(x1, y1), (x1+head*math.cos(a1), y1+head*math.sin(a1)),
               (x1+head*math.cos(a2), y1+head*math.sin(a2))], fill=color)


def panel_base(d, box, header):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0, x1, y1), radius=10, fill=PANEL_BG, outline=GRID, width=1)
    d.line([(x0+12, y0+52), (x1-12, y0+52)], fill=GRID, width=1)
    cn_text(None, d, header, (x0+16, y0+26), 22, WHITE, anchor="lm")


def _text_layer(text, font_path, size, color):
    fnt = ImageFont.truetype(font_path, size)
    bb = ImageDraw.Draw(Image.new("RGB", (8, 8))).textbbox((0, 0), text, font=fnt)
    tw, th = bb[2]-bb[0]+12, bb[3]-bb[1]+12
    layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((6-bb[0], 6-bb[1]), text, font=fnt, fill=color+(255,), anchor="lt")
    return layer


TITLE = SUB = WATER = None


def init_layers():
    global TITLE, SUB, WATER
    TITLE = _text_layer("特征值与特征向量", FONT_CN, 38, WHITE)
    SUB = _text_layer("E I G E N V A L U E S   A N D   E I G E N V E C T O R S", FONT_EN, 12, DIMTEXT)
    WATER = _text_layer("AIMaker-Lab", FONT_EN, 12, (118, 124, 134))


def paste_faded(im, layer, cx, cy, fade):
    w, h = layer.size
    xy = (int(cx-w/2), int(cy-h/2))
    if fade >= 0.999:
        im.paste(layer, xy, layer)
    else:
        tmp = layer.copy()
        tmp.putalpha(layer.getchannel("A").point(lambda p: int(p*fade)))
        im.paste(tmp, xy, tmp)


# ---------------------------------------------------------------------------
# 左栏：几何 —— 单位圆 -> 椭圆，旋转向量与它的像，两条特征向量射线
# ---------------------------------------------------------------------------
def left_panel(im, d, box, t):
    x0, y0, x1, y1 = box
    panel_base(d, box, "① 几何：谁变换后方向不变？")
    cx, cy = (x0+x1)//2, y0 + 350
    R = 196.0
    scale = R / 1.0  # 单位圆半径 R；特征值 3 的像会到 3R，需缩放显示

    # 显示范围：把 A 作用后的椭圆压进画面，用 disp_scale
    disp = 0.30  # 3*R*disp = 0.9R 可见
    def P(x, y):
        return (cx + x*R*disp, cy - y*R*disp)

    # 网格 + 坐标轴
    for gx in range(-3, 4):
        px = cx + gx*R*disp
        d.line([(px, cy-150), (px, cy+150)], fill=GRID, width=1)
    for gy in range(-3, 4):
        py = cy + gy*R*disp
        d.line([(cx-150, py), (cx+150, py)], fill=GRID, width=1)
    d.line([(cx-158, cy), (cx+158, cy)], fill=(96,102,110), width=1)
    d.line([(cx, cy-158), (cx, cy+158)], fill=(96,102,110), width=1)

    # 单位圆（虚线，青）
    circ = [P(math.cos(a), math.sin(a)) for a in np.linspace(0, 2*math.pi, 160)]
    for i in range(len(circ)-1):
        dashed(d, circ[i], circ[i+1], CYAN, width=1, dash=6, gap=4)

    # 椭圆 = A 作用单位圆 (A 对称，长轴沿 (1,1) 方向 3 倍，短轴沿 (1,-1) 方向 1 倍)
    ell = []
    for a in np.linspace(0, 2*math.pi, 200):
        v = np.array([math.cos(a), math.sin(a)])
        av = A @ v
        ell.append(P(av[0], av[1]))
    for i in range(len(ell)-1):
        d.line([ell[i], ell[i+1]], fill=GOLD, width=2)

    # 两条特征向量射线（固定），青=λ3 方向 (1,1)，紫=λ1 方向 (1,-1)
    u3 = np.array([1.0, 1.0])/math.sqrt(2)
    u1 = np.array([1.0, -1.0])/math.sqrt(2)
    for u, col, lam in [(u3, CYAN, 3), (u1, VIOLET, 1)]:
        p_end = P(u[0]*3.2, u[1]*3.2)
        p_neg = P(-u[0]*3.2, -u[1]*3.2)
        dashed(d, p_neg, p_end, col, width=1, dash=5, gap=5)
        # 单位点（圆上）与像点（椭圆上）
        pu = P(u[0], u[1]); pau = P(lam*u[0], lam*u[1])
        d.ellipse((pu[0]-4, pu[1]-4, pu[0]+4, pu[1]+4), fill=CYAN)
        d.ellipse((pau[0]-5, pau[1]-5, pau[0]+5, pau[1]+5), outline=col, width=2)

    # 旋转的普通向量 v(t) 与它的像 A v(t)
    theta = 2*math.pi*(t/DURATION)*1.0 + 0.35
    v = np.array([math.cos(theta), math.sin(theta)])
    av = A @ v
    pv = P(v[0], v[1]); pav = P(av[0], av[1])
    arrow(d, (cx, cy), pv, RED, width=3, head=10)
    arrow(d, (cx, cy), pav, GOLD, width=3, head=10)
    d.ellipse((pv[0]-3, pv[1]-3, pv[0]+3, pv[1]+3), fill=RED)

    # 标签
    en_text(im, d, "v", (pv[0]+8, pv[1]-2), 16, RED, bold=True)
    en_text(im, d, "A v", (pav[0]+8, pav[1]-2), 16, GOLD, bold=True)
    en_text(im, d, "unit circle", (x0+16, y0+64), 13, CYAN)
    en_text(im, d, "image ellipse", (x0+16, y0+84), 13, GOLD)

    # 图例 + 读数区
    ly = y0 + 610
    cn_text(im, d, "青线方向 (1,1)：放大 3 倍，方向不变", (x0+18, ly), 18, CYAN)
    cn_text(im, d, "紫线方向 (1,-1)：放大 1 倍，方向不变", (x0+18, ly+34), 18, VIOLET)
    ang_v = math.degrees(math.atan2(v[1], v[0]))
    ang_av = math.degrees(math.atan2(av[1], av[0]))
    d.line([(x0+18, ly+72), (x1-18, ly+72)], fill=GRID, width=1)
    cn_text(im, d, "普通向量 v：方向 %+.1f° → A v：%+.1f°  (转了 %.1f°)"
            % (ang_v, ang_av, abs(ang_av-ang_v)), (x0+18, ly+90), 16, TEXT)
    cn_text(im, d, "只有这两条射线上的向量，变换后仍留在原方向", (x0+18, ly+122), 16, DIMTEXT)


# ---------------------------------------------------------------------------
# 右栏：解析 —— 特征多项式曲线 + 根游标 + 矩阵示意
# ---------------------------------------------------------------------------
def right_panel(im, d, box, t):
    x0, y0, x1, y1 = box
    panel_base(d, box, "② 解析：det(A−λI)=0 的根")
    gx0, gy0, gx1, gy1 = x0+58, y0+92, x1-40, y0+560

    lmin, lmax = 0.0, 4.5
    pmin, pmax = -1.2, 7.0
    def M(lam, p):
        return (gx0 + (lam-lmin)/(lmax-lmin)*(gx1-gx0),
                gy1 - (p-pmin)/(pmax-pmin)*(gy1-gy0))

    # 网格
    for lv in range(0, 5):
        x, _ = M(lv, 0)
        dashed(d, (x, gy0), (x, gy1), GRID, width=1, dash=4, gap=4)
        en_text(im, d, "%d" % lv, (x, gy1+6), 12, DIMTEXT, anchor="mt")
    for pv in range(-1, 8, 2):
        _, y = M(0, pv)
        dashed(d, (gx0, y), (gx1, y), GRID, width=1, dash=4, gap=4)
        en_text(im, d, "%d" % pv, (gx0-8, y), 12, DIMTEXT, anchor="rm")
    d.line([(gx0, M(0, 0)[1]), (gx1, M(0, 0)[1])], fill=(96,102,110), width=1)
    d.line([(M(0,0)[0], gy0), (M(0,0)[0], gy1)], fill=(96,102,110), width=1)
    en_text(im, d, "lambda", (gx1, M(0,0)[1]+8), 13, DIMTEXT, anchor="rt")
    en_text(im, d, "p(lambda)", (gx0+6, gy0+2), 13, DIMTEXT)

    # 曲线 p(lam) = lam^2 - 4lam + 3
    pts = [M(lv, lv*lv-4*lv+3) for lv in np.linspace(lmin, lmax, 240)]
    for i in range(len(pts)-1):
        d.line([pts[i], pts[i+1]], fill=CYAN, width=2)

    # 根标记 λ=1, λ=3（固定常亮）
    for root, col, lab in [(1.0, VIOLET, "lambda=1"), (3.0, CYAN, "lambda=3")]:
        x, y = M(root, 0)
        d.ellipse((x-6, y-6, x+6, y+6), fill=col)
        en_text(im, d, lab, (x, gy1-24), 14, col, anchor="mt", bold=True)

    # 游标：λ 从 0 扫到 4.5 再回到 0（往返），停在根附近时高亮
    phase = (t / DURATION)
    lam = 4.5 * (0.5 - 0.5*math.cos(2*math.pi*phase))  # 0->4.5->0 平滑往返
    pval = lam*lam - 4*lam + 3
    xc, yc = M(lam, pval)
    d.line([(xc, gy0), (xc, gy1)], fill=GOLD, width=1)
    d.ellipse((xc-7, yc-7, xc+7, yc+7), fill=GOLD, outline=WHITE, width=1)

    # 读数框
    rx, ry = x0+40, y0+600
    d.rounded_rectangle((rx, ry, x1-40, ry+104), radius=8, fill=(28,31,36), outline=GRID, width=1)
    en_text(im, d, "lambda = %.3f" % lam, (rx+16, ry+14), 20, GOLD, bold=True)
    en_text(im, d, "p(lambda) = %.3f" % pval, (rx+16, ry+46), 20, WHITE)
    near1 = abs(lam-1) < 0.12
    near3 = abs(lam-3) < 0.12
    if near1:
        cn_text(im, d, "p=0 → lambda=1 是特征值", (rx+16, ry+82), 17, VIOLET)
    elif near3:
        cn_text(im, d, "p=0 → lambda=3 是特征值", (rx+16, ry+82), 17, CYAN)
    elif abs(pval) < 0.4:
        cn_text(im, d, "接近零点：det(A−λI)→0", (rx+16, ry+82), 17, GOLD)
    else:
        en_text(im, d, "det(A - lambda I) != 0", (rx+16, ry+82), 16, DIMTEXT)

    # 矩阵示意（固定）
    my = y0 + 742
    en_text(im, d, "A =", (x0+40, my), 22, WHITE, bold=True)
    bx0, bx1 = x0+92, x0+228
    d.line([(bx0+10, my-34), (bx0, my-34), (bx0, my+34), (bx0+10, my+34)], fill=WHITE, width=2)
    d.line([(bx1-10, my-34), (bx1, my-34), (bx1, my+34), (bx1-10, my+34)], fill=WHITE, width=2)
    for row, vals in enumerate([[2,1],[1,2]]):
        for col, val in enumerate(vals):
            en_text(im, d, str(val), (bx0+34+col*46, my-14+row*30), 20, TEXT, anchor="mm")
    en_text(im, d, "trace = 4 = 3+1   ·   det A = 3 = 3*1", (x0+40, my+50), 16, DIMTEXT)

    # 结论行（面板内底部，固定）
    d.line([(x0+18, y0+826), (x1-18, y0+826)], fill=GRID, width=1)
    cn_text(im, d, "结论：", (x0+38, y0+844), 18, WHITE, anchor="lm")
    cn_text(im, d, "λ=3 对应方向 (1,1)，放大 3 倍", (x0+38, y0+878), 17, CYAN)
    cn_text(im, d, "λ=1 对应方向 (1,−1)，保持不变", (x0+38, y0+910), 17, VIOLET)


CAPTIONS = [
    "先看几何：单位圆被 A 拉成椭圆。绝大多数向量的方向都被转动了，唯独两条射线例外。",
    "青线方向 (1,1) 被放大 3 倍，紫线方向 (1,-1) 被放大 1 倍 —— 方向都没变，这就是特征向量。",
    "再看解析：解 det(A−λI)=λ²−4λ+3=0，两个根 λ=3 与 λ=1 正是那两条射线的放大倍数。",
]


def render_frame(data, idx):
    t = idx / FPS
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t/1.4)
    paste_faded(im, TITLE, W//2-140, 46, fade)
    paste_faded(im, SUB, W//2-140, 92, fade)
    w, h = WATER.size
    paste_faded(im, WATER, W-8-w//2, 46, fade)

    # 固定公式链（顶部）
    fy = 118
    d.line([(20, fy+66), (W-20, fy+66)], fill=GRID, width=1)
    paste_fit(im, formula_img("eig"), (34, fy+6), 250, 52)
    paste_fit(im, formula_img("char"), (300, fy+6), 470, 52)
    paste_fit(im, formula_img("det"), (790, fy+6), 250, 52)
    cn_text(im, d, "固定公式链 · 只动向量 / 根游标 / 数值", (W//2, fy+80), 15, DIMTEXT, anchor="mt")

    # 双面板
    MARGIN, GUTTER = 20, 16
    pw = (W - 2*MARGIN - GUTTER)//2
    left = (MARGIN, 214, MARGIN+pw, 1148)
    right = (MARGIN+pw+GUTTER, 214, W-MARGIN, 1148)
    left_panel(im, d, left, t)
    right_panel(im, d, right, t)

    # 底部讲述 + 进度
    top = 1162
    d.rectangle((0, top, W, H), fill=(20,22,26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((MARGIN, top+14, W-MARGIN, top+16), fill=(48,52,58))
    d.rectangle((MARGIN, top+14, MARGIN+int((W-2*MARGIN)*idx/NFRAMES), top+16), fill=CYAN)
    seg = DURATION/len(CAPTIONS)
    ci = min(int(t/seg), len(CAPTIONS)-1)
    cn_text(im, d, CAPTIONS[ci], (W//2, top+34), 22, WHITE, anchor="mt")
    en_text(im, d, "GEOMETRY  <->  CHARACTERISTIC EQUATION", (W//2, top+82), 13, DIMTEXT, anchor="mt")
    return im


def render_preview():
    data = None
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i*(NFRAMES-1)/20)
        render_frame(data, idx).resize((W//2, H//2), Image.LANCZOS).save(os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21", out)


def render_full():
    ensure_formulas()
    init_layers()
    data = None
    out = os.path.join(HERE, "eigen_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "20", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for idx in range(NFRAMES):
        proc.stdin.write(render_frame(data, idx).tobytes())
        if idx % 150 == 0:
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
