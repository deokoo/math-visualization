# -*- coding: utf-8 -*-
"""
行列式面积图鉴 (Determinant as Area) — 风格 C 多面板仪表盘
1080x1350 (4:5) 30fps 70s = 2100 frames. Layout 3+3+2 (eight panels).
Self-contained: numpy numeric + PIL drawing + matplotlib mathtext PNG.
No Manim, no LaTeX. Frames streamed straight into an H.264 yuv420p silent mp4.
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

FORMULAS = {
    "area":   r"$D=ad-bc=\det[a,b]$",
    "shear":  r"$S(k):(x,y)\mapsto(x+ky,y),\quad \det S=1$",
    "rot":    r"$\det R_\theta=\cos^2\theta+\sin^2\theta=1$",
    "scale":  r"$\det\mathrm{diag}(s_x,s_y)=s_xs_y$",
    "flip":   r"$\det F=-1$",
    "collapse": r"$b\parallel a\ \Rightarrow\ \det[a,b]=0$",
    "compose": r"$\det(AB)=\det A\cdot\det B$",
    "volume": r"$V=|\det(u,v,w)|$",
}
PANEL_CN = {
    "area": "有向面积", "shear": "剪切保面积", "rot": "旋转保面积",
    "scale": "伸缩倍率", "flip": "反射翻面", "collapse": "共线塌缩",
    "compose": "复合倍率", "volume": "三维体积",
}
PANEL_EN = {
    "area": "SIGNED AREA", "shear": "SHEAR", "rot": "ROTATION", "scale": "SCALING",
    "flip": "REFLECTION", "collapse": "COLLAPSE", "compose": "COMPOSITION", "volume": "VOLUME",
}


def _fname(key):
    return os.path.join(FORM, key + ".png")


def _render_formula(tex, path, size=26):
    # High source resolution -> LANCZOS downscale keeps glyphs crisp on screen.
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


def parallelogram(im, d, box, va, vb, fill=CYAN, edge=CYAN, unit=True):
    """Draw unit square (ghost) and transformed parallelogram from two column vectors."""
    m = frame_graph(d, graph_box(box))
    o = m(0, 0)
    d.line([(m(-2.6, 0)[0], int(o[1])), (m(2.6, 0)[0], int(o[1]))], fill=(58, 63, 70), width=1)
    d.line([(int(o[0]), m(0, -2.0)[1]), (int(o[0]), m(0, 2.0)[1])], fill=(58, 63, 70), width=1)
    if unit:
        sq = [m(0, 0), m(1, 0), m(1, 1), m(0, 1)]
        d.line(sq + [sq[0]], fill=(82, 88, 96), width=1)
    pa = m(float(va[0]), float(va[1]))
    pb = m(float(vb[0]), float(vb[1]))
    pab = m(float(va[0] + vb[0]), float(va[1] + vb[1]))
    fill_poly(im, box, [o, pa, pab, pb], fill, 48)
    d.line([o, pa, pab, pb, o], fill=edge, width=2)
    arrow(d, o, pa, fill, 2, 6)
    arrow(d, o, pb, GOLD, 2, 6)
    en_text(d, "a", (pa[0] + 5, pa[1] - 4), 12, fill)
    en_text(d, "b", (pb[0] + 5, pb[1] - 4), 12, GOLD)
    d.ellipse((o[0] - 2, o[1] - 2, o[0] + 2, o[1] + 2), fill=WHITE)
    return m


def det2(va, vb):
    return float(va[0] * vb[1] - va[1] * vb[0])


# ---------------- eight panels ----------------
def area_panel(im, d, box, data, t):
    a = (1.45 + 0.18 * math.sin(2 * math.pi * t / 17.0),
         0.40 + 0.18 * math.sin(2 * math.pi * t / 23.0 + 0.4))
    b = (-0.35 + 0.20 * math.sin(2 * math.pi * t / 19.0 + 1.0),
         1.10 + 0.15 * math.sin(2 * math.pi * t / 21.0))
    parallelogram(im, d, box, a, b)
    dv = det2(a, b)
    readout(d, box, "det = %.3f    面积 = %.3f" % (dv, abs(dv)))


def shear_panel(im, d, box, data, t):
    k = 1.05 * math.sin(2 * math.pi * t / 18.0)
    parallelogram(im, d, box, (1.0, 0.0), (k, 1.0))
    readout(d, box, "k = %+.2f    面积恒为 %.3f（只斜不胀）" % (k, abs(det2((1, 0), (k, 1)))))


def rotation_panel(im, d, box, data, t):
    th = 2 * math.pi * t / 25.0
    va = (math.cos(th), math.sin(th))
    vb = (-math.sin(th), math.cos(th))
    parallelogram(im, d, box, va, vb)
    readout(d, box, "theta = %.2f rad    面积 %.3f = cos²+sin²" % (th % (2 * math.pi), det2(va, vb)))


def scale_panel(im, d, box, data, t):
    sx = 0.65 + 0.85 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 20.0))
    sy = 0.55 + 0.80 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 27.0 + 1.0))
    parallelogram(im, d, box, (sx, 0.0), (0.0, sy))
    readout(d, box, "sx = %.2f  sy = %.2f    面积 = %.3f" % (sx, sy, sx * sy))


def flip_panel(im, d, box, data, t):
    ph = math.pi / 8.0 + 0.30 * math.sin(2 * math.pi * t / 22.0)
    c, s = math.cos(2 * ph), math.sin(2 * ph)
    parallelogram(im, d, box, (c, s), (s, -c), fill=RED, edge=RED)
    # orientation cue: ordered a then b, clockwise = negative
    m = frame_graph(d, graph_box(box))
    o = m(0, 0)
    d.arc((o[0] - 30, o[1] - 30, o[0] + 30, o[1] + 30), 20, 300, fill=GOLD, width=2)
    pa = m(float(c), float(s))
    arrow(d, (o[0] + 26, o[1] - 16), (o[0] + 16, o[1] - 26), GOLD, 2, 6)
    readout(d, box, "镜轴 %.2f rad    有向面积 = %.3f（翻面）" % (ph, det2((c, s), (s, -c))), RED)


def collapse_panel(im, d, box, data, t):
    a = np.array([0.98, 0.40])
    delta = 0.50 * math.sin(2 * math.pi * t / 20.0)
    b = 1.25 * a + delta * np.array([-a[1], a[0]])
    parallelogram(im, d, box, a, b, fill=VIOLET, edge=VIOLET)
    dv = det2(a, b)
    readout(d, box, "b = 1.25a + %.2f·垂直分量    面积 = %.3f" % (delta, abs(dv)), VIOLET)


def compose_panel(im, d, box, data, t):
    k = 0.72 * math.sin(2 * math.pi * t / 19.0)
    A = np.array([[1.20, 0.25], [0.0, 0.85]])
    B = np.array([[1.05, k], [0.0, 0.95]])
    AB = A @ B
    m = frame_graph(d, graph_box(box))
    o = m(0, 0)
    va1, vb1 = A[:, 0], A[:, 1]
    va2, vb2 = AB[:, 0], AB[:, 1]
    p1 = [o, m(*va1), m(*(va1 + vb1)), m(*vb1)]
    fill_poly(im, box, p1, GOLD, 32)
    d.line(p1 + [p1[0]], fill=GOLD, width=2)
    p2 = [o, m(*va2), m(*(va2 + vb2)), m(*vb2)]
    fill_poly(im, box, p2, CYAN, 46)
    d.line(p2 + [p2[0]], fill=CYAN, width=2)
    arrow(d, o, m(*va2), CYAN, 2, 6)
    arrow(d, o, m(*vb2), GOLD, 2, 6)
    d.ellipse((o[0] - 2, o[1] - 2, o[0] + 2, o[1] + 2), fill=WHITE)
    en_text(d, "A then B  =>  AB", (box[0] + 12, box[1] + HEADER_H + 8), 11, DIMTEXT)
    readout(d, box, "detA=%.3f  detB=%.3f  detAB=%.3f" %
            (np.linalg.det(A), np.linalg.det(B), np.linalg.det(AB)))


def volume_panel(im, d, box, data, t):
    w_z = 0.92 + 0.22 * math.sin(2 * math.pi * t / 23.0)
    u = np.array([1.30, 0.10, 0.0])
    v = np.array([0.15, 1.10, 0.02])
    w = np.array([0.02, 0.08, w_z])
    gb = graph_box(box)
    gx0, gy0, gx1, gy1 = gb
    scale_px = 58.0
    ox = gx0 + (gx1 - gx0) * 0.46
    oy = gy1 - 38
    def proj(p):
        x, y, z = p
        return (ox + scale_px * (x - 0.62 * y), oy - scale_px * (z + 0.45 * y))
    O = proj(np.zeros(3))
    Pu, Pv, Pw = proj(u), proj(v), proj(w)
    Uv, Vw, Wu, Uvw = proj(u + v), proj(v + w), proj(u + w), proj(u + v + w)
    fill_poly(im, box, [O, Pu, Uv, Pv], CYAN, 40)
    fill_poly(im, box, [Pv, Uv, Uvw, Vw], VIOLET, 34)
    fill_poly(im, box, [Pu, Uvw, Wu, Pw], GOLD, 34)
    for seg in ([O, Pu], [O, Pv], [O, Pw], [Pu, Uv], [Pv, Uv],
                [Pu, Wu], [Pw, Wu], [Pv, Vw], [Pw, Vw],
                [Uv, Uvw], [Wu, Uvw], [Vw, Uvw]):
        d.line([seg[0], seg[1]], fill=(105, 116, 128), width=1)
    arrow(d, O, Pu, CYAN, 2, 6)
    arrow(d, O, Pv, VIOLET, 2, 6)
    arrow(d, O, Pw, GOLD, 2, 6)
    en_text(d, "u", (Pu[0] + 5, Pu[1] + 2), 12, CYAN)
    en_text(d, "v", (Pv[0] + 5, Pv[1] + 2), 12, VIOLET)
    en_text(d, "w", (Pw[0] + 5, Pw[1] - 12), 12, GOLD)
    readout(d, box, "V = %.3f = 底面积 × 高" % abs(np.linalg.det(np.column_stack([u, v, w]))))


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
    TITLE_LAYER = _text_layer("行列式面积", FONT_CN, 36, WHITE)
    SUB_LAYER = _text_layer("D E T E R M I N A N T   A S   A R E A   /   S I G N E D   V O L U M E", FONT_EN, 11, DIMTEXT)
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
    "行列式不是一坨代数：det[a,b] 就是两列向量张成平行四边形的有向面积。",
    "剪切只把方块推斜，底和高都没变，于是 det 仍是 1，面积原封不动。",
    "旋转把整个图形转过一个角，cos²θ+sin²θ=1，所以面积也不会变。",
    "横竖分别拉伸 s_x 与 s_y，面积就按 s_x·s_y 放大或缩小。",
    "镜像反射让 a、b 的左右顺序翻过来，面积大小不变但符号变成 -1。",
    "当两列向量共线，平行四边形压成一条线段，面积和 det 同时归零。",
    "先做 A 再做 B，面积倍率相乘：det(AB)=det A·det B，不需要重算形状。",
    "三个向量在三维里撑出平行六面体，行列式绝对值就是它的体积。",
]

SPECS = [
    ("area", 0, 0, 3, area_panel),
    ("shear", 0, 1, 3, shear_panel),
    ("rot", 0, 2, 3, rotation_panel),
    ("scale", 1, 0, 3, scale_panel),
    ("flip", 1, 1, 3, flip_panel),
    ("collapse", 1, 2, 3, collapse_panel),
    ("compose", 2, 0, 2, compose_panel),
    ("volume", 2, 1, 2, volume_panel),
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
    cn_text(d, CAPTIONS[ci], (W // 2, top + 38), 21, WHITE, anchor="mt")
    cn_text(d, "八格并行 · 数值随视频时间连续演化", (W // 2, top + 84), 13, DIMTEXT, anchor="mt")
    en_text(d, "8 PANELS   ·   LIVE DETERMINANTS", (W // 2, top + 116), 12, DIMTEXT, anchor="mt")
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
    out = os.path.join(HERE, "determinant_silent.mp4")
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
