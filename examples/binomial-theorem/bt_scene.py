# -*- coding: utf-8 -*-
"""
二项式定理 (Binomial Theorem) — 风格 D 双面板教程
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.

左栏 = 组合几何：二选一路径树 → 杨辉三角递推与行和 → 4 槽 16 种选法按 b 个数归组
      → 合并同类项系数柱 → 对称与 2^n 行和 → 奇偶子集配对抵消。
右栏 = 解析对照：定理与逐项解释 → 递推与阶乘证明 → C(4,2)=6 与 6 个二元子集
      → (a+b)^4 完整展开与数值验算 → 对称性/行和公式 → 交错和归零与常用代入。

固定公式链全程不动，只动路径 / 三角 / 槽位 / 系数柱 / 高亮。
"""
import math
import os
import subprocess
import sys
from itertools import combinations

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
    ("intro",    0.0,  2.8),
    ("pascal",   2.8,  6.4),
    ("slots",    6.4, 10.4),
    ("expand",  10.4, 14.4),
    ("sym",     14.4, 18.2),
    ("identity", 18.2, 22.0),
]
PHASE_INFO = {
    "intro":    {"cn": "n 个括号相乘，每项都是 n 次二选一",
                 "en": "N BINARY CHOICES PER TERM",
                 "cap": "展开 (a+b)^n 时，每个括号选 a 或 b；一共 2^n 条路径，选了 k 个 b 的项合并成 C(n,k) a^(n-k) b^k。"},
    "pascal":   {"cn": "杨辉三角：相邻两数相加生成下一行",
                 "en": "PASCAL TRIANGLE · ADD TWO NEIGHBORS",
                 "cap": "每个节点等于到达它的路径数：C(n,k)=C(n-1,k-1)+C(n-1,k)，每一行相加恰好翻倍，行和等于 2^n。"},
    "slots":    {"cn": "4 个槽逐位选择：16 种选法按 b 的个数归组",
                 "en": "FOUR SLOTS · SIXTEEN CHOICES",
                 "cap": "从 4 个括号里挑 k 个取 b，选法数依次是 1, 4, 6, 4, 1；其中挑 2 个 b 有 C(4,2)=6 种。"},
    "expand":   {"cn": "合并同类项，系数就是杨辉三角第 4 行",
                 "en": "COLLECT LIKE TERMS · 1, 4, 6, 4, 1",
                 "cap": "把 16 项按 b 的个数合并得 a^4+4a^3b+6a^2b^2+4ab^3+b^4；代入 a=2,b=3 得 625，与 (2+3)^4 一致。"},
    "sym":      {"cn": "左右对称，行和 = 2 的 n 次方",
                 "en": "SYMMETRY AND ROW SUM 2^N",
                 "cap": "对称来自 C(n,k)=C(n,n-k)；令 a=b=1 立即得 sum C(n,k)=2^n，即 n 元集合的全部子集数。"},
    "identity": {"cn": "令 a=1, b=-1：奇偶子集一一抵消",
                 "en": "ALTERNATING SUM VANISHES",
                 "cap": "翻转第 1 个元素就把偶子集与奇子集一一配对，正负恰好抵消，所以 sum (-1)^k C(n,k)=(1-1)^n=0。"},
}

FORMULAS = {
    "chain1":      r"$(a+b)^n=\sum_{k=0}^{n} C(n,k)\,a^{\,n-k}b^{\,k}$",
    "chain2":      r"$C(n,k)=\frac{n!}{k!(n-k)!}$",
    "chain3":      r"$\sum_{k=0}^{n} C(n,k)=2^{n}$",
    "recur":       r"$C(n,k)=C(n-1,k-1)+C(n-1,k)$",
    "pascalproof": r"$C(3,1)+C(3,2)=3+3=6=C(4,2)$",
    "rows":        r"$S_n=2S_{n-1},\ S_0=1\ \Rightarrow\ S_n=2^n$",
    "c42":         r"$C(4,2)=\frac{4!}{2!\,2!}=6$",
    "expand4":     r"$(a+b)^4=a^4+4a^3b+6a^2b^2+4ab^3+b^4$",
    "numcheck":    r"$16+96+216+216+81=625=(2+3)^4$",
    "sym":         r"$C(n,k)=C(n,n-k)$",
    "sum":         r"$\sum_{k=0}^{n} C(n,k)=(1+1)^n=2^n$",
    "alt":         r"$\sum_{k=0}^{n} (-1)^k C(n,k)=(1-1)^n=0$",
    "alt4":        r"$1-4+6-4+1=0$",
    "gen1":        r"$(1+1)^n=2^n$",
    "gen2":        r"$(1-1)^n=0\quad (n\geq 1)$",
    "gen3":        r"$(1+x)^n=\sum_{k=0}^{n} C(n,k)x^k$",
    "cube":        r"$(a+b)^3=a^3+3a^2b+3ab^2+b^3$",
    "term0":       r"$a^4$",
    "term1":       r"$a^3b$",
    "term2":       r"$a^2b^2$",
    "term3":       r"$ab^3$",
    "term4":       r"$b^4$",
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
    TITLE = _text_layer("二项式定理", FONT_CN, 38, WHITE)
    SUB = _text_layer("B I N O M I A L   T H E O R E M", FONT_EN, 12, DIMTEXT)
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


def bits_str(mask, n=4):
    return "".join("b" if (mask >> (n - 1 - i)) & 1 else "a" for i in range(n))


# ---------------- 左栏：组合几何 ----------------
def left_panel(im, box, t, phase):
    x0, y0, x1, y1 = box
    start, end = phase_start_end(phase)
    prog = max(0.0, min(1.0, (t - start) / (end - start)))
    d = ImageDraw.Draw(im)
    panel_base(d, box, "① 几何：路径、格子与配对")

    if phase == "intro":
        # 3 层二选一路径树，目标路径 a-b-b（k=2）
        root = (x0 + 256, 360)
        levels = []
        for lv in range(4):
            cnt = 2 ** lv
            spacing = 410.0 / max(1, cnt - 1) if cnt > 1 else 0
            yy = 360 + lv * 112
            if cnt == 1:
                levels.append([root])
            else:
                levels.append([(x0 + 51 + i * spacing, yy) for i in range(cnt)])
        # 目标路径：第 0..2 层位掩码 0, 1, 3（a,b,b）
        path_nodes = [levels[0][0], levels[1][0], levels[2][1], levels[3][3]]
        shown_edges = min(14, int(prog * 16.0) + 2)
        eidx = 0
        for lv in range(3):
            for i, p in enumerate(levels[lv]):
                for b in (0, 1):
                    j = 2 * i + b
                    q = levels[lv + 1][j]
                    on = eidx < shown_edges
                    is_target = (lv == 0 and b == 0) or (lv == 1 and i == 0 and b == 1) or \
                                (lv == 2 and i == 1 and b == 1)
                    col = (GOLD if is_target else (CYAN if b == 0 else RED)) if on else GRID
                    d.line([p, q], fill=col, width=3 if (on and is_target) else (2 if on else 1))
                    if on and lv == 0:
                        en_text(d, "a" if b == 0 else "b", ((p[0] + q[0]) / 2 - 16, (p[1] + q[1]) / 2 - 6),
                                14, CYAN if b == 0 else RED, anchor="mm", bold=True)
                    eidx += 1
        for lv in range(4):
            for i, p in enumerate(levels[lv]):
                is_p = p in path_nodes
                rr = 11 if lv < 3 else 13
                col = GOLD if is_p else (TEXT if lv == 3 else DIMTEXT)
                d.ellipse((p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr),
                          fill=(38, 34, 24) if is_p else (26, 29, 34), outline=col, width=2 if is_p else 1)
                if lv == 3:
                    en_text(d, bits_str(i, 3), (p[0], p[1] + 30), 12,
                            GOLD if is_p else DIMTEXT, anchor="mm", bold=is_p)
        d.line([(x0 + 20, 800), (x1 - 20, 800)], fill=GRID, width=1)
        cn_text(d, "金色路径：a  b  b  得到 a b^2", (x0 + 28, 838), 18, GOLD, anchor="lm")
        cn_text(d, "同一终点有 3 条路径，系数就是 3", (x0 + 28, 886), 17, TEXT, anchor="lm")
        cn_text(d, "3 个括号 → 2^3 = 8 条不同路径", (x0 + 28, 934), 17, CYAN, anchor="lm")
        d.line([(x0 + 20, 978), (x1 - 20, 978)], fill=GRID, width=1)
        cn_text(d, "推广：n 层路径树共有 2^n 条路径", (x0 + 28, 1016), 18, WHITE, anchor="lm")
        cn_text(d, "终点按 b 的个数分层，层内路径数 = C(n,k)", (x0 + 28, 1062), 16, DIMTEXT, anchor="lm")
        return im

    if phase == "pascal":
        # 杨辉三角 n=0..5，逐行点亮
        shown_rows = min(6, int(prog * 6.6) + 1)
        top_y, row_gap, dx = 354, 102, 62
        for n in range(6):
            cy = top_y + n * row_gap
            xs = [x0 + 256 + (k - n / 2.0) * dx for k in range(n + 1)]
            on = n < shown_rows
            for k, cx in enumerate(xs):
                val = P.PASCAL[n][k]
                hi = (n == 4 and k == 2)
                col = GOLD if hi else (CYAN if on else GRID)
                d.ellipse((cx - 21, cy - 21, cx + 21, cy + 21),
                          fill=(40, 36, 24) if hi else (26, 29, 34),
                          outline=col if on else GRID, width=2 if (on and hi) else 1)
                en_text(d, str(val), (cx, cy), 15, WHITE if on else DIMTEXT,
                        anchor="mm", bold=hi)
            if on:
                en_text(d, "n=%d" % n, (x0 + 26, cy), 13, DIMTEXT, anchor="lm")
                en_text(d, "2^%d = %d" % (n, 2 ** n), (x1 - 24, cy), 13,
                        GOLD if n == 4 else DIMTEXT, anchor="rm")
        # 高亮递推三元组 C(4,2)=C(3,1)+C(3,2)
        if shown_rows >= 5:
            p31 = (x0 + 256 + (1 - 1.5) * dx, top_y + 3 * row_gap)
            p32 = (x0 + 256 + (2 - 1.5) * dx, top_y + 3 * row_gap)
            p42 = (x0 + 256 + (2 - 2.0) * dx, top_y + 4 * row_gap)
            d.line([p31, p42], fill=GOLD, width=2)
            d.line([p32, p42], fill=GOLD, width=2)
        d.line([(x0 + 20, 980), (x1 - 20, 980)], fill=GRID, width=1)
        cn_text(d, "金色示例：C(4,2) = 3 + 3 = 6" if shown_rows >= 5 else "逐行生成：上一行相邻两数相加",
                (x0 + 28, 1016), 18, GOLD if shown_rows >= 5 else CYAN, anchor="lm")
        cn_text(d, "每个节点 = 从顶端走到该格的路径数", (x0 + 28, 1060), 16, TEXT, anchor="lm")
        cn_text(d, "右列是行和：1, 2, 4, 8, 16, 32", (x0 + 28, 1102), 16, DIMTEXT, anchor="lm")
        return im

    if phase == "slots":
        # 4 槽逐位枚举 16 种选法
        k = min(15, int(prog * 16.6))
        slot_x = [x0 + 46 + i * 108 for i in range(4)]
        for i, sx in enumerate(slot_x):
            ch = "b" if (k >> (3 - i)) & 1 else "a"
            col = RED if ch == "b" else CYAN
            d.rounded_rectangle((sx, 340, sx + 90, 428), radius=8,
                                fill=(44, 28, 28) if ch == "b" else (22, 40, 44),
                                outline=col, width=2)
            en_text(d, ch, (sx + 45, 384), 30, WHITE, anchor="mm", bold=True)
            cn_text(d, "括号 %d" % (i + 1), (sx + 45, 450), 13, DIMTEXT, anchor="mm")
        nb = bin(k).count("1")
        cn_text(d, "第 %d / 16 种：%s  →  b 有 %d 个" % (k + 1, bits_str(k), nb),
                (x0 + 256, 496), 17, GOLD, anchor="mm")
        d.line([(x0 + 20, 528), (x1 - 20, 528)], fill=GRID, width=1)
        # 5 个分组盒，按已枚举进度填充
        groups = [[] for _ in range(5)]
        for m in range(16):
            groups[bin(m).count("1")].append(m)
        for g in range(5):
            bx = x0 + 22 + g * 97
            done = sum(1 for m in range(k + 1) if bin(m).count("1") == g)
            cur = (g == nb)
            col = GOLD if cur else (GREEN if done == len(groups[g]) else GRID)
            d.rounded_rectangle((bx, 560, bx + 88, 904), radius=8,
                                fill=(40, 36, 24) if cur else (26, 29, 34),
                                outline=col, width=2 if cur else 1)
            cn_text(d, "k=%d" % g, (bx + 44, 584), 15, col, anchor="mm")
            en_text(d, str(len(groups[g])), (bx + 44, 632), 28, WHITE, anchor="mm", bold=True)
            for j, m in enumerate(groups[g]):
                on = m <= k
                ry = 682 + j * 38
                d.rounded_rectangle((bx + 8, ry - 14, bx + 80, ry + 14), radius=4,
                                    fill=(38, 42, 48) if on else (22, 24, 28),
                                    outline=col if on else GRID, width=1)
                en_text(d, bits_str(m), (bx + 44, ry), 12, WHITE if on else DIMTEXT, anchor="mm")
        d.line([(x0 + 20, 936), (x1 - 20, 936)], fill=GRID, width=1)
        cn_text(d, "按 b 的个数分成 5 组：1, 4, 6, 4, 1", (x0 + 28, 974), 18, WHITE, anchor="lm")
        cn_text(d, "k=2 的组里正好 6 种 → C(4,2)=6", (x0 + 28, 1020), 17, GOLD, anchor="lm")
        cn_text(d, "每组的项都是 a^(4-k) b^k，可以合并", (x0 + 28, 1066), 16, DIMTEXT, anchor="lm")
        return im

    if phase == "expand":
        # 5 根系数柱 1,4,6,4,1 + 顶部 6 个 k=2 选法令牌
        d.line([(x0 + 20, 340), (x1 - 20, 340)], fill=GRID, width=1)
        cn_text(d, "k=2 的 6 个选法（1 = 选 b）", (x0 + 28, 368), 16, GOLD, anchor="lm")
        for j, m in enumerate([0b0011, 0b0101, 0b0110, 0b1001, 0b1010, 0b1100]):
            tx = x0 + 28 + (j % 3) * 160
            ty = 396 + (j // 3) * 44
            d.rounded_rectangle((tx, ty, tx + 146, ty + 34), radius=5,
                                fill=(38, 34, 24), outline=GOLD, width=1)
            en_text(d, format(m, "04b"), (tx + 73, ty + 17), 15, WHITE, anchor="mm", bold=True)
        # 系数柱
        base_y = 900
        max_bar = 260
        cw, gap = 70, 22
        start_x = x0 + 40
        shown = min(5, int(prog * 5.6) + 1)
        for k in range(5):
            c = P.COEFF4[k]
            bh = int(max_bar * c / 6.0)
            bx = start_x + k * (cw + gap)
            on = k < shown
            col = [CYAN, GREEN, GOLD, GREEN, RED][k]
            grow = min(1.0, max(0.0, (prog * 5.6 - k))) if on else 0.0
            hh = int(bh * (0.35 + 0.65 * grow)) if on else 4
            d.rounded_rectangle((bx, base_y - hh, bx + cw, base_y), radius=5,
                                fill=(34, 40, 46) if on else (24, 26, 30),
                                outline=col if on else GRID, width=2 if on else 1)
            en_text(d, str(c), (bx + cw / 2, base_y - hh - 20), 22,
                    WHITE if on else DIMTEXT, anchor="mm", bold=True)
            paste_fit(im, formula_img("term%d" % k), (bx + cw / 2, base_y + 26),
                      84, 38, anchor="mt")
            cn_text(d, "C(4,%d)" % k, (bx + cw / 2, base_y + 76), 12, DIMTEXT, anchor="mt")
        d.line([(x0 + 20, 1018), (x1 - 20, 1018)], fill=GRID, width=1)
        cn_text(d, "系数 1, 4, 6, 4, 1 = 杨辉三角第 4 行", (x0 + 28, 1052), 17, WHITE, anchor="lm")
        cn_text(d, "代入 a=2, b=3：16+96+216+216+81 = 625", (x0 + 28, 1096), 16, CYAN, anchor="lm")
        return im

    if phase == "sym":
        # 对称镜像 + 行和条形图
        cn_text(d, "n=4 行左右镜像", (x0 + 28, 346), 17, CYAN, anchor="lm")
        coeff = P.PASCAL[4]
        for k in range(5):
            bx = x0 + 42 + k * 92
            col = GOLD if k == 2 else (CYAN if k < 2 else RED)
            d.rounded_rectangle((bx, 380, bx + 74, 444), radius=7,
                                fill=(26, 29, 34), outline=col, width=2)
            en_text(d, str(coeff[k]), (bx + 37, 412), 22, WHITE, anchor="mm", bold=True)
        for k in range(2):
            lx = x0 + 42 + k * 92 + 37
            rx = x0 + 42 + (4 - k) * 92 + 37
            d.line([(lx, 368), (rx, 368)], fill=GOLD, width=2)
            d.line([(lx, 362), (lx, 374)], fill=GOLD, width=2)
            d.line([(rx, 362), (rx, 374)], fill=GOLD, width=2)
        cn_text(d, "C(4,0)=C(4,4)  ·  C(4,1)=C(4,3)", (x0 + 28, 474), 15, DIMTEXT, anchor="lm")
        d.line([(x0 + 20, 510), (x1 - 20, 510)], fill=GRID, width=1)
        cn_text(d, "每行之和 = 2^n", (x0 + 28, 540), 17, GOLD, anchor="lm")
        base_y = 1010
        shown = min(6, int(prog * 6.7) + 1)
        for n in range(6):
            bx = x0 + 38 + n * 76
            h = int(280 * (2 ** n) / 32.0)
            on = n < shown
            d.rounded_rectangle((bx, base_y - h, bx + 54, base_y), radius=5,
                                fill=(26, 29, 34), outline=CYAN if on else GRID, width=2 if on else 1)
            if on:
                en_text(d, str(2 ** n), (bx + 27, base_y - h - 16), 15, WHITE, anchor="mm", bold=True)
            en_text(d, "2^%d" % n, (bx + 27, base_y + 22), 12, DIMTEXT, anchor="mt")
        d.line([(x0 + 20, 1074), (x1 - 20, 1074)], fill=GRID, width=1)
        cn_text(d, "1 + 4 + 6 + 4 + 1 = 16 = 2^4", (x0 + 28, 1108), 17, WHITE, anchor="lm")
        return im

    # identity：16 个子集按第 1 位奇偶配对抵消
    cn_text(d, "8 对子集：翻转第 1 位，一偶一奇", (x0 + 28, 346), 17, GOLD, anchor="lm")
    pairs_done = min(8, int(prog * 8.8))
    for r in range(8):
        row_y = 392 + r * 78
        even_s, odd_s = r << 1, (r << 1) | 1
        on = r < pairs_done
        col_l = CYAN if bin(even_s).count("1") % 2 == 0 else RED
        col_r = RED if col_l == CYAN else CYAN
        d.rounded_rectangle((x0 + 34, row_y, x0 + 200, row_y + 56), radius=6,
                            fill=(22, 38, 42) if col_l == CYAN else (44, 26, 26),
                            outline=col_l if on else GRID, width=2 if on else 1)
        d.rounded_rectangle((x0 + 286, row_y, x0 + 452, row_y + 56), radius=6,
                            fill=(22, 38, 42) if col_r == CYAN else (44, 26, 26),
                            outline=col_r if on else GRID, width=2 if on else 1)
        en_text(d, format(even_s, "04b"), (x0 + 117, row_y + 28), 17,
                WHITE if on else DIMTEXT, anchor="mm", bold=True)
        en_text(d, format(odd_s, "04b"), (x0 + 369, row_y + 28), 17,
                WHITE if on else DIMTEXT, anchor="mm", bold=True)
        d.line([(x0 + 208, row_y + 28), (x0 + 278, row_y + 28)],
               fill=GOLD if on else GRID, width=2 if on else 1)
        if on:
            en_text(d, "+1" if col_l == CYAN else "-1", (x0 + 229, row_y + 16), 12,
                    col_l, anchor="mm", bold=True)
            en_text(d, "-1" if col_l == CYAN else "+1", (x0 + 259, row_y + 42), 12,
                    col_r, anchor="mm", bold=True)
    d.line([(x0 + 20, 1030), (x1 - 20, 1030)], fill=GRID, width=1)
    cn_text(d, "每对贡献 (+1) + (-1) = 0", (x0 + 28, 1064), 18, WHITE, anchor="lm")
    cn_text(d, "共 8 对，故全部 16 项之和为 0", (x0 + 28, 1108), 16, DIMTEXT, anchor="lm")
    return im


# ---------------- 右栏：解析对照 ----------------
def right_panel(im, right_box, t, phase):
    x0, y0, x1, y1 = right_box
    start, end = phase_start_end(phase)
    prog = max(0.0, min(1.0, (t - start) / (end - start)))
    d = ImageDraw.Draw(im)
    panel_base(d, right_box, "② 解析：公式、证明与验算")
    fw = x1 - x0 - 48

    if phase == "intro":
        cn_text(d, "定理：展开系数由组合数给出", (x0 + 24, y0 + 146), 18, GOLD, anchor="lm")
        paste_fit(im, formula_img("chain1"), (x0 + 18, y0 + 188), fw + 12, 62)
        d.line([(x0 + 18, y0 + 274), (x1 - 18, y0 + 274)], fill=GRID, width=1)
        rows = [("n 个括号", "每个括号独立选 a 或 b，共 2^n 项", CYAN),
                ("选 k 个 b", "从 n 个括号中挑 k 个取 b，其余取 a", RED),
                ("合并同类项", "同类项共 C(n,k) 个，得 C(n,k) a^(n-k) b^k", GOLD)]
        for i, (h, sub, col) in enumerate(rows):
            ry = y0 + 300 + i * 106
            d.rounded_rectangle((x0 + 22, ry - 8, x1 - 22, ry + 78), radius=6,
                                fill=(26, 29, 34), outline=col, width=1)
            cn_text(d, h, (x0 + 36, ry + 18), 18, col, anchor="lm")
            cn_text(d, sub, (x0 + 36, ry + 54), 14, TEXT, anchor="lm")
        by = y0 + 636
        cn_text(d, "小例 n=3", (x0 + 26, by), 16, DIMTEXT, anchor="lm")
        paste_fit(im, formula_img("cube"), (x0 + 18, by + 34), fw + 12, 56)
        cn_text(d, "系数 1, 3, 3, 1 就是第 3 行", (x0 + 26, by + 116), 16, CYAN, anchor="lm")
        return

    if phase == "pascal":
        cn_text(d, "递推关系：杨辉三角的加法规则", (x0 + 24, y0 + 146), 18, GOLD, anchor="lm")
        paste_fit(im, formula_img("recur"), (x0 + 18, y0 + 188), fw + 12, 58)
        d.line([(x0 + 18, y0 + 272), (x1 - 18, y0 + 272)], fill=GRID, width=1)
        cn_text(d, "阶乘显式公式", (x0 + 24, y0 + 298), 17, CYAN, anchor="lm")
        paste_fit(im, formula_img("chain2"), (x0 + 18, y0 + 334), fw + 12, 56)
        d.line([(x0 + 18, y0 + 410), (x1 - 18, y0 + 410)], fill=GRID, width=1)
        cn_text(d, "代入验证 C(4,2)", (x0 + 24, y0 + 436), 17, GOLD, anchor="lm")
        paste_fit(im, formula_img("pascalproof"), (x0 + 18, y0 + 474), fw + 12, 54)
        rows = [("左边 3", "从 {1,2,3} 先选 1 个，再配上 4", CYAN),
                ("右边 3", "从 {1,2,3} 直接选 2 个，不含 4", RED),
                ("合计 6", "含 4 与不含 4 恰好穷尽全部选法", GREEN)]
        for i, (h, sub, col) in enumerate(rows):
            ry = y0 + 552 + i * 86
            d.rounded_rectangle((x0 + 22, ry - 6, x1 - 22, ry + 66), radius=6,
                                fill=(26, 29, 34), outline=col, width=1)
            cn_text(d, h, (x0 + 36, ry + 20), 16, col, anchor="lm")
            cn_text(d, sub, (x0 + 36, ry + 50), 13, TEXT, anchor="lm")
        cn_text(d, "行和递推：每次把上一行加两遍", (x0 + 26, y0 + 822), 16, DIMTEXT, anchor="lm")
        paste_fit(im, formula_img("rows"), (x0 + 18, y0 + 854), fw + 12, 52)
        return

    if phase == "slots":
        cn_text(d, "从 n 个位置中选 k 个取 b", (x0 + 24, y0 + 146), 18, GOLD, anchor="lm")
        paste_fit(im, formula_img("c42"), (x0 + 18, y0 + 188), fw + 12, 62)
        d.line([(x0 + 18, y0 + 276), (x1 - 18, y0 + 276)], fill=GRID, width=1)
        cn_text(d, "C(4,2)=6 的全部二元子集", (x0 + 24, y0 + 302), 17, CYAN, anchor="lm")
        shown = min(6, int(prog * 6.6) + 1)
        for i, sub in enumerate(P.SUBSETS[2]):
            ry = y0 + 338 + i * 56
            on = i < shown
            d.rounded_rectangle((x0 + 24, ry - 6, x1 - 24, ry + 44), radius=6,
                                fill=(26, 29, 34), outline=GOLD if on else GRID, width=1)
            en_text(d, "{" + ", ".join(map(str, sub)) + "}", (x0 + 42, ry + 19), 18,
                    WHITE if on else DIMTEXT, anchor="lm", bold=True)
            bits = "".join("b" if (j + 1) in sub else "a" for j in range(4))
            en_text(d, bits, (x1 - 42, ry + 19), 17,
                    GOLD if on else DIMTEXT, anchor="rm", bold=True)
        by = y0 + 696
        d.line([(x0 + 18, by - 12), (x1 - 18, by - 12)], fill=GRID, width=1)
        cn_text(d, "k 与对应项、选法数一览", (x0 + 24, by + 6), 16, TEXT, anchor="lm")
        for k in range(5):
            ry = by + 32 + k * 40
            d.rounded_rectangle((x0 + 24, ry, x1 - 24, ry + 34), radius=5,
                                fill=(26, 29, 34), outline=GRID, width=1)
            cn_text(d, "k=%d" % k, (x0 + 42, ry + 17), 15, CYAN, anchor="lm")
            cn_text(d, "取 %d 个 b" % k, (x0 + 136, ry + 17), 14, TEXT, anchor="lm")
            en_text(d, "C(4,%d) = %d" % (k, P.COEFF4[k]), (x1 - 40, ry + 17), 17,
                    GOLD if k == 2 else WHITE, anchor="rm", bold=True)
        return

    if phase == "expand":
        cn_text(d, "合并同类项：完整展开", (x0 + 24, y0 + 146), 18, GOLD, anchor="lm")
        paste_fit(im, formula_img("expand4"), (x0 + 12, y0 + 190), fw + 24, 62)
        d.line([(x0 + 18, y0 + 274), (x1 - 18, y0 + 274)], fill=GRID, width=1)
        cn_text(d, "逐项数值验算（a=2, b=3）", (x0 + 24, y0 + 300), 17, CYAN, anchor="lm")
        vals = [16, 96, 216, 216, 81]
        for k in range(5):
            ry = y0 + 340 + k * 62
            on = prog * 5.6 >= k + 0.4
            d.rounded_rectangle((x0 + 24, ry - 6, x1 - 24, ry + 44), radius=6,
                                fill=(26, 29, 34), outline=GOLD if on else GRID, width=1)
            paste_fit(im, formula_img("term%d" % k), (x0 + 44, ry + 19), 78, 34, anchor="lm")
            cn_text(d, "C(4,%d) = %d" % (k, P.COEFF4[k]), (x0 + 162, ry + 19), 15,
                    TEXT if on else DIMTEXT, anchor="lm")
            en_text(d, "= %d" % vals[k], (x1 - 40, ry + 19), 18,
                    WHITE if on else DIMTEXT, anchor="rm", bold=True)
        by = y0 + 668
        d.line([(x0 + 18, by - 10), (x1 - 18, by - 10)], fill=GRID, width=1)
        paste_fit(im, formula_img("numcheck"), (x0 + 12, by + 12), fw + 24, 56)
        badge(d, x0 + 26, by + 86, "总和 625", GREEN, w=180)
        cn_text(d, "与直接计算 (2+3)^4 完全相等", (x0 + 26, by + 146), 16, GREEN, anchor="lm")
        return

    if phase == "sym":
        cn_text(d, "对称性：取 b 与取 a 的角色互换", (x0 + 24, y0 + 146), 18, GOLD, anchor="lm")
        paste_fit(im, formula_img("sym"), (x0 + 18, y0 + 188), fw + 12, 48)
        cn_text(d, "由阶乘公式立即得证", (x0 + 24, y0 + 250), 15, DIMTEXT, anchor="lm")
        d.line([(x0 + 18, y0 + 284), (x1 - 18, y0 + 284)], fill=GRID, width=1)
        cn_text(d, "行和：令 a = b = 1", (x0 + 24, y0 + 310), 18, CYAN, anchor="lm")
        paste_fit(im, formula_img("sum"), (x0 + 18, y0 + 350), fw + 12, 48)
        d.line([(x0 + 18, y0 + 438), (x1 - 18, y0 + 438)], fill=GRID, width=1)
        cn_text(d, "n 元集合的子集总数", (x0 + 24, y0 + 464), 16, TEXT, anchor="lm")
        # 小表：n / 系数行 / 行和
        hd = [x0 + 40, x0 + 96, x0 + 370]
        for x, h in zip(hd, ["n", "C(n,k) 行", "行和"]):
            cn_text(d, h, (x, y0 + 506), 14, DIMTEXT, anchor="lm")
        d.line([(x0 + 24, y0 + 526), (x1 - 24, y0 + 526)], fill=GRID, width=1)
        for n in range(6):
            ry = y0 + 540 + n * 56
            on = prog * 6.6 >= n + 0.4
            d.rounded_rectangle((x0 + 24, ry - 4, x1 - 24, ry + 42), radius=5,
                                fill=(26, 29, 34), outline=GRID, width=1)
            en_text(d, str(n), (hd[0], ry + 19), 16, CYAN, anchor="lm", bold=True)
            en_text(d, " ".join(map(str, P.PASCAL[n])), (hd[1], ry + 19), 14,
                    WHITE if on else DIMTEXT, anchor="lm")
            en_text(d, str(2 ** n), (hd[2], ry + 19), 17,
                    GOLD if on else DIMTEXT, anchor="lm", bold=True)
        cn_text(d, "C(5,2)=C(5,3)=10 体现镜像对称", (x0 + 26, y0 + 886), 16, DIMTEXT, anchor="lm")
        return

    # identity
    cn_text(d, "交错和：令 a = 1, b = -1", (x0 + 24, y0 + 146), 18, GOLD, anchor="lm")
    paste_fit(im, formula_img("alt"), (x0 + 12, y0 + 188), fw + 24, 48)
    d.line([(x0 + 18, y0 + 262), (x1 - 18, y0 + 262)], fill=GRID, width=1)
    cn_text(d, "以 n=4 为例，正负交替", (x0 + 24, y0 + 288), 17, CYAN, anchor="lm")
    signs = [1, -4, 6, -4, 1]
    bx0 = x0 + 30
    for k, v in enumerate(signs):
        bx = bx0 + k * 88
        col = CYAN if v > 0 else RED
        d.rounded_rectangle((bx, y0 + 326, bx + 74, y0 + 390), radius=6,
                            fill=(22, 38, 42) if v > 0 else (44, 26, 26),
                            outline=col, width=2)
        en_text(d, ("+" if v > 0 else "") + str(v), (bx + 37, y0 + 358), 19,
                WHITE, anchor="mm", bold=True)
    paste_fit(im, formula_img("alt4"), (x0 + 18, y0 + 410), fw + 12, 44)
    d.line([(x0 + 18, y0 + 478), (x1 - 18, y0 + 478)], fill=GRID, width=1)
    cn_text(d, "二项式定理的三个常用代入", (x0 + 24, y0 + 504), 17, GOLD, anchor="lm")
    subs = [("a=1, b=1", "gen1", "子集总数 2^n", CYAN),
            ("a=1, b=-1", "gen2", "偶子集数 = 奇子集数", RED),
            ("a=1, b=x", "gen3", "生成函数展开", GREEN)]
    for i, (lab, key, note, col) in enumerate(subs):
        ry = y0 + 542 + i * 112
        d.rounded_rectangle((x0 + 22, ry - 6, x1 - 22, ry + 98), radius=6,
                            fill=(26, 29, 34), outline=col, width=1)
        cn_text(d, lab, (x0 + 36, ry + 16), 15, col, anchor="lm")
        paste_fit(im, formula_img(key), (x0 + 36, ry + 36), fw - 28, 40)
        cn_text(d, note, (x0 + 36, ry + 82), 13, DIMTEXT, anchor="lm")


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
    paste_fit(im, formula_img("chain1"), (24, fy + 2), 430, 44)
    d.line([(462, fy + 6), (462, fy + 52)], fill=GRID, width=1)
    paste_fit(im, formula_img("chain2"), (478, fy + 2), 240, 44)
    d.line([(726, fy + 6), (726, fy + 52)], fill=GRID, width=1)
    paste_fit(im, formula_img("chain3"), (742, fy + 2), 316, 44)
    d.line([(20, fy + 60), (W - 20, fy + 60)], fill=GRID, width=1)
    cn_text(d, "固定公式链 · 只动路径 / 三角 / 槽位 / 系数柱 / 配对",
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
    en_text(d, "TWO CHOICES   <->   PASCAL TRIANGLE   <->   SUBSET PAIRING",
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
    out = os.path.join(HERE, "bt_silent.mp4")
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
