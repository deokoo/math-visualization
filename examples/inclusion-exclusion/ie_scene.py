# -*- coding: utf-8 -*-
"""
容斥原理 (Principle of Inclusion-Exclusion) — 风格 D 双面板教程
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.

左栏 = 集合几何：两圆交叠双计数 → 元素卡片落位 → 三圆 7 原子区逐块点亮
      → 1..30 的 6x5 倍数网格 → 补集互素 8 格 → 交替符号层级图。
右栏 = 解析对照：二集合公式 → 逐元素校验 → 三集合公式与净计数
      → 2/3/5 倍数代入 → 欧拉函数补集验算 → 一般容斥与二项式恒等式。

固定公式链全程不动，只动区域高亮 / 计数表 / 网格 / 判定。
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
import matplotlib as _mpl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import precheck as P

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
GREEN = (126, 214, 150)
AMBER = (218, 148, 62)
WHITE = (238, 240, 243)

_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# 阶段：(key, start, end) —— phase_at 必须按结束时间 p[2] 判定
PHASES = [
    ("intro",   0.0,  2.8),
    ("two",     2.8,  6.4),
    ("three",   6.4, 10.8),
    ("count",  10.8, 15.2),
    ("verify", 15.2, 19.0),
    ("general", 19.0, 22.0),
]
PHASE_INFO = {
    "intro":   {"cn": "两个集合相加，中间那块被数了两遍",
                "en": "THE OVERLAP IS COUNTED TWICE",
                "cap": "直接把 A 与 B 的元素个数相加，交集里的元素被算了两次，减去一次交集恰好补正。"},
    "two":     {"cn": "两集合：先加，再减交集",
                "en": "S1 UNION S2 · ELEMENT BY ELEMENT",
                "cap": "S1={1,2,3,4,5} 与 S2={4,5,6,7} 共 5+4=9 次计数，减去交集的 2 个元素，并集恰为 7 个。"},
    "three":   {"cn": "三集合：七块原子区，净计数都是 1",
                "en": "THREE SETS · SEVEN ATOMIC REGIONS",
                "cap": "三圆把并集切成 7 块：只属一盏加 1 次，属两盏加 2 次减 1 次，属三盏加 3 次减 3 次再加 1 次。"},
    "count":   {"cn": "实例：1 到 30 中 2、3、5 的倍数",
                "en": "MULTIPLES OF 2, 3 AND 5 IN 1..30",
                "cap": "15+10+6 减去两两重合的 5+3+2，再加回三重重合的 30，得 22 个能被 2 或 3 或 5 整除的数。"},
    "verify":  {"cn": "补集验算：剩下 8 个与 30 互素",
                "en": "COMPLEMENT · COPRIME TO 30",
                "cap": "1、7、11、13、17、19、23、29 共 8 个，即欧拉函数 phi(30)=8，故 30-8=22，与容斥结果一致。"},
    "general": {"cn": "推广到 n 个集合：奇偶交替",
                "en": "ALTERNATING SIGNS FOR N SETS",
                "cap": "对任意同时属于 k 个集合的元素，容斥给它的净计数是 C(k,1)-C(k,2)+...=1，所以公式恒成立。"},
}

FORMULAS = {
    "pie2":    r"$|A\cup B|=|A|+|B|-|A\cap B|$",
    "pie3":    r"$|A\cup B\cup C|=\sum |A_i|-\sum |A_i\cap A_j|+|A\cap B\cap C|$",
    "identity": r"$\sum_{j=1}^{k}(-1)^{j+1}C(k,j)=1$",
    "phi":     r"$|A\cup B\cup C|=|U|-\varphi(30)=30-8=22$",
    "eprod":   r"$\varphi(30)=30\left(1-\frac{1}{2}\right)\left(1-\frac{1}{3}\right)\left(1-\frac{1}{5}\right)=8$",
    "count30": r"$15+10+6-(5+3+2)+1=22$",
    "binom":   r"$\sum_{j=0}^{k}(-1)^j C(k,j)=0$",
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
        p = _fname(key)
        if not os.path.exists(p) or os.path.getsize(p) < 50:
            _render_formula(tex, p, 26)


_FCACHE = {}


def formula_img(key):
    if key not in _FCACHE:
        _FCACHE[key] = Image.open(_fname(key)).convert("RGBA")
    return _FCACHE[key]


def cn_text(d, text, xy, size, fill, anchor=None, font=None):
    d.text(xy, text, font=ImageFont.truetype(font or FONT_CN, size), fill=fill, anchor=anchor)


def en_text(d, text, xy, size, fill, anchor=None, bold=False):
    d.text(xy, text, font=ImageFont.truetype(FONT_EN_B if bold else FONT_EN, size),
           fill=fill, anchor=anchor)


def paste_fit(im, img, xy, maxw, maxh, anchor="lt"):
    fw, fh = img.size
    scale = min(1.0, maxw / fw, maxh / fh)
    if scale < 1.0:
        img = img.resize((max(1, int(fw * scale)), max(1, int(fh * scale))), Image.LANCZOS)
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


def panel_base(d, box, header):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0, x1, y1), radius=10, fill=PANEL_BG, outline=GRID, width=1)
    d.line([(x0 + 12, y0 + 52), (x1 - 12, y0 + 52)], fill=GRID, width=1)
    cn_text(d, header, (x0 + 16, y0 + 26), 21, WHITE, anchor="lm")


def badge(d, x, y, label, col, w=180, h=40):
    d.rounded_rectangle((x, y, x + w, y + h), radius=7,
                        fill=(26, 29, 34), outline=col, width=2)
    cn_text(d, label, (x + w / 2, y + h / 2), 17, col, anchor="mm")


def _text_layer(text, font_path, size, color):
    fnt = ImageFont.truetype(font_path, size)
    bb = ImageDraw.Draw(Image.new("RGB", (8, 8))).textbbox((0, 0), text, font=fnt)
    tw, th = bb[2] - bb[0] + 12, bb[3] - bb[1] + 12
    layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((6 - bb[0], 6 - bb[1]), text, font=fnt,
                               fill=color + (255,), anchor="lt")
    return layer


TITLE = SUB = WATER = None


def init_layers():
    global TITLE, SUB, WATER
    TITLE = _text_layer("容斥原理", FONT_CN, 38, WHITE)
    SUB = _text_layer("P R I N C I P L E   O F   I N C L U S I O N - E X C L U S I O N", FONT_EN, 12, DIMTEXT)
    WATER = _text_layer("AIMaker-Lab", FONT_EN, 12, (118, 124, 134))


def paste_faded(im, layer, cx, cy, fade):
    w, h = layer.size
    xy = (int(cx - w / 2), int(cy - h / 2))
    if fade >= 0.999:
        im.paste(layer, xy, layer)
    else:
        tmp = layer.copy()
        tmp.putalpha(layer.getchannel("A").point(lambda p: int(p * fade)))
        im.paste(tmp, xy, tmp)


def phase_at(t):
    for p in PHASES:
        if t < p[2]:
            return p[0]
    return PHASES[-1][0]


def phase_start_end(key):
    for p in PHASES:
        if p[0] == key:
            return p[1], p[2]
    return 0.0, DURATION


# ---------------- 三圆文氏图原子区代表点（由网格采样自动求质心，保证精确） ----------------
C3 = {"A": (195.0, 470.0), "B": (335.0, 470.0), "C": (265.0, 590.0)}
R3 = 126.0
ATOM_KEYS = ["a", "b", "c", "ab", "ac", "bc", "abc"]
ATOM_COL = {
    "a": CYAN, "b": VIOLET, "c": GOLD,
    "ab": GREEN, "ac": (230, 148, 118), "bc": (130, 178, 232), "abc": RED,
}


def _in_circle(x, y, c):
    return (x - c[0]) ** 2 + (y - c[1]) ** 2 <= R3 ** 2


def _atom_code(x, y):
    s = ""
    if _in_circle(x, y, C3["A"]): s += "a"
    if _in_circle(x, y, C3["B"]): s += "b"
    if _in_circle(x, y, C3["C"]): s += "c"
    return s


ATOM_CENTERS = {}
_c3_acc = {k: [0.0, 0.0, 0] for k in ATOM_KEYS}
for _y in np.arange(330, 730, 2):
    for _x in np.arange(60, 470, 2):
        _k = _atom_code(_x, _y)
        if _k in _c3_acc:
            _c3_acc[_k][0] += _x
            _c3_acc[_k][1] += _y
            _c3_acc[_k][2] += 1
for _k, (_sx, _sy, _cnt) in _c3_acc.items():
    ATOM_CENTERS[_k] = (_sx / _cnt, _sy / _cnt) if _cnt else (265.0, 500.0)

# 两圆文氏图（intro / two 共用）
C2 = {"A": (180.0, 490.0), "B": (352.0, 490.0)}
R2 = 134.0


def _polygon_pts(cx, cy, r, n=64):
    return [(cx + r * math.cos(2 * math.pi * i / n),
             cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def draw_two_circles(im, alpha_inter=0, alpha_a=0, alpha_b=0, labels=True):
    """用像素级区域判定绘制两圆的原子区，交集透镜形状完全精确。"""
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    ina = (xx - C2["A"][0]) ** 2 + (yy - C2["A"][1]) ** 2 <= R2 ** 2
    inb = (xx - C2["B"][0]) ** 2 + (yy - C2["B"][1]) ** 2 <= R2 ** 2
    arr[ina & ~inb] = CYAN + (alpha_a,)
    arr[inb & ~ina] = VIOLET + (alpha_b,)
    arr[ina & inb] = RED + (alpha_inter,)
    ov = Image.fromarray(arr, "RGBA")
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(im)
    for c in C2.values():
        d.ellipse((c[0] - R2, c[1] - R2, c[0] + R2, c[1] + R2), outline=GRID, width=2)
    if labels:
        en_text(d, "A", (C2["A"][0] - 82, C2["A"][1] - 68), 26, CYAN, anchor="mm", bold=True)
        en_text(d, "B", (C2["B"][0] + 82, C2["B"][1] - 68), 26, VIOLET, anchor="mm", bold=True)
    return im


def draw_three_circles(im, shown, alpha=88):
    """像素级判定绘制三圆文氏图 7 个原子区。"""
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    masks = {}
    for name, c in C3.items():
        masks[name] = (xx - c[0]) ** 2 + (yy - c[1]) ** 2 <= R3 ** 2
    for k in shown:
        m = np.ones((H, W), dtype=bool)
        for ch in k:
            m &= masks[ch.upper()]
        for ch in "ABC":
            if ch.lower() not in k:
                m &= ~masks[ch]
        arr[m] = ATOM_COL[k] + (alpha,)
    ov = Image.fromarray(arr, "RGBA")
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(im)
    for name, c in C3.items():
        d.ellipse((c[0] - R3, c[1] - R3, c[0] + R3, c[1] + R3), outline=GRID, width=2)
    en_text(d, "A", (C3["A"][0] - 86, C3["A"][1] - 66), 23, CYAN, anchor="mm", bold=True)
    en_text(d, "B", (C3["B"][0] + 86, C3["B"][1] - 66), 23, VIOLET, anchor="mm", bold=True)
    en_text(d, "C", (C3["C"][0], C3["C"][1] + 96), 23, GOLD, anchor="mm", bold=True)
    return im


# ---------------- 左栏绘制 ----------------
def left_panel(im, box, t, phase):
    x0, y0, x1, y1 = box
    start, end = phase_start_end(phase)
    prog = max(0.0, min(1.0, (t - start) / (end - start)))
    d = ImageDraw.Draw(im)
    panel_base(d, box, "① 几何：集合交叠与元素落位")

    if phase == "intro":
        ia = int(32 + 96 * min(1.0, prog * 1.8))
        im = draw_two_circles(im, alpha_inter=ia, alpha_a=24, alpha_b=24)
        d = ImageDraw.Draw(im)
        cx = (C2["A"][0] + C2["B"][0]) / 2
        en_text(d, "A and B", (cx, C2["A"][1]), 18, RED, anchor="mm", bold=True)
        cn_text(d, "被数了 2 次", (cx, C2["A"][1] + 30), 16, GOLD, anchor="mm")
        d.line([(x0 + 20, 700), (x1 - 20, 700)], fill=GRID, width=1)
        cn_text(d, "A 的圆里有 5 个元素", (x0 + 28, 738), 19, CYAN, anchor="lm")
        cn_text(d, "B 的圆里有 4 个元素", (x0 + 28, 782), 19, VIOLET, anchor="lm")
        cn_text(d, "中间重叠的 2 个元素两边都算到了", (x0 + 28, 826), 17, RED, anchor="lm")
        d.line([(x0 + 20, 876), (x1 - 20, 876)], fill=GRID, width=1)
        cn_text(d, "修复办法：先相加，再把重叠减一次", (x0 + 28, 914), 18, GOLD, anchor="lm")
        cn_text(d, "交集  A 且 B  =  {4, 5}", (x0 + 28, 962), 18, WHITE, anchor="lm")
        cn_text(d, "并集  A 或 B  =  {1,2,3,4,5,6,7}", (x0 + 28, 1008), 17, TEXT, anchor="lm")
        return im

    if phase == "two":
        im = draw_two_circles(im, alpha_inter=96, alpha_a=22, alpha_b=22, labels=True)
        d = ImageDraw.Draw(im)
        d.line([(x0 + 20, 684), (x1 - 20, 684)], fill=GRID, width=1)
        cols = [("只在 S1", ["1", "2", "3"], CYAN),
                ("交集 S1且S2", ["4", "5"], RED),
                ("只在 S2", ["6", "7"], VIOLET)]
        k = min(7, int(prog * 8.0) + 1)
        cnt = 0
        for ci, (head, elems, col) in enumerate(cols):
            bx = x0 + 22 + ci * 160
            d.rounded_rectangle((bx, 710, bx + 148, 1050), radius=8,
                                fill=(26, 29, 34), outline=col, width=1)
            cn_text(d, head, (bx + 74, 738), 15, col, anchor="mm")
            for j, el in enumerate(elems):
                on = cnt < k
                cnt += 1
                ry = 784 + j * 78
                d.rounded_rectangle((bx + 38, ry - 24, bx + 110, ry + 24), radius=6,
                                    fill=(38, 42, 48) if on else (24, 26, 30),
                                    outline=col if on else GRID, width=2 if on else 1)
                en_text(d, el, (bx + 74, ry), 22, WHITE if on else DIMTEXT,
                        anchor="mm", bold=True)
        cn_text(d, "已落位 %d / 7 个互不重复的并集元素" % k,
                (x0 + 28, 1094), 17, GOLD, anchor="lm")
        return im

    if phase == "three":
        shown = ATOM_KEYS[:min(7, int(prog * 7.4) + 1)]
        im = draw_three_circles(im, shown, alpha=96)
        d = ImageDraw.Draw(im)
        for k in shown:
            cx, cy = ATOM_CENTERS[k]
            rr = 17
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr),
                      fill=(22, 24, 28), outline=ATOM_COL[k], width=2)
            en_text(d, str(len(P.ATOMS[k])), (cx, cy), 13, ATOM_COL[k], anchor="mm", bold=True)
        d.line([(x0 + 20, 754), (x1 - 20, 754)], fill=GRID, width=1)
        cn_text(d, "点亮 %d / 7 块原子区" % len(shown), (x0 + 28, 788), 19, CYAN, anchor="lm")
        cn_text(d, "单区 +1 · 双区 +2 减 1 · 三区 +3 减 3 加 1",
                (x0 + 28, 834), 16, TEXT, anchor="lm")
        cn_text(d, "中央 30 同时属于 A、B、C，先加 3 次",
                (x0 + 28, 882), 16, RED, anchor="lm")
        cn_text(d, "两两交集多减了 1 次，必须再加回",
                (x0 + 28, 926), 16, GOLD, anchor="lm")
        d.line([(x0 + 20, 972), (x1 - 20, 972)], fill=GRID, width=1)
        cn_text(d, "7 块原子区元素数之和 = 22", (x0 + 28, 1006), 19, WHITE, anchor="lm")
        cn_text(d, "8 + 4 + 2 + 4 + 2 + 1 + 1 = 22", (x0 + 28, 1052), 16, DIMTEXT, anchor="lm")
        return im

    # count / verify 共用 6x5 网格
    gx0, gy0 = x0 + 44, 330
    cw, ch, gap = 68, 108, 4

    def draw_grid(verify_mode=False):
        k = min(30, int(prog * 32.0) + 1)
        for i in range(30):
            num = i + 1
            row, col = divmod(i, 5)
            px = gx0 + col * (cw + gap)
            py = gy0 + row * (ch + gap)
            on = i < k
            ina, inb, inc = num % 2 == 0, num % 3 == 0, num % 5 == 0
            tags = "".join(s for s, ok in (("2", ina), ("3", inb), ("5", inc)) if ok)
            if verify_mode:
                hit = not tags
                col_fill = (30, 62, 44) if hit else (26, 29, 34)
                outline = GREEN if (hit and on) else GRID
                tcol = GREEN if (hit and on) else (86, 92, 100)
            else:
                palette = {"2": CYAN, "3": VIOLET, "5": GOLD,
                           "23": GREEN, "25": (230, 148, 118), "35": (130, 178, 232),
                           "235": RED}
                c = palette.get(tags)
                col_fill = (26, 29, 34) if not c else (
                    tuple(int(v * 0.28 + 12) for v in c) if on else (22, 24, 28))
                outline = c if (c and on) else GRID
                tcol = WHITE if (c and on) else (88, 94, 102)
            d.rounded_rectangle((px, py, px + cw, py + ch), radius=6,
                                fill=col_fill, outline=outline, width=2 if (on and (verify_mode or tags)) else 1)
            en_text(d, str(num), (px + cw / 2, py + 36), 20, tcol if on else (70, 74, 80),
                    anchor="mm", bold=True)
            if tags and on and not verify_mode:
                en_text(d, tags, (px + cw / 2, py + 76), 14, outline, anchor="mm", bold=True)
            if verify_mode and not tags and on:
                cn_text(d, "互素", (px + cw / 2, py + 78), 11, GREEN, anchor="mm")
        cn_text(d, "扫描 %d / 30" % k, (x0 + 28, 1006), 18, GOLD, anchor="lm")
        return k

    if phase == "count":
        draw_grid(False)
        d.line([(x0 + 20, 1040), (x1 - 20, 1040)], fill=GRID, width=1)
        legend = [(CYAN, "2 的倍数"), (VIOLET, "3 的倍数"), (GOLD, "5 的倍数"),
                  (GREEN, "2与3重合"), ((230, 148, 118), "2与5重合"),
                  ((130, 178, 232), "3与5重合"), (RED, "三者重合")]
        for i, (c, lab) in enumerate(legend):
            lx = x0 + 26 + (i % 3) * 158
            ly = 1068 + (i // 3) * 38
            d.rectangle((lx, ly - 7, lx + 14, ly + 7), fill=c)
            cn_text(d, lab, (lx + 22, ly), 12, TEXT, anchor="lm")
        return im

    if phase == "verify":
        draw_grid(True)
        d.line([(x0 + 20, 1040), (x1 - 20, 1040)], fill=GRID, width=1)
        cn_text(d, "绿色 8 格既非 2、也非 3、也非 5 的倍数",
                (x0 + 28, 1074), 16, GREEN, anchor="lm")
        cn_text(d, "它们恰好与 30 互素：phi(30) = 8",
                (x0 + 28, 1114), 17, WHITE, anchor="lm")
        return im

    # general：交替符号层级图
    d.line([(x0 + 20, 322), (x1 - 20, 322)], fill=GRID, width=1)
    for k in range(1, 5):
        ry = 350 + (k - 1) * 168
        on = prog * 4.4 >= k - 0.5
        col = CYAN if k % 2 == 1 else RED
        d.rounded_rectangle((x0 + 22, ry, x1 - 22, ry + 144), radius=8,
                            fill=(26, 29, 34), outline=col if on else GRID, width=1)
        cn_text(d, "同时属于 %d 个集合" % k, (x0 + 38, ry + 26), 17,
                col if on else DIMTEXT, anchor="lm")
        signs = ["+%d" % math.comb(k, j) if j % 2 == 1 else "-%d" % math.comb(k, j)
                 for j in range(1, k + 1)]
        txt = " ".join(signs) + " = 1"
        en_text(d, txt, (x0 + 38, ry + 78), 20, WHITE if on else DIMTEXT, anchor="lm", bold=True)
        cn_text(d, "加 %d 次 · 减 %d 次 · 净计 1 次" % (
            sum(math.comb(k, j) for j in range(1, k + 1) if j % 2 == 1),
            sum(math.comb(k, j) for j in range(1, k + 1) if j % 2 == 0)),
            (x0 + 38, ry + 118), 14, DIMTEXT, anchor="lm")
    cn_text(d, "奇加偶减：任意元素都恰好被计一次", (x0 + 28, 1100), 17, GOLD, anchor="lm")
    return im


# ---------------- 右栏绘制 ----------------
def right_panel(im, right_box, t, phase):
    x0, y0, x1, y1 = right_box
    start, end = phase_start_end(phase)
    prog = max(0.0, min(1.0, (t - start) / (end - start)))
    d = ImageDraw.Draw(im)
    panel_base(d, right_box, "② 解析：计数修正与公式")
    fw = x1 - x0 - 48

    if phase == "intro":
        cn_text(d, "两集合的计数修正", (x0 + 24, y0 + 148), 18, GOLD, anchor="lm")
        paste_fit(im, formula_img("pie2"), (x0 + 24, y0 + 188), fw, 58)
        d.line([(x0 + 18, y0 + 272), (x1 - 18, y0 + 272)], fill=GRID, width=1)
        rows = [("先加 |A|", "A 的每个元素计 1 次", CYAN),
                ("再加 |B|", "B 的每个元素计 1 次", VIOLET),
                ("交集被计 2 次", "多算了一次，必须减去 |A交B|", RED)]
        for i, (h, sub, col) in enumerate(rows):
            ry = y0 + 298 + i * 104
            d.rounded_rectangle((x0 + 22, ry - 8, x1 - 22, ry + 78), radius=6,
                                fill=(26, 29, 34), outline=col, width=1)
            cn_text(d, h, (x0 + 36, ry + 18), 18, col, anchor="lm")
            cn_text(d, sub, (x0 + 36, ry + 52), 15, TEXT, anchor="lm")
        by = y0 + 636
        cn_text(d, "关键：每个元素最终只应被计 1 次", (x0 + 26, by), 16, GOLD, anchor="lm")
        cn_text(d, "容斥 = 先容（加），后斥（减重复）", (x0 + 26, by + 44), 16, DIMTEXT, anchor="lm")
        return

    if phase == "two":
        cn_text(d, "逐项代入两集合公式", (x0 + 24, y0 + 148), 18, GOLD, anchor="lm")
        paste_fit(im, formula_img("pie2"), (x0 + 24, y0 + 188), fw, 58)
        d.line([(x0 + 18, y0 + 272), (x1 - 18, y0 + 272)], fill=GRID, width=1)
        rows = [("|S1|", "5", "{1,2,3,4,5}", CYAN),
                ("|S2|", "4", "{4,5,6,7}", VIOLET),
                ("|S1 交 S2|", "2", "{4,5}", RED),
                ("|S1 并 S2|", "7", "{1..7}", GREEN)]
        for i, (lab, val, elems, col) in enumerate(rows):
            ry = y0 + 294 + i * 78
            d.rounded_rectangle((x0 + 22, ry - 6, x1 - 22, ry + 60), radius=6,
                                fill=(30, 46, 36) if i == 3 else (26, 29, 34),
                                outline=col if i >= 2 else GRID, width=1)
            cn_text(d, lab, (x0 + 36, ry + 26), 16, col, anchor="lm")
            en_text(d, val, (x0 + 206, ry + 26), 22, WHITE, anchor="lm", bold=True)
            en_text(d, elems, (x1 - 34, ry + 26), 15, DIMTEXT, anchor="rm")
        by = y0 + 626
        badge(d, x0 + 26, by, "5 + 4 - 2 = 7", GREEN, w=210)
        cn_text(d, "9 次计数减去 2 次重复", (x0 + 26, by + 60), 17, TEXT, anchor="lm")
        cn_text(d, "不重不漏地覆盖全部 7 个元素", (x0 + 26, by + 100), 16, DIMTEXT, anchor="lm")
        return

    if phase == "three":
        cn_text(d, "三集合容斥公式", (x0 + 24, y0 + 148), 18, GOLD, anchor="lm")
        paste_fit(im, formula_img("pie3"), (x0 + 20, y0 + 190), fw + 8, 58)
        d.line([(x0 + 18, y0 + 272), (x1 - 18, y0 + 272)], fill=GRID, width=1)
        cn_text(d, "每个元素的净计数", (x0 + 24, y0 + 298), 17, TEXT, anchor="lm")
        rows = [("只属 1 个集合", "+1", "1 次单集", CYAN),
                ("同时属 2 个集合", "+2 -1 = +1", "2 单集 1 双集", GREEN),
                ("同时属 3 个集合", "+3 -3 +1 = +1", "3 单集 3 双集 1 三重", RED)]
        for i, (lab, val, note, col) in enumerate(rows):
            ry = y0 + 336 + i * 104
            d.rounded_rectangle((x0 + 22, ry - 8, x1 - 22, ry + 78), radius=6,
                                fill=(26, 29, 34), outline=col, width=1)
            cn_text(d, lab, (x0 + 36, ry + 16), 16, col, anchor="lm")
            en_text(d, val, (x0 + 36, ry + 52), 20, WHITE, anchor="lm", bold=True)
            cn_text(d, note, (x1 - 34, ry + 52), 13, DIMTEXT, anchor="rm")
        by = y0 + 656
        cn_text(d, "交替符号的本质：把重复计数全部抵消", (x0 + 26, by), 16, GOLD, anchor="lm")
        return

    if phase == "count":
        cn_text(d, "1 到 30：三个倍数集合", (x0 + 24, y0 + 148), 18, GOLD, anchor="lm")
        d.line([(x0 + 18, y0 + 186), (x1 - 18, y0 + 186)], fill=GRID, width=1)
        rows = [
            ("单集", "A=2倍数 15 · B=3倍数 10 · C=5倍数 6", "15+10+6 = 31", CYAN),
            ("两两交", "A交B=6倍数 5 · A交C=10倍数 3 · B交C=15倍数 2", "5+3+2 = 10", GOLD),
            ("三重交", "A交B交C = {30}，仅 1 个", "+ 1", RED),
        ]
        for i, (lab, desc, val, col) in enumerate(rows):
            ry = y0 + 204 + i * 118
            on = prog * 3.4 >= i + 0.4
            d.rounded_rectangle((x0 + 22, ry - 8, x1 - 22, ry + 96), radius=6,
                                fill=(26, 29, 34), outline=col if on else GRID, width=1)
            cn_text(d, lab, (x0 + 36, ry + 14), 15, col if on else DIMTEXT, anchor="lm")
            cn_text(d, desc, (x0 + 36, ry + 48), 13, TEXT if on else DIMTEXT, anchor="lm")
            en_text(d, val, (x0 + 36, ry + 78), 18, col if on else DIMTEXT, anchor="lm", bold=True)
        by = y0 + 580
        d.line([(x0 + 18, by - 10), (x1 - 18, by - 10)], fill=GRID, width=1)
        paste_fit(im, formula_img("count30"), (x0 + 24, by + 10), fw, 56)
        badge(d, x0 + 26, by + 84, "并集 = 22 个", GREEN, w=190)
        cn_text(d, "31 - 10 + 1 = 22", (x0 + 240, by + 104), 19, WHITE, anchor="lm")
        return

    if phase == "verify":
        cn_text(d, "从反面数更省事", (x0 + 24, y0 + 148), 18, GOLD, anchor="lm")
        paste_fit(im, formula_img("phi"), (x0 + 20, y0 + 190), fw + 8, 58)
        d.line([(x0 + 18, y0 + 272), (x1 - 18, y0 + 272)], fill=GRID, width=1)
        cn_text(d, "欧拉函数直接分解", (x0 + 24, y0 + 298), 17, TEXT, anchor="lm")
        paste_fit(im, formula_img("eprod"), (x0 + 20, y0 + 338), fw + 8, 58)
        d.line([(x0 + 18, y0 + 422), (x1 - 18, y0 + 422)], fill=GRID, width=1)
        cn_text(d, "补集（与 30 互素）", (x0 + 24, y0 + 448), 16, GREEN, anchor="lm")
        nums = "1, 7, 11, 13, 17, 19, 23, 29"
        d.rounded_rectangle((x0 + 22, y0 + 482, x1 - 22, y0 + 542), radius=6,
                            fill=(30, 46, 36), outline=GREEN, width=1)
        en_text(d, nums, (x0 + 36, y0 + 512), 17, WHITE, anchor="lm", bold=True)
        by = y0 + 590
        badge(d, x0 + 26, by, "30 - 8 = 22", GREEN, w=190)
        cn_text(d, "补集验算与容斥完全一致", (x0 + 26, by + 60), 17, GREEN, anchor="lm")
        cn_text(d, "考研常考：容斥 + 欧拉函数求互素个数", (x0 + 26, by + 102), 15, DIMTEXT, anchor="lm")
        return

    # general
    cn_text(d, "n 个集合的一般容斥原理", (x0 + 24, y0 + 148), 18, GOLD, anchor="lm")
    paste_fit(im, formula_img("identity"), (x0 + 20, y0 + 190), fw + 8, 58)
    d.line([(x0 + 18, y0 + 272), (x1 - 18, y0 + 272)], fill=GRID, width=1)
    cn_text(d, "由二项式定理保证", (x0 + 24, y0 + 298), 17, TEXT, anchor="lm")
    paste_fit(im, formula_img("binom"), (x0 + 20, y0 + 336), fw + 8, 56)
    d.line([(x0 + 18, y0 + 416), (x1 - 18, y0 + 416)], fill=GRID, width=1)
    cx = [x0 + 36, x0 + 100, x0 + 318, x0 + 418]
    for j, h in enumerate(["k", "交替和", "项数", "净值"]):
        cn_text(d, h, (cx[j], y0 + 444), 15, DIMTEXT, anchor="lm")
    d.line([(x0 + 24, y0 + 464), (x1 - 24, y0 + 464)], fill=GRID, width=1)
    for i, k in enumerate([1, 2, 3, 4]):
        ry = y0 + 486 + i * 62
        d.rounded_rectangle((x0 + 22, ry - 6, x1 - 22, ry + 44), radius=6,
                            fill=(26, 29, 34), outline=GRID, width=1)
        en_text(d, str(k), (cx[0], ry + 19), 19, CYAN, anchor="lm", bold=True)
        signs = ["+%d" % math.comb(k, j) if j % 2 == 1 else "-%d" % math.comb(k, j)
                 for j in range(1, k + 1)]
        en_text(d, " ".join(signs), (cx[1], ry + 20), 16,
                CYAN if k % 2 == 1 else RED, anchor="lm", bold=True)
        en_text(d, str(2 ** k - 1), (cx[2], ry + 19), 17, GOLD, anchor="lm", bold=True)
        en_text(d, "1", (cx[3], ry + 19), 20, GREEN, anchor="lm", bold=True)
    by = y0 + 732
    cn_text(d, "记忆口诀：奇次相加、偶次相减", (x0 + 26, by), 17, GOLD, anchor="lm")
    cn_text(d, "常用于整除计数、错排、满射数", (x0 + 26, by + 44), 16, DIMTEXT, anchor="lm")


CAPTIONS = [PHASE_INFO[p]["cap"] for p, _, _ in PHASES]


def _wrap_cn(d, text, size, maxw):
    fnt = ImageFont.truetype(FONT_CN, size)
    lines, cur = [], ""
    for ch in text:
        t = cur + ch
        if ImageDraw.Draw(Image.new("RGB", (8, 8))).textlength(t, font=fnt) > maxw and cur:
            lines.append(cur); cur = ch
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def render_frame(data, idx):
    t = idx / FPS
    phase = phase_at(t)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.4)
    paste_faded(im, TITLE, W // 2, 78, fade)
    paste_faded(im, SUB, W // 2, 124, fade)
    w, h = WATER.size
    paste_faded(im, WATER, W - 20 - w // 2, 78, fade)

    # 固定公式链
    fy = 150
    paste_fit(im, formula_img("pie2"), (24, fy + 2), 282, 44)
    d.line([(318, fy + 6), (318, fy + 52)], fill=GRID, width=1)
    paste_fit(im, formula_img("pie3"), (336, fy + 2), 356, 44)
    d.line([(704, fy + 6), (704, fy + 52)], fill=GRID, width=1)
    paste_fit(im, formula_img("identity"), (722, fy + 2), 332, 44)
    d.line([(20, fy + 60), (W - 20, fy + 60)], fill=GRID, width=1)
    cn_text(d, "固定公式链 · 只动区域高亮 / 元素落位 / 计数表 / 判定",
            (W // 2, fy + 66), 15, DIMTEXT, anchor="mt")

    MARGIN, GUTTER = 20, 16
    pw = (W - 2 * MARGIN - GUTTER) // 2
    left = (MARGIN, 246, MARGIN + pw, 1180)
    right = (MARGIN + pw + GUTTER, 246, W - MARGIN, 1180)
    im = left_panel(im, left, t, phase)
    d = ImageDraw.Draw(im)
    right_panel(im, right, t, phase)
    d = ImageDraw.Draw(im)

    top = 1194
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((MARGIN, top + 14, W - MARGIN, top + 16), fill=(48, 52, 58))
    d.rectangle((MARGIN, top + 14, MARGIN + int((W - 2 * MARGIN) * idx / NFRAMES), top + 16), fill=CYAN)
    lines = _wrap_cn(d, PHASE_INFO[phase]["cap"], 19, W - 60)
    yy = top + 34
    for ln in lines[:2]:
        cn_text(d, ln, (W // 2, yy), 19, WHITE, anchor="mt")
        yy += 28
    en_text(d, "OVERLAP   <->   ADD AND SUBTRACT   <->   ALTERNATING SIGNS",
            (W // 2, top + 98), 12, DIMTEXT, anchor="mt")
    return im


def render_preview():
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i * (NFRAMES - 1) / 20)
        render_frame(None, idx).resize((W // 2, H // 2), Image.LANCZOS).save(
            os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21", out)


def render_full():
    ensure_formulas()
    init_layers()
    out = os.path.join(HERE, "ie_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", "%dx%d" % (W, H), "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
           "-crf", "20", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for idx in range(NFRAMES):
        proc.stdin.write(render_frame(None, idx).tobytes())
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
    elif "--verify" in sys.argv:
        P.main()
    else:
        render_full()
