#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""火箭发射动力学 / Rocket Ascent · Variable Mass —— 风格 A 复刻。

参考片信息架构：恒定推力 F=7.60 MN，m0=550 t，mdot=2.50 t/s，
起飞后燃料不断消耗 → mg 减小 → 合力 F-mg 增大 → 加速度持续上翘。
T+160s 熄火时 m=150 t、a=40.9 m/s²（起飞 10 倍）、v=2380 m/s。

版式（AIMaker-Lab 风格 A）：暗底 #101113、双语标题常亮、固定公式链
全程不动只高亮当前行；主画布四区块 = 火箭剖面（液位下降 + 恒定火焰）
+ 发动机舱特写 + 力图（F 恒定 / mg 缩短 / resultant 增长）+ a–t 曲线游标。

1080x1350 / 30fps / 22.0s。中文用 msyh.ttc 预渲染，公式为 mathtext PNG。

运行：python precheck.py → manim -pql preview_scene.py RocketPreview
      python check_frames.py → manim -pqh rocket_scene.py Rocket
      python add_bgm.py
"""
from __future__ import annotations

import math
import numbers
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
config.background_color = "#101113"
config.frame_rate = 30

DURATION = 22.0

C_TEXT = (236, 232, 220)
C_FORMULA = (236, 232, 220)
C_GRID = (138, 144, 150)   # 提亮灰色小字，暗底对比度更高
C_GRID_DIM = (66, 70, 74)
C_CYAN = (74, 214, 200)
C_RED = (232, 96, 82)
C_BLUE = (96, 152, 226)
C_AMBER = (228, 166, 74)
M_TEXT = "#ECE8DC"
M_CYAN = "#4AD6C8"
M_RED = "#E86052"
M_BLUE = "#6098E2"
M_AMBER = "#E4A64A"

_SERIF = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSerif.ttf")
_SANS = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf")

_MATH_CACHE: dict[tuple, Image.Image] = {}


def _math_img(expr: str, size: int, color) -> Image.Image:
    if isinstance(color, str):
        color = tuple(int(c) for c in ManimColor(color).to_rgb() * 255)
    key = (expr, size, color)
    if key in _MATH_CACHE:
        return _MATH_CACHE[key]
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig = Figure(figsize=(16.0, 2.4), dpi=300)
    fig.patch.set_alpha(0.0)
    canvas = FigureCanvasAgg(fig)
    fig.text(0.01, 0.5, expr, fontsize=size,
             color="#%02x%02x%02x" % color, ha="left", va="center")
    canvas.draw()
    arr = np.asarray(canvas.buffer_rgba()).copy()
    im = Image.fromarray(arr, mode="RGBA")
    bbox = im.getchannel("A").getbbox()
    im = im.crop(bbox) if bbox else Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    _MATH_CACHE[key] = im
    return im


def mi(expr: str, name: str, color=C_FORMULA, height=0.30, size=27,
       max_width=7.2) -> ImageMobject:
    path = FORMULA_DIR / f"rk_{name}.png"
    if not path.exists():
        _math_img(expr, size, color).save(path)
    m = ImageMobject(str(path))
    if m.height > 0:
        m.scale(height / m.height)
    if max_width and m.width > max_width:
        m.scale(max_width / m.width)
    return m


def text_img(text: str, px: int, color=C_TEXT, height=0.3) -> ImageMobject:
    img = Image.new("RGBA", (2000, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((20, 20), text, font=ImageFont.truetype(_SERIF, px), fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


def cn_text(text: str, px: int, color=C_TEXT, height=0.3) -> ImageMobject:
    img = Image.new("RGBA", (2400, 240), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((20, 16), text, font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", px),
           fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


class PixelNumber(ImageMobject):
    _FONT = _SANS

    def __init__(self, value=0.0, places: int = 3, color=M_TEXT, px: int = 40,
                 nchars: int | None = None, **kwargs):
        self.places = places
        self.value = value
        self._color = tuple(int(c) for c in ManimColor(color).to_rgb() * 255) \
            if not isinstance(color, tuple) else color
        self._font = ImageFont.truetype(self._FONT, px)
        n = nchars if nchars is not None else (1 + 1 + places + (1 if places else 0))
        self._cw, self._ch = int(px * (n * 0.62 + 0.4)), int(px * 1.6)
        super().__init__(np.zeros((self._ch, self._cw, 4), dtype=np.uint8), **kwargs)
        self.set_value(value)

    def set_value(self, value):
        self.value = value
        txt = value if isinstance(value, str) else f"{value:.{self.places}f}"
        img = Image.new("RGBA", (self._cw, self._ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        box = d.textbbox((0, 0), txt, font=self._font)
        tw, th = box[2] - box[0], box[3] - box[1]
        d.text(((self._cw - tw) / 2 - box[0], (self._ch - th) / 2 - box[1]),
               txt, font=self._font, fill=(*self._color, 255))
        self.pixel_array[:] = np.asarray(img)


# ---------------------------------------------------------------------------
# 物理模型（与 precheck.py 完全一致）
# ---------------------------------------------------------------------------
F_THRUST = 7.60e6       # N
M0 = 550e3              # kg
MDOT = 2.50e3           # kg/s
G_ACC = 9.81            # m/s^2
V_EXIT = F_THRUST / MDOT   # 3040 m/s
T_CUT = 160.0           # s
M_DRY = M0 - MDOT * T_CUT   # 150 t


def mass_t(t):
    return (M0 - MDOT * t) / 1000.0


def weight_mn(t):
    return (M0 - MDOT * t) * G_ACC / 1e6


def accel(t):
    return F_THRUST / (M0 - MDOT * t) - G_ACC


def speed(t):
    return V_EXIT * math.log(M0 / (M0 - MDOT * t)) - G_ACC * t


def fuel_frac(t):
    """剩余推进剂占满载比例 1→0。"""
    return (M0 - MDOT * t - M_DRY) / (M0 - M_DRY)


# ---------------------------------------------------------------------------
# 画布：逻辑坐标 1000x680，物理位图 2000x1360（2x 超采样）
#       → 显示高 5.3 / 宽 7.79 不变，文字与线条细节翻倍、边缘更锐利
# ---------------------------------------------------------------------------
SS = 2
RES_W, RES_H = 1000 * SS, 680 * SS
BG_RGB = (16, 17, 19)
PIX_FONT = ImageFont.truetype(_SANS, 15 * SS)
PIX_FONT_S = ImageFont.truetype(_SANS, 13 * SS)
PIX_FONT_B = ImageFont.truetype(_SANS, 18 * SS)


class ScaledDraw:
    """把逻辑坐标/线宽/半径统一放大 SS 倍后交给 PIL 绘制（超采样）。

    draw_* 内所有坐标仍按 1000x680 逻辑空间书写；字体已在外部按 SS 倍
    加载，故此处只缩放几何量与文字锚点，即可整体对齐到高分辨率位图。
    """

    def __init__(self, img, s, mode="RGBA"):
        self.d = ImageDraw.Draw(img, mode)
        self.s = s

    @staticmethod
    def _sc(obj, s):
        if isinstance(obj, numbers.Number):
            return obj * s
        if isinstance(obj, (list, tuple)):
            if all(isinstance(v, numbers.Number) for v in obj):
                return type(obj)(v * s for v in obj)      # (x,y) 或 [x0,y0,x1,y1]
            return [type(p)(v * s for v in p) for p in obj]  # [(x,y), ...]
        return obj

    def _w(self, w):
        return max(1, int(round(w * self.s)))

    def line(self, xy, fill=None, width=1, **kw):
        return self.d.line(self._sc(xy, self.s), fill=fill,
                           width=self._w(width), **kw)

    def polygon(self, xy, fill=None, outline=None, width=1):
        return self.d.polygon(self._sc(xy, self.s), fill=fill,
                              outline=outline, width=self._w(width))

    def rectangle(self, box, fill=None, outline=None, width=1):
        return self.d.rectangle(self._sc(box, self.s), fill=fill,
                                outline=outline, width=self._w(width))

    def ellipse(self, box, fill=None, outline=None, width=1):
        return self.d.ellipse(self._sc(box, self.s), fill=fill,
                              outline=outline, width=self._w(width))

    def arc(self, box, start, end, fill=None, width=1):
        return self.d.arc(self._sc(box, self.s), start, end, fill=fill,
                          width=self._w(width))

    def pieslice(self, box, start, end, fill=None, outline=None, width=1):
        return self.d.pieslice(self._sc(box, self.s), start, end, fill=fill,
                               outline=outline, width=self._w(width))

    def rounded_rectangle(self, box, radius=0, fill=None, outline=None, width=1):
        return self.d.rounded_rectangle(self._sc(box, self.s),
                                        radius=radius * self.s, fill=fill,
                                        outline=outline, width=self._w(width))

    def text(self, xy, text, fill=None, font=None, **kw):
        return self.d.text(self._sc(xy, self.s), text, fill=fill,
                           font=font, **kw)


PHASES = [
    ("intro",   0.00,  2.00),
    ("liftoff", 2.00,  5.50),
    ("burn",    5.50, 12.00),
    ("surge",  12.00, 17.50),
    ("cutoff", 17.50, DURATION),
]

NARR = [
    ("intro",   "推力全程恒定 7.60 MN，火箭却越飞越轻——加速度会一直涨吗？", C_TEXT),
    ("liftoff", "起飞 550 t：重力 5.40 MN 吃掉大半推力，净加速度只有 4.0", C_CYAN),
    ("burn",    "每秒烧掉 2.50 t，mg 越来越短，合力 F - mg 被越拉越长", C_RED),
    ("surge",   "a = F/m - g 是质量的倒数，曲线在末段陡然抬头", C_AMBER),
    ("cutoff",  "T+160 s 熄火：m = 150 t，a = 40.9，是起飞时的 10 倍", C_TEXT),
]


def phase_info(t: float):
    for name, t0, t1 in PHASES:
        if t < t1:
            return name, (0.0 if name == "intro"
                          else float(np.clip((t - t0) / (t1 - t0), 0.0, 1.0)))
    return "cutoff", 1.0


def T_of(t: float) -> float:
    """燃烧时间线性推进（约 10.3 倍速），熄火后定格。"""
    if t < 2.0:
        return 0.0
    if t < 17.5:
        return T_CUT * (t - 2.0) / 15.5
    return T_CUT


def smooth(x: float) -> float:
    x = float(np.clip(x, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


def arrow(d, x, y0, y1, color, width=4, head=13):
    """竖直箭头：(x,y0) → (x,y1)，y 向下为正。"""
    d.line([(x, y0), (x, y1)], fill=(*color, 255), width=width)
    s = 1 if y1 > y0 else -1
    d.polygon([(x, y1), (x - head * 0.55, y1 - s * head),
               (x + head * 0.55, y1 - s * head)], fill=(*color, 255))


def draw_rocket(img, t):
    """左上：火箭剖面 + 燃料液位 + 恒定推力火焰 + 英文标注。"""
    d = ScaledDraw(img, SS)
    cx = 158
    # 外壳
    d.polygon([(cx, 22), (cx - 44, 92), (cx + 44, 92)],
              fill=(*C_GRID, 255), outline=(*C_TEXT, 210), width=2)
    d.rectangle([cx - 44, 92, cx + 44, 292],
                fill=(38, 40, 44, 255), outline=(*C_TEXT, 210), width=2)
    # 级间段
    d.line([(cx - 44, 132), (cx + 44, 132)], fill=(*C_GRID, 255), width=2)
    d.line([(cx - 44, 196), (cx + 44, 196)], fill=(*C_GRID, 255), width=2)

    # 燃料区 y 100~270（液氧上 / 煤油下），液面随剩余推进剂下降
    # 注意：物理函数需燃烧时间 T_of(t)，不是视频时间 t
    TOP, BOT = 100.0, 270.0
    frac = float(np.clip(fuel_frac(T_of(t)), 0.0, 1.0))
    level = BOT - (BOT - TOP) * frac
    for yy in range(int(level), int(BOT)):
        col = C_BLUE if yy < 185 else C_AMBER
        d.line([(cx - 38, yy), (cx + 38, yy)], fill=(*col, 205), width=1)
    d.line([(cx - 38, level), (cx + 38, level)], fill=(*C_TEXT, 235), width=2)
    # 空腔斜纹（露出部分）
    if level > TOP + 2:
        for xx in range(int(cx - 36), int(cx + 36), 9):
            d.line([(xx, TOP + 3), (xx + 12, level - 3)],
                   fill=(*C_GRID_DIM, 120), width=1)

    # 9 台发动机（简化为 5 个喷口）
    for i in range(5):
        ex = cx - 34 + i * 17
        d.polygon([(ex - 7, 292), (ex + 7, 292), (ex + 10, 312), (ex - 10, 312)],
                  fill=(90, 84, 78, 255), outline=(*C_TEXT, 160), width=1)

    # 推力火焰：长度恒定（Same thrust all the way up），不超过 y=346
    if t < 17.5:
        flen = 32 + 3 * math.sin(2 * math.pi * 3.1 * t)
        for k in range(4):
            w = 44 - k * 7
            d.polygon([(cx - w, 312), (cx + w, 312),
                       (cx + w * 0.42, 312 + flen - k * 5),
                       (cx - w * 0.42, 312 + flen - k * 5)],
                      fill=(*C_RED, 52 + k * 22))
    else:
        d.text((cx - 34, 320), "ENGINES OFF", font=PIX_FONT_S, fill=(*C_GRID, 255))

    # 英文标注 + 引线（短标签，避免压到右侧发动机舱框线）
    labels = [
        (92, "fairing", 226),
        (160, "liquid O2", 226),
        (232, "kerosene", 226),
        (301, "9 engines", 226),
    ]
    for yy, lab, lx in labels:
        d.line([(cx + 44, yy), (lx - 8, yy)], fill=(*C_GRID, 215), width=1)
        d.text((lx, yy - 8), lab, font=PIX_FONT_S, fill=(*C_GRID, 255))


def draw_engine_bay(img, t):
    """右上：发动机舱剖视特写（参考片 A 区）。"""
    d = ScaledDraw(img, SS)
    X0, X1, Y0, Y1 = 300, 976, 20, 316
    d.rectangle([X0, Y0, X1, Y1], outline=(*C_GRID, 200), width=2)
    d.rectangle([X0, Y0, X0 + 250, Y0 + 26], fill=(30, 32, 36, 255))
    d.text((X0 + 10, Y0 + 5), "A   ENGINE BAY (cut open)",
           font=PIX_FONT_B, fill=(*C_TEXT, 240))

    # 顶部燃料箱底（截顶圆角：上平下弧，非飞碟椭圆）
    tx0, tx1, ty0, ty1 = X0 + 46, X1 - 200, Y0 + 28, Y0 + 100
    d.rectangle([tx0, ty0, tx1, ty1 - 26], fill=(*C_AMBER, 175))
    d.pieslice([tx0, ty1 - 52, tx1, ty1], 0, 180, fill=(*C_AMBER, 175))
    d.line([(tx0, ty0), (tx1, ty0)], fill=(*C_AMBER, 255), width=2)
    d.arc([tx0, ty1 - 52, tx1, ty1], 0, 180, fill=(*C_AMBER, 255), width=2)
    # 管路与涡轮泵
    d.line([(X0 + 30, Y0 + 140), (X1 - 190, Y0 + 140)],
           fill=(*C_GRID, 255), width=5)
    for i in range(4):
        px = X0 + 80 + i * 140
        d.ellipse([px - 26, Y0 + 120, px + 26, Y0 + 172],
                  fill=(72, 76, 82, 255), outline=(*C_TEXT, 190), width=2)
        d.line([(px, Y0 + 172), (px, Y0 + 196)], fill=(*C_GRID, 245), width=3)
    # 5 个喷口
    for i in range(5):
        px = X0 + 62 + i * 138
        d.polygon([(px - 24, Y0 + 196), (px + 24, Y0 + 196),
                   (px + 40, Y1 - 34), (px - 40, Y1 - 34)],
                  fill=(96, 76, 62, 255), outline=(*C_TEXT, 150), width=1)
        if t < 17.5:
            d.polygon([(px - 28, Y1 - 34), (px + 28, Y1 - 34),
                       (px, Y1 - 2)], fill=(*C_RED, 105))
    # 压力表
    gx, gy, gr = X1 - 92, Y0 + 108, 46
    d.ellipse([gx - gr, gy - gr, gx + gr, gy + gr],
              outline=(*C_TEXT, 220), width=2)
    for k in range(9):
        ang = math.pi * (0.75 + 1.5 * k / 8.0)
        r0, r1 = gr - 9, gr - 3
        d.line([(gx + r0 * math.cos(ang), gy + r0 * math.sin(ang)),
                (gx + r1 * math.cos(ang), gy + r1 * math.sin(ang))],
               fill=(*C_GRID, 245), width=1)
    d.line([(gx, gy), (gx + 26 * math.cos(math.pi * 1.15),
                       gy + 26 * math.sin(math.pi * 1.15))],
           fill=(*C_RED, 255), width=2)
    d.text((gx - 34, gy + gr + 6), "chamber pressure",
           font=PIX_FONT_S, fill=(*C_GRID, 255))
    d.text((gx - 18, gy + gr + 22), "257 bar",
           font=PIX_FONT, fill=(*C_TEXT, 240))
    d.text((X0 + 20, Y0 + 108), "turbopump",
           font=PIX_FONT_S, fill=(*C_GRID, 245))


def draw_forces(img, t):
    """左下：力图。F 恒定红箭头 / mg 缩短蓝箭头 / resultant 增长青箭头。"""
    d = ScaledDraw(img, SS)
    X0, X1, Y0, Y1 = 20, 404, 344, 662
    d.text((X0 + 6, Y0 + 4), "FORCE BALANCE",
           font=PIX_FONT_B, fill=(*C_TEXT, 235))
    d.line([(X0, Y0 + 26), (X1, Y0 + 26)], fill=(*C_GRID_DIM, 170), width=1)

    bx, by = 196, 490
    # 火箭简化轮廓
    d.rounded_rectangle([bx - 15, by - 34, bx + 15, by + 34], radius=12,
                        outline=(*C_TEXT, 200), width=2)
    d.line([(X0 + 20, by), (X1 - 20, by)], fill=(*C_GRID_DIM, 120), width=1)

    Tc = T_of(t)          # 物理计算必须用燃烧时间，不能直接用视频时间
    w = weight_mn(Tc)
    a = accel(Tc)
    fmn = F_THRUST / 1e6
    AX = bx - 92            # 左列：F 向上 / mg 向下（同一竖线）
    RX = bx + 90            # 右列：合力向上
    # 恒定推力（熄火后消失），标签放箭头右侧避免压标题
    if t < 17.5:
        arrow(d, AX, by, by - 110, C_RED, width=5)
        d.text((AX + 12, by - 104), "F = 7.60 MN", font=PIX_FONT,
               fill=(*C_RED, 255))
        d.text((AX + 12, by - 86), "(constant)", font=PIX_FONT_S,
               fill=(*C_RED, 200))
        res_len = 110 * (fmn - w) / fmn
        arrow(d, RX, by, by - res_len, C_CYAN, width=5)
        d.text((RX + 12, by - 40), "F - mg", font=PIX_FONT,
               fill=(*C_CYAN, 255))
    else:
        d.text((AX + 12, by - 104), "F = 0", font=PIX_FONT,
               fill=(*C_GRID, 255))
        d.text((AX + 12, by - 86), "cutoff", font=PIX_FONT_S,
               fill=(*C_GRID, 200))

    # 重力（逐渐缩短），标签固定放左下不与底部读数冲突
    mg_len = 110 * w / 5.3955
    arrow(d, AX, by, by + mg_len, C_BLUE, width=5)
    d.text((X0 + 12, 592), f"mg = {w:.2f} MN",
           font=PIX_FONT, fill=(*C_BLUE, 255))

    d.text((X0 + 12, Y1 - 32), f"a = {a:.1f} m/s2",
           font=PIX_FONT_B, fill=(*C_CYAN, 255))
    d.text((X0 + 12, Y1 - 12), "net = (F - mg) / m",
           font=PIX_FONT_S, fill=(*C_GRID, 245))


def draw_curve(img, t):
    """右下：a–t 曲线 + 红色游标 + 投影虚线。"""
    d = ScaledDraw(img, SS)
    X0, X1, Y0, Y1 = 430, 976, 344, 662
    d.text((X0 + 6, Y0 + 4), "ACCELERATION  a / m/s2",
           font=PIX_FONT_B, fill=(*C_TEXT, 235))
    d.line([(X0, Y0 + 26), (X1, Y0 + 26)], fill=(*C_GRID_DIM, 170), width=1)

    PX0, PX1, PY0, PY1 = X0 + 46, X1 - 18, Y0 + 42, Y1 - 34
    TMAX, AMAX = 160.0, 45.0

    def px(T, A):
        return (PX0 + (T / TMAX) * (PX1 - PX0),
                PY1 - (A / AMAX) * (PY1 - PY0))

    # 网格
    for T in (0, 40, 80, 120, 160):
        x, _ = px(T, 0)
        d.line([(x, PY0), (x, PY1)], fill=(*C_GRID_DIM, 120), width=1)
        d.text((x - 8, PY1 + 6), str(T), font=PIX_FONT_S, fill=(*C_GRID, 250))
    for A in (0, 10, 20, 30, 40):
        _, y = px(0, A)
        d.line([(PX0, y), (PX1, y)], fill=(*C_GRID_DIM, 120), width=1)
        d.text((PX0 - 26, y - 8), str(A), font=PIX_FONT_S, fill=(*C_GRID, 250))
    d.line([(PX0, PY0), (PX0, PY1)], fill=(*C_GRID, 245), width=2)
    d.line([(PX0, PY1), (PX1, PY1)], fill=(*C_GRID, 245), width=2)
    d.text((PX1 - 22, PY1 + 20), "T / s", font=PIX_FONT_S, fill=(*C_GRID, 250))

    # 完整理论曲线（暗）
    pts = [px(T_CUT * i / 400.0, accel(T_CUT * i / 400.0))
           for i in range(401)]
    d.line(pts, fill=(*C_GRID, 215), width=2)

    # 已飞过段（亮红）+ 游标
    Tc = T_of(t)
    if Tc > 0.2:
        seg = [px(Tc * i / 200.0, accel(Tc * i / 200.0))
               for i in range(201)]
        d.line(seg, fill=(*C_RED, 255), width=4)
    qx, qy = px(Tc, accel(Tc))
    d.line([(qx, qy), (qx, PY1)], fill=(*C_RED, 130), width=1)
    d.line([(PX0, qy), (qx, qy)], fill=(*C_RED, 130), width=1)
    d.ellipse([qx - 7, qy - 7, qx + 7, qy + 7],
              fill=(*C_RED, 255), outline=(*BG_RGB, 255), width=2)

    # 熄火竖线
    xc, _ = px(T_CUT, 0)
    d.line([(xc, PY0), (xc, PY1)], fill=(*C_AMBER, 120), width=1)
    d.text((xc - 46, PY0 - 2), "CUTOFF", font=PIX_FONT_S, fill=(*C_AMBER, 235))
    d.text((PX0 + 8, PY0 + 4), "a = F/m - g   (TIME x 10.3)",
           font=PIX_FONT_S, fill=(*C_RED, 220))
    d.text((X0 + 6, Y1 - 12), f"T+{Tc:.0f} s    a = {accel(Tc):.1f}    v = {speed(Tc):.0f} m/s",
           font=PIX_FONT, fill=(*C_CYAN, 245))


class RocketPlane(ImageMobject):
    def __init__(self, disp_height=5.3, **kwargs):
        super().__init__(np.zeros((RES_H, RES_W, 4), dtype=np.uint8), **kwargs)
        self.scale(disp_height / (RES_H / 100.0))

    def redraw(self, t: float):
        img = Image.new("RGBA", (RES_W, RES_H), (*BG_RGB, 255))
        draw_rocket(img, t)
        draw_engine_bay(img, t)
        draw_forces(img, t)
        draw_curve(img, t)
        self.pixel_array[:] = np.asarray(img)


class Rocket(Scene):
    def construct(self):
        # 标题：双语、整体淡入后常亮、无打字机竖线
        cn_title = cn_text("火箭发射动力学", 60, C_TEXT, 0.30).move_to([0, 4.68, 0])
        en_title = text_img("R O C K E T   A S C E N T   /   V A R I A B L E   M A S S",
                            21, C_CYAN, 0.115).move_to([0, 4.37, 0])
        watermark = text_img("AIMaker-Lab", 20, C_GRID, 0.10).move_to([3.05, 4.68, 0])
        title = Group(cn_title, en_title, watermark)

        subtitle = text_img(
            "F = 7.60 MN (const)    m0 = 550 t    dm/dt = -2.50 t/s    g = 9.81 N/kg",
            24, C_GRID, 0.145).move_to([0, 4.10, 0])

        leg = Group(
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_RED, stroke_width=3),
                  text_img("THRUST F", 22, C_RED, 0.145)).arrange(RIGHT, buff=0.06),
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_BLUE, stroke_width=3),
                  text_img("WEIGHT mg", 22, C_BLUE, 0.145)).arrange(RIGHT, buff=0.06),
            Group(Line(LEFT * 0.13, RIGHT * 0.13, color=M_CYAN, stroke_width=3),
                  text_img("RESULTANT", 22, C_CYAN, 0.145)).arrange(RIGHT, buff=0.06),
        ).arrange(RIGHT, buff=0.14).move_to([0, 3.84, 0])

        plane = RocketPlane(disp_height=5.3).move_to([0, 1.00, 0])

        narr_pos = [0, -1.98, 0]
        narr_lbls = {}
        for key, s, col in NARR:
            lb = cn_text(s, 30, col, 0.235).move_to(narr_pos)
            lb.move_to([9, 9, 0])
            narr_lbls[key] = lb

        # 动态数值读数
        cols = [(-3.05, "飞行时间 T+ / s", M_TEXT),
                (-1.52, "剩余质量 m / t", M_CYAN),
                (0.00, "重力 mg / MN", M_BLUE),
                (1.53, "加速度 a / m/s2", M_RED),
                (3.05, "速度 v / m/s", M_AMBER)]
        labels, nums = [], []
        for x, lab, col in cols:
            labels.append(cn_text(lab, 26, C_GRID, 0.17).move_to([x, -2.35, 0]))
            nums.append(PixelNumber("—", 3, col, 44, nchars=7)
                        .set(height=0.27).move_to([x, -2.66, 0]))

        # 固定公式链：只高亮当前行，公式整体不动
        f1 = mi(r"$m(t)=m_0-\dot m\,t,\qquad F=7.60\ \mathrm{MN}=\mathrm{const}$",
                "f1", C_FORMULA, 0.36, 27).move_to([0, -3.12, 0])
        f2 = mi(r"$a(t)=\frac{F-mg}{m}=\frac{F}{m}-g$",
                "f2", C_FORMULA, 0.40, 27).move_to([0, -3.60, 0])
        f3 = mi(r"$v(t)=\frac{F}{\dot m}\ln\frac{m_0}{m(t)}-gt$",
                "f3", C_FORMULA, 0.40, 27).move_to([0, -4.08, 0])
        f4 = mi(r"$t=160\,\mathrm{s}:\ m=150\,\mathrm{t},\quad a=40.9\,\mathrm{m/s^2},\quad v=2380\,\mathrm{m/s}$",
                "f4", C_FORMULA, 0.32, 25).move_to([0, -4.56, 0])
        FORMULA_LIST = [f1, f2, f3, f4]
        phase_formula = {"intro": 0, "liftoff": 0, "burn": 1,
                         "surge": 1, "cutoff": 3}

        self.add(leg, subtitle, *labels)
        dynamic = Group(title, plane, *nums, *narr_lbls.values(),
                        Group(*FORMULA_LIST))
        self.add(dynamic)

        def apply(t):
            phase, _ = phase_info(t)
            Tc = T_of(t)
            plane.redraw(t)
            vals = [f"{Tc:.0f}", f"{mass_t(Tc):.0f}", f"{weight_mn(Tc):.2f}",
                    f"{accel(Tc):.1f}", f"{speed(Tc):.0f}"]
            for n, v in zip(nums, vals):
                n.set_value(v)
            for key, lb in narr_lbls.items():
                lb.move_to(narr_pos if key == phase else [9, 9, 0])
            hi = phase_formula[phase]
            for i, fm in enumerate(FORMULA_LIST):
                fm.set_opacity(1.0 if i == hi else 0.45)

        apply(0)
        self.play(FadeIn(title), run_time=0.7)
        self.play(FadeIn(Group(*FORMULA_LIST)), run_time=0.3)

        class Timeline(Animation):
            def __init__(self, mobject, **kw):
                super().__init__(mobject, run_time=DURATION, **kw)

            def interpolate_mobject(self, alpha):
                apply(alpha * DURATION)

        self.play(Timeline(dynamic), rate_func=linear)
        apply(DURATION - 1 / config.frame_rate)
        self.wait(0.08)
