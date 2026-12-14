# -*- coding: utf-8 -*-
"""每日数学动画 · 组合离散 · 鸽巢原理（离散图示主导版 · 风格 B 暗底质感）

1080x1350 / 30fps / 22s。纯 numpy + PIL 逐帧，无 Manim、无 LaTeX。
主体是「鸽子飞入鸽巢」离散图示：鸽笼盒子 + 飞入轨迹 + 笼内堆叠小球，
经典 n+1 进 n -> 必有一巢至少 2；推广 N 件进 k 盒 -> 必有一盒至少 ceil(N/k)。
保留 B 风格暗底 #131211、青/红边缘、琥珀临界线、极简排版与缓慢平滑运动，
但画面主体是离散几何图示而非连续曲面（离散主题对风格 B 的豁免）。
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
PANEL = (23, 25, 28)
TEXT = (236, 232, 220)
DIM = (126, 132, 141)
GRID = (104, 110, 114)
CYAN = (74, 214, 200)
RED = (232, 104, 88)
AMBER = (222, 150, 96)
GOLD = (240, 210, 150)
DOVE = (224, 236, 232)

FONT_CN = "C:/Windows/Fonts/msyh.ttc"
_MPL_TTF = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

CN_FONT = {}
EN_FONT = {}
DOVE_SPRITE = None


def fonts():
    if not CN_FONT:
        for px in (52, 46, 26, 25, 23, 21, 19, 17, 15):
            CN_FONT[px] = ImageFont.truetype(FONT_CN, px)
        for px in (21, 19, 17, 15, 14, 12):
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


def math_png(expr: str, path: str, fontsize: int = 30) -> Image.Image:
    fig = Figure(figsize=(0.01, 0.01), dpi=360)
    fig.patch.set_alpha(0.0)
    fig.text(0.0, 0.0, expr, fontsize=fontsize, color="#ffffff",
             ha="left", va="bottom")
    fig.savefig(path, dpi=360, transparent=True, bbox_inches="tight", pad_inches=0.02)
    return Image.open(path).convert("RGBA")


# 公式紧凑化：去掉长串英文单词，用纯符号 + 数字，宽高比压到约 8:1，
# 行高放大到 46px 后字号足够大且清晰；中文释义改由左侧标签给出。
FORMULA_TEX = {
    "f1": r"$n+1>n\ \Longrightarrow\ \exists\,x_i\geq 2$",
    "f2": r"$\bar{x}=N/k\ \Longrightarrow\ \exists\,x_i\geq\bar{x}$",
    "f3": r"$N>k(m-1)\ \Longrightarrow\ \exists\,x_i\geq m$",
    "f4": r"$m=\left\lceil N/k\right\rceil=\left\lfloor(N-1)/k\right\rfloor+1$",
    "f5": r"$N=10,\ k=3:\ \left\lceil 10/3\right\rceil=4$",
}
# 左侧中文标签：微软雅黑无 ⌈⌉⇒ 等字形，故只用中文与 ASCII 括号/符号。
FORMULA_LABELS = {
    "f1": "经典情形 · n+1 进 n 巢",
    "f2": "平均负载 · 必有一巢达标",
    "f3": "推广形式 · N > k(m-1)",
    "f4": "保证下限 · 向上取整",
    "f5": "具体算例 · 10 进 3 巢",
}
FORMULAS = {}


def ensure_formulas():
    # 每次重新生成，确保公式定义变更即时生效（5 张小图开销可忽略）。
    for key, tex in FORMULA_TEX.items():
        path = os.path.join(FORM, key + ".png")
        FORMULAS[key] = math_png(tex, path, fontsize=30)


def paste_formula(img: Image.Image, key: str, cx: float, top: float,
                  height: float, alpha: int = 255, maxw: int = 980):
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
     "推广：N 件进 k 盒，若 N 大于 k 乘 m-1，必有一盒至少 m 件",
     "GENERALIZED: IF N > K(M-1), SOME BOX HOLDS AT LEAST M"),
    ("bins", 13.0, 17.5,
     "最均匀的放法也要堆到 ceil(N/k)：10 只进 3 巢 = 4,3,3",
     "EVEN THE BALANCED PACKING REACHES CEIL(N/K): 10 INTO 3 = 4,3,3"),
    ("final", 17.5, DURATION,
     "推广：N 件物品放进 k 个盒子，必有一盒至少 ceil(N/k) 件",
     "GENERALIZED: N ITEMS INTO K BOXES, SOME BOX HOLDS AT LEAST CEIL(N/K)"),
]


def phase_at(t):
    # PHASES 元组: (name, start, end, cap, sub) —— 必须按结束时间 end=p[2] 判定，
    # 用 p[1](start) 会导致每个阶段整体提前一档。
    for p in PHASES:
        if t < p[2]:
            return p
    return PHASES[-1]


# 中段阶段焦点标题：填满「分隔线 y=176」到「鸽巢顶 y=388」的空白。
# 微软雅黑缺 ⌈⌉⇒ 等字形，中文标题里一律改用 ASCII ceil()/>=。
MID_TITLE = {
    "intro":   ("必有一巢至少 2 只", "N+1 PIGEONS, N HOLES  ->  SOME HOLE >= 2"),
    "average": ("必有一巢不低于平均值", "SOME HOLE REACHES THE AVERAGE N/K"),
    "contour": ("若 N > k(m-1)，必有一盒至少 m 件", "IF N > K(M-1), SOME BOX HOLDS >= M"),
    "bins":    ("最均匀的放法：4, 3, 3", "BALANCED PACKING: CEIL(10/3) = 4"),
    "final":   ("必有一盒至少 ceil(N/k) 件", "SOME BOX HOLDS AT LEAST CEIL(N/K)"),
}


# 每个阶段的离散场景：(盒数 k, 堆叠分布 dist)，dist 之和 = 物品数
PHASE_STATE = {
    "intro":    (4, [2, 1, 1, 1]),   # 5 只进 4 巢 -> 经典 n+1 进 n
    "average":  (3, [2, 2, 2]),      # 6 只进 3 巢 -> 平均 2
    "contour":  (3, [4, 3, 3]),      # 10 只进 3 巢 -> m=4 临界
    "bins":     (3, [4, 3, 3]),      # 最均匀 4,3,3
    "final":    (3, [4, 3, 3]),      # 推广 ceil(10/3)=4
}

# 保留旧接口（precheck/外部可能引用）
KMIN, KMAX = 1.0, 12.0
NMIN, NMAX = 1.0, 24.0
LEVELS = (1.0, 2.0, 3.0, 4.0, 5.0, 7.0, 10.0, 14.0)


def guarantee(k, N):
    return int(math.ceil(N / k - 1e-9))


def balanced(k, N):
    k = int(round(k)); N = int(round(N))
    q, r = divmod(N, k)
    return [q + 1] * r + [q] * (k - r)


def marker_at(t):
    """兼容旧接口：返回当前阶段 (k, N)。"""
    k, dist = PHASE_STATE[phase_at(t)[0]]
    return float(k), float(sum(dist))


def dove_sprite(size=40):
    """简洁侧面鸽子图标（RGBA，缓存），朝右，飞行时旋转。"""
    global DOVE_SPRITE
    if DOVE_SPRITE is not None:
        return DOVE_SPRITE
    pad = 10
    im = Image.new("RGBA", (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2 + pad
    body = (*DOVE, 255)
    wing = (int(DOVE[0] * 0.80), int(DOVE[1] * 0.84), int(DOVE[2] * 0.86), 255)
    d.ellipse((c - size * 0.40, c - size * 0.16, c + size * 0.28, c + size * 0.22), fill=body)
    d.ellipse((c + size * 0.20, c - size * 0.32, c + size * 0.46, c - size * 0.04), fill=body)
    d.polygon([(c + size * 0.45, c - size * 0.20),
               (c + size * 0.62, c - size * 0.14),
               (c + size * 0.45, c - size * 0.08)], fill=(240, 188, 116, 255))
    d.polygon([(c - size * 0.38, c - size * 0.02),
               (c - size * 0.60, c - size * 0.22),
               (c - size * 0.54, c + size * 0.06)], fill=body)
    d.ellipse((c - size * 0.14, c - size * 0.14, c + size * 0.18, c + size * 0.10), fill=wing)
    d.ellipse((c + size * 0.34, c - size * 0.25, c + size * 0.39, c - size * 0.20),
              fill=(26, 30, 34, 255))
    DOVE_SPRITE = im
    return im


def cage_geometry(k):
    """返回 k 个鸽巢的 (x0, x1, top, bottom) 列表。主视觉区上移填满中段空白。"""
    if k <= 3:
        w, gap = 208, 70
    elif k == 4:
        w, gap = 174, 48
    else:
        w, gap = 122, 28
    total = k * w + (k - 1) * gap
    x_start = (W - total) / 2.0
    top, bottom = 388.0, 772.0
    return [(x_start + i * (w + gap), x_start + i * (w + gap) + w, top, bottom)
            for i in range(k)]


def build_dove_order(dist):
    """按轮次展开每只鸽子：(box_idx, layer, order)。轮次保证逐个填满到最满盒。"""
    out = []
    order = 0
    maxc = max(dist)
    for layer in range(maxc):
        for box_i, cnt in enumerate(dist):
            if cnt > layer:
                out.append((box_i, layer, order))
                order += 1
    return out


FLY_SY = 300.0     # 飞入起点 y（中段标题下方、鸽巢上方的空隙）
FLY_ARC = 56.0     # 抛物线拱高


def fly_position(t_local, order, box_center_x, bottom, layer, n_total):
    """抛物线飞入：起点分散在上方，终点是盒内堆叠位置。返回 (x, y, p)。"""
    stagger = min(0.42, 2.6 / max(1, n_total - 1))
    start = 0.30 + order * stagger
    fly_dur = 0.70
    p = smooth((t_local - start) / fly_dur)
    sx = 540.0 + (((order * 137) % 7) - 3) * 86.0
    ex = box_center_x
    ey = bottom - 26.0 - layer * 52.0
    x = sx + (ex - sx) * p
    y = FLY_SY + (ey - FLY_SY) * p - FLY_ARC * math.sin(math.pi * p)
    return x, y, p


def paste_dove(img, cx, cy, angle_deg, scale, alpha):
    sprite = dove_sprite()
    rot = sprite.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    rot = rot.resize((max(1, int(rot.width * scale)), max(1, int(rot.height * scale))),
                     Image.Resampling.LANCZOS)
    if alpha < 255:
        rot = rot.copy()
        rot.putalpha(rot.getchannel("A").point(lambda v: v * alpha // 255))
    img.alpha_composite(rot, (int(cx - rot.width / 2), int(cy - rot.height / 2)))


def draw_cages(img, t, alpha, hot_box=None, threshold=None):
    """画鸽巢盒子 + 飞入中的鸽子 + 已落定的堆叠球。"""
    d = ImageDraw.Draw(img, "RGBA")
    name = phase_at(t)[0]
    k, dist = PHASE_STATE[name]
    t_local = t - phase_at(t)[1]
    if name == "final":
        # 推广总结：直接呈现已堆好的 4,3,3，不再重播飞入，给结论留足镜头
        t_local = 6.0
    cages = cage_geometry(k)
    doves = build_dove_order(dist)
    n_total = len(doves)

    # 阶段开头鸽巢淡入
    app = smooth(t_local / 0.35) * alpha / 255.0

    # 盒内已落定数量
    landed = [0] * k
    flying = []
    for box_i, layer, order in doves:
        x0, x1, top, bottom = cages[box_i]
        x, y, p = fly_position(t_local, order, (x0 + x1) / 2.0, bottom, layer, n_total)
        if p >= 0.995:
            landed[box_i] += 1
        elif p > 0.0:
            flying.append((box_i, layer, order, x, y, p))

    for i, (x0, x1, top, bottom) in enumerate(cages):
        hot = (hot_box == i)
        edge = (*RED, int(235 * app)) if hot else (*GRID, int(165 * app))
        d.rounded_rectangle((x0, top, x1, bottom), radius=9,
                            fill=(*PANEL, int(238 * app)), outline=edge, width=3 if hot else 2)
        # 顶部开口虚线
        seg = 9
        xx = x0 + 8
        while xx < x1 - 8:
            d.line([(xx, top + 4), (min(xx + seg, x1 - 8), top + 4)],
                   fill=(*CYAN, int(90 * app)), width=1)
            xx += seg * 2
        # 盒号
        cn(d, ((x0 + x1) / 2.0, bottom + 30), "巢 %d" % (i + 1), 19,
           RED if hot else DIM)
        # 已落定的鸽子（堆叠小球）
        for layer in range(landed[i]):
            cy = bottom - 26.0 - layer * 52.0
            col = RED if hot else CYAN
            r = 15
            d.ellipse(((x0 + x1) / 2.0 - r, cy - r, (x0 + x1) / 2.0 + r, cy + r),
                      fill=(*col, int(230 * app)))
            d.ellipse(((x0 + x1) / 2.0 - r + 3, cy - r + 3,
                       (x0 + x1) / 2.0 + r - 3, cy + r - 3),
                      outline=(*BG, int(90 * app)), width=1)
        # 盒内计数（右上角）
        if landed[i] > 0:
            cn(d, (x1 - 22, top + 22), str(landed[i]), 21, RED if hot else GOLD)

    # 飞入中的鸽子
    for box_i, layer, order, x, y, p in flying:
        ang = -46.0 + 92.0 * p  # 俯冲 -> 拉平
        sc = 0.62 + 0.06 * math.sin(math.pi * p)
        # 轨迹拖尾
        for q in range(4):
            tq = max(0.0, p - 0.06 * (q + 1))
            sx = 540.0 + (((order * 137) % 7) - 3) * 86.0
            ex = (cages[box_i][0] + cages[box_i][1]) / 2.0
            tx = sx + (ex - sx) * tq
            ty = FLY_SY + ((cages[box_i][3] - 26.0 - layer * 52.0) - FLY_SY) * tq \
                 - FLY_ARC * math.sin(math.pi * tq)
            tr = 3 - 0.45 * q   # 递减但始终 > 0，避免半径归零触发 PIL 报错
            d.ellipse((tx - tr, ty - tr, tx + tr, ty + tr),
                      fill=(*AMBER, int((34 - q * 7) * app)))
        paste_dove(img, x, y, ang, sc, int(255 * app))

    # 琥珀临界线：threshold 阶段标出 m
    if threshold is not None:
        x0, x1, top, bottom = cages[0]
        ly = bottom - 26.0 - (threshold - 1) * 52.0 - 15.0
        d.line([(x0 - 30, ly), (cages[-1][1] + 30, ly)],
               fill=(*AMBER, int(150 * app)), width=1)
        en(d, (cages[-1][1] + 40, ly), "m=%d" % threshold, 14, AMBER, anchor="lm")


def draw_box_balls(img, t, alpha):
    """bins 阶段：盒子-球柱状图特写，直观显示 4,3,3 与 ceil。"""
    d = ImageDraw.Draw(img, "RGBA")
    k, dist = PHASE_STATE["bins"]
    t_local = t - PHASES[3][1]
    app = smooth(t_local / 0.4) * alpha / 255.0
    mx = max(dist)
    w, gap = 232, 84
    total = k * w + (k - 1) * gap
    xs = (W - total) / 2.0
    bottom = 772.0
    ball_r, step = 28, 74
    top = bottom - (mx + 1) * step

    for i, cnt in enumerate(dist):
        x0 = xs + i * (w + gap)
        x1 = x0 + w
        hot = (cnt == mx)
        edge = (*RED, int(240 * app)) if hot else (*GRID, int(170 * app))
        d.rounded_rectangle((x0, top, x1, bottom), radius=10,
                            fill=(*PANEL, int(240 * app)), outline=edge, width=3 if hot else 2)
        for layer in range(cnt):
            cy = bottom - 34.0 - layer * step
            col = RED if hot else CYAN
            d.ellipse(((x0 + x1) / 2.0 - ball_r, cy - ball_r,
                       (x0 + x1) / 2.0 + ball_r, cy + ball_r),
                      fill=(*col, int(232 * app)))
            d.ellipse(((x0 + x1) / 2.0 - ball_r + 5, cy - ball_r + 5,
                       (x0 + x1) / 2.0 + ball_r - 5, cy + ball_r - 5),
                      outline=(*BG, int(95 * app)), width=1)
        cn(d, ((x0 + x1) / 2.0, bottom + 28), "巢 %d" % (i + 1), 19, RED if hot else DIM)
        cn(d, (x1 - 26, top + 26), str(cnt), 26, RED if hot else GOLD)
        if hot:
            d.line([(x0 - 4, top - 5), (x1 + 4, top - 5)],
                   fill=(*RED, int(220 * app)), width=3)


def hot_level_at(t):
    """兼容旧接口：contour 阶段返回阈值 m。"""
    name = phase_at(t)[0]
    if name == "contour":
        return max(PHASE_STATE[name][1])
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

    main_a = int(255 * rise(t, 0.15, 1.2))
    if name == "bins":
        draw_box_balls(img, t, main_a)
    else:
        hot_box = int(np.argmax(PHASE_STATE[name][1])) if name in ("intro", "contour", "final") else None
        if name == "average":
            hot_box = None
        draw_cages(img, t, main_a, hot_box=hot_box,
                   threshold=max(PHASE_STATE[name][1]) if name == "contour" else None)

    # 双语标题（整体淡入后常亮，无打字机竖线）
    ta = rise(t, 0.0, 0.7)
    d.text((540, 74), "鸽巢原理", font=CN_FONT[52],
           fill=(*TEXT, int(255 * ta)), anchor="mm")
    d.text((540, 132), "P I G E O N H O L E   P R I N C I P L E", font=EN_FONT[19],
           fill=(*CYAN, int(255 * ta)), anchor="mm")
    d.text((968, 76), "AIMaker-Lab", font=EN_FONT[17],
           fill=(*GRID, int(255 * ta)), anchor="rm")
    d.line([(70, 166), (1010, 166)], fill=(*GRID, int(120 * ta)), width=1)

    # 中段阶段焦点标题：填满 166 -> 鸽巢顶 388 的空间，消除上方空白
    ma = rise(t, t0, 0.5)
    mcn, men = MID_TITLE[name]
    cn(d, (540, 214), mcn, 25, GOLD)
    en(d, (540, 252), men, 15, DIM)

    # 固定公式链：左侧中文标签 + 大号公式，行高放大、间距拉开
    fy = [942, 1002, 1062, 1122, 1182]
    hot = hot_formula(name)
    for row, key in enumerate(("f1", "f2", "f3", "f4", "f5")):
        on = (key == hot)
        yc = fy[row]
        d.rounded_rectangle((52, yc - 4, W - 52, yc + 46), radius=6,
                            fill=(28, 30, 34, 224 if on else 120),
                            outline=(*CYAN, 150) if on else (*GRID, 45), width=2 if on else 1)
        # 左侧中文标签
        cn(d, (78, yc + 21), FORMULA_LABELS[key], 19, CYAN if on else DIM, anchor="lm")
        # 右侧大公式：高度 40px（原 26px），充足留白
        paste_formula(img, key, 700, yc + 3, 40, alpha=255 if on else 190, maxw=620)

    # 底部讲述
    d.rectangle((0, 1246, W, H), fill=(21, 22, 25, 255))
    d.line([(0, 1246), (W, 1246)], fill=(*GRID, 150), width=1)
    d.rectangle((60, 1260, W - 60, 1262), fill=(*GRID, 180))
    d.rectangle((60, 1260, 60 + int((W - 120) * idx / max(1, NFRAMES - 1)), 1262),
                fill=(*CYAN, 230))
    cn(d, (W // 2, 1294), cap, 23, TEXT)
    en(d, (W // 2, 1332), sub, 14, DIM)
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
