# -*- coding: utf-8 -*-
"""
向量与线性组合 (Vectors and Linear Combinations) — 风格 A 经典单主题公式链
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.
中央几何图：格点平面 + 基向量 u(青) / w(紫) + 平行四边形 a·u + b·w = v(红)。
固定公式链全程不动，只动系数 a,b、平行四边形、合成向量与数值。无 Manim、无 LaTeX。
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
GRID = (48, 52, 58)
GRID_DIM = (34, 37, 42)
TEXT = (214, 219, 226)
DIMTEXT = (126, 132, 141)
CYAN = (74, 214, 200)
RED = (232, 96, 82)
GOLD = (240, 186, 84)
VIOLET = (172, 138, 226)
WHITE = (238, 240, 243)

import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

U = np.array([2.0, 0.8])
VW = np.array([0.6, 1.8])

FORMULAS = {
    "f1": r"$\mathbf{v}=a\mathbf{u}+b\mathbf{w}$",
    "f2": r"$\mathrm{span}\{\mathbf{u},\mathbf{w}\}=\{a\mathbf{u}+b\mathbf{w}:a,b\in\mathbb{R}\}$",
    "f3": r"$a\mathbf{u}+b\mathbf{w}=(2a+0.6b,\ 0.8a+1.8b)$",
    "f4": r"$\det[\mathbf{u}\ \mathbf{w}]=2(1.8)-0.8(0.6)=3.12\neq 0$",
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


def dashed(d, p0, p1, color, width=1, dash=8, gap=6):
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


def arrow(d, p0, p1, color, width=4, head=14):
    x0, y0 = p0; x1, y1 = p1
    d.line([(x0, y0), (x1, y1)], fill=color, width=width)
    ang = math.atan2(y1-y0, x1-x0)
    a1 = ang + math.pi*0.84
    a2 = ang - math.pi*0.84
    d.polygon([(x1, y1), (x1+head*math.cos(a1), y1+head*math.sin(a1)),
               (x1+head*math.cos(a2), y1+head*math.sin(a2))], fill=color)


def _text_layer(text, font_path, size, color):
    fnt = ImageFont.truetype(font_path, size)
    bb = ImageDraw.Draw(Image.new("RGB", (8, 8))).textbbox((0, 0), text, font=fnt)
    tw, th = bb[2]-bb[0]+12, bb[3]-bb[1]+12
    layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((6-bb[0], 6-bb[1]), text, font=fnt, fill=color+(255,), anchor="lt")
    return layer


TITLE_LAYER = None
SUB_LAYER = None
WATER_LAYER = None


def init_layers():
    global TITLE_LAYER, SUB_LAYER, WATER_LAYER
    TITLE_LAYER = _text_layer("向量与线性组合", FONT_CN, 46, WHITE)
    SUB_LAYER = _text_layer("V E C T O R S   A N D   L I N E A R   C O M B I N A T I O N S", FONT_EN, 15, CYAN)
    WATER_LAYER = _text_layer("AIMaker-Lab", FONT_EN, 16, DIMTEXT)


def paste_faded(im, layer, cx, cy, fade):
    w, h = layer.size
    xy = (int(cx - w/2), int(cy - h/2))
    if fade >= 0.999:
        im.paste(layer, xy, layer)
    else:
        tmp = layer.copy()
        tmp.putalpha(layer.getchannel("A").point(lambda p: int(p*fade)))
        im.paste(tmp, xy, tmp)


# 平面几何映射：中心 + 单格像素
OX, OY = W // 2, 480
CELL = 80

# 阶段划分（秒）
# 0-3 intro: u,w 出现
# 3-8 scale: a,b 扫动，展示伸缩
# 8-15 add: 平行四边形 + 合成向量
# 15-19 span: 网格点亮，张成整个平面
# 19-22 dependence: 结论 + det
PHASES = [
    (0.0, 3.0, "intro",     "把两个向量 u、w 固定在平面上，它们就是一对原料。"),
    (3.0, 8.0, "scale",     "系数 a、b 任意伸缩：a·u 沿青色方向，b·w 沿紫色方向。"),
    (8.0, 15.0, "add",      "首尾相接：a·u + b·w = v，红色对角线就是合成向量。"),
    (15.0, 19.0, "span",    "让 a、b 取遍所有实数，v 铺满整个平面 —— 这就是张成空间。"),
    (19.0, 22.0, "depend",  "只要 det[u w] ≠ 0，两向量不共线，就能到达平面上任意一点。"),
]


def phase_at(t):
    for lo, hi, key, cap in PHASES:
        if lo <= t < hi:
            return key, cap
    return PHASES[-1][2], PHASES[-1][3]


def coeffs_at(t):
    """各阶段 a,b 的取值（纯内存动态数字）。"""
    if t < 3.0:
        return 0.0, 0.0
    if t < 8.0:
        s = (t - 3.0) / 5.0
        return 1.8*math.sin(2*math.pi*s), 1.5*math.sin(2*math.pi*s + 1.1)
    if t < 15.0:
        s = (t - 8.0) / 7.0
        return 1.2 + 0.9*math.sin(2*math.pi*s), -0.7 + 0.9*math.sin(2*math.pi*s + 1.3)
    if t < 19.0:
        s = (t - 15.0) / 4.0
        return 2.2*math.sin(2*math.pi*s), 2.0*math.sin(2*math.pi*s + 0.8)
    return 1.6, -0.9


def px(p):
    return (int(OX + p[0]*CELL), int(OY - p[1]*CELL))


def draw_plane(d, t, key):
    # 网格：格点平面 x,y ∈ [-5,5]
    R = 4
    for k in range(-R, R+1):
        col = GRID if k == 0 else GRID_DIM
        wdt = 2 if k == 0 else 1
        d.line([px((k, -R)), px((k, R))], fill=col, width=wdt)
        d.line([px((-R, k)), px((R, k))], fill=col, width=wdt)
    # 格点
    for i in range(-R, R+1):
        for j in range(-R, R+1):
            x, y = px((i, j))
            d.ellipse((x-2, y-2, x+2, y+2), fill=(58, 64, 70))
    # 坐标轴箭头与标签
    en_text(None, d, "x", px((5.15, -0.28)), 18, DIMTEXT)
    en_text(None, d, "y", px((0.16, 5.05)), 18, DIMTEXT)


def draw_span_points(im, d, t, key):
    """span 阶段：用 a,b 扫描生成密集格点，展示铺满平面。"""
    if key not in ("span", "depend"):
        return
    s = (t - 15.0) / 4.0 if key == "span" else 1.0
    frac = min(1.0, max(0.0, s))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    rng = int(2 + 9*frac)
    for ai in range(-rng, rng+1):
        for bi in range(-rng, rng+1):
            a = ai*0.28
            b = bi*0.28
            p = a*U + b*VW
            if abs(p[0]) > 4.0 or abs(p[1]) > 4.0:
                continue
            x, y = px(p)
            alpha = int(30 + 90*frac)
            ld.ellipse((x-2, y-2, x+2, y+2), fill=CYAN+(alpha,))
    im.paste(layer, (0, 0), layer)


def draw_vectors(im, d, t, key):
    a, b = coeffs_at(t)
    o = px((0, 0))
    au = a*U
    bw = b*VW
    v = au + bw

    # 基向量 u,w（始终常亮，intro 阶段渐显）
    ua = min(1.0, t/1.0)
    wa = min(1.0, max(0.0, (t-0.6)/1.0))
    if ua > 0:
        arrow(d, o, px(U), CYAN, 3, 13)
        en_text(None, d, "u", (px(U)[0]+12, px(U)[1]-6), 22, CYAN, bold=True)
    if wa > 0:
        arrow(d, o, px(VW), VIOLET, 3, 13)
        en_text(None, d, "w", (px(VW)[0]+10, px(VW)[1]+8), 22, VIOLET, bold=True)

    if key in ("scale", "add", "span", "depend"):
        # a·u（青）与 b·w（紫），从 u/w 端点区分
        if abs(a) > 0.03:
            arrow(d, o, px(au), CYAN, 4, 14)
            en_text(None, d, "a·u", (px(au)[0]+8, px(au)[1]-24), 20, CYAN)
        if abs(b) > 0.03:
            arrow(d, o, px(bw), VIOLET, 4, 14)
            en_text(None, d, "b·w", (px(bw)[0]+8, px(bw)[1]+12), 20, VIOLET)

    if key in ("add", "span", "depend"):
        # 平行四边形虚线补边
        dashed(d, px(au), px(v), VIOLET, 2)
        dashed(d, px(bw), px(v), CYAN, 2)
        # 合成向量 v（红）
        arrow(d, o, px(v), RED, 5, 16)
        en_text(None, d, "v", (px(v)[0]+10, px(v)[1]-10), 24, RED, bold=True)
        # 标注 a·u 与 b·w 在平行边上的位置
        en_text(None, d, "a·u", ((px(au)[0]+px(v)[0])//2+6, (px(au)[1]+px(v)[1])//2-18), 18, VIOLET)
        en_text(None, d, "b·w", ((px(bw)[0]+px(v)[0])//2+6, (px(bw)[1]+px(v)[1])//2+10), 18, CYAN)
    return a, b, v


def render_frame(idx):
    t = idx / FPS
    key, cap = phase_at(t)
    a, b = coeffs_at(t)
    v = a*U + b*VW

    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t/1.4)
    paste_faded(im, TITLE_LAYER, W//2, 42, fade)
    paste_faded(im, SUB_LAYER, W//2, 90, fade)
    ww, wh = WATER_LAYER.size
    paste_faded(im, WATER_LAYER, W-14-ww//2, 42, fade)

    # 图例
    lx = 92
    en_text(None, d, "u  BASIS", (lx, 130), 17, CYAN)
    en_text(None, d, "w  BASIS", (lx+190, 130), 17, VIOLET)
    en_text(None, d, "v = a·u + b·w", (lx+380, 130), 17, RED)

    # 平面
    draw_plane(d, t, key)
    draw_span_points(im, d, t, key)
    draw_vectors(im, d, t, key)

    # 数值读数：三个数字框
    box_y = 838
    for x, label, val, col in [
        (152, "系数 a", "%+.2f" % a, CYAN),
        (540, "系数 b", "%+.2f" % b, VIOLET),
        (928, "合成 v", "(%+.2f, %+.2f)" % (v[0], v[1]), RED),
    ]:
        d.rounded_rectangle((x-150, box_y, x+150, box_y+72), radius=8,
                            fill=(24, 26, 30), outline=GRID, width=1)
        cn_text(None, d, label, (x, box_y+14), 17, DIMTEXT, anchor="mt")
        en_text(None, d, val, (x, box_y+40), 23, col, anchor="mt", bold=True)

    # 固定公式链（4 行，全程不动）
    fy = 944
    highlights = {"intro": 0, "scale": 0, "add": 0, "span": 1, "depend": 3}
    hi = highlights[key]
    for i, fk in enumerate(["f1", "f2", "f3", "f4"]):
        img = formula_img(fk)
        fw, fh = img.size
        maxw = W - 120
        maxh = 44
        sc = min(1.0, maxw/fw, maxh/fh)
        if sc < 1.0:
            img = img.resize((max(1, int(fw*sc)), max(1, int(fh*sc))), Image.LANCZOS)
        if i == hi:
            d.rounded_rectangle((52, fy-3, W-52, fy+maxh+3), radius=6,
                                fill=(30, 32, 37), outline=(70, 74, 82), width=1)
        im.paste(img, (int((W-img.size[0])//2), fy+(maxh-img.size[1])//2), img)
        fy += 50

    # 底部讲述 + 进度条
    top = 1192
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((40, top+12, W-40, top+14), fill=(48, 52, 58))
    d.rectangle((40, top+12, 40+int((W-80)*idx/NFRAMES), top+14), fill=CYAN)
    cn_text(im, d, cap, (W//2, top+34), 19, WHITE, anchor="mt")
    en_text(im, d, "a u + b w  SPANS THE PLANE WHEN det[u w] IS NONZERO",
            (W//2, top+76), 13, DIMTEXT, anchor="mt")
    return im


def render_preview():
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i*(NFRAMES-1)/20)
        render_frame(idx).resize((W//2, H//2), Image.LANCZOS).save(
            os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21", out)


def render_full():
    ensure_formulas()
    init_layers()
    out = os.path.join(HERE, "lc_silent.mp4")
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
