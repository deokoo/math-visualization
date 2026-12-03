#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""火箭发射动力学 / Rocket Ascent · Variable Mass —— 风格 A 复刻。

参考片信息架构：恒定推力 F=7.60 MN，m0=550 t，mdot=2.50 t/s，
起飞后燃料不断消耗 → mg 减小 → 合力 F-mg 增大 → 加速度持续上翘。
T+160s 熄火时 m=150 t、a=40.9 m/s²（起飞 10 倍）、v=2380 m/s。

版式（AIMaker-Lab 风格 A）：暗底 #101113、双语标题常亮、固定公式链
全程不动只高亮当前行；主画布四区块：
  左上 火箭发射升空（相机跟随：点火渐强 / 粉红多层羽流 / 塔架·地面·云层
       向下退去 / 速度线 / 烟雾 / ALT 高度读数 / 燃料液位下降）
  右上 发动机舱推进动画（贮箱液位下降 / 主管·总管·支管液滴下流 /
       涡轮泵叶轮旋转 / 三喷口火焰错相脉动 / 压力表指针摆动）
  左下 力图（F 恒定 / mg 缩短 / resultant 增长）
  右下 a–t 曲线游标
熄火时：羽流熄灭、ENGINES OFF、流动冻结、TANKS EMPTY、指针归零、F=0。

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
    """左上：火箭发射升空（相机跟随）。

    参考片的关键动态不是「火箭往上飞」，而是「世界往下退」：点火抖动 →
    离塔 → 发射塔架 / 地面 / 云层持续向下退出画面、速度线随 v 增大变密、
    一束大而柔和的粉红羽流始终喷射、燃料液位下降、起飞烟雾扩散。
    火箭本体保持画面中部，靠环境相对运动表现升空。
    """
    d = ScaledDraw(img, SS)
    X0, X1, Y0, Y1 = 16, 292, 20, 340
    Tc = T_of(t)
    running = t < 17.5
    frac = float(np.clip(fuel_frac(Tc), 0.0, 1.0))
    v_frac = float(np.clip(speed(Tc) / 2380.0, 0.0, 1.0))

    def altitude_km(T):
        if T <= 0:
            return 0.0
        m = M0 - MDOT * T
        # h = u[T - (m/mdot) ln(m0/m)] - 0.5 g T^2
        return (V_EXIT * (T - (m / MDOT) * math.log(M0 / m))
                - 0.5 * G_ACC * T * T) / 1000.0

    climb = smooth(float(np.clip((t - 2.0) / 13.0, 0.0, 1.0)))
    jitter = 0.0
    if 1.8 <= t < 5.0:
        jitter = 1.7 * math.sin(2 * math.pi * 8.5 * t) * (1.0 - (t - 1.8) / 3.2)
    cx = 104.0 + jitter
    rise = 18.0 * climb
    # 点火渐强：待发段短焰，T+2 后羽流完全展开
    ignite = smooth(float(np.clip((t - 1.6) / 0.8, 0.0, 1.0)))

    # ---------- 背景：滚动云层（随升空向下退出）----------
    cloud_shift = climb * 300.0
    for bx, by, bw in [(46, 64, 40), (232, 150, 34), (52, 190, 36), (228, 252, 34)]:
        yy = by + cloud_shift
        if Y0 - 16 < yy < Y1 - 12:
            for k in range(4):
                ins = k * 1.5
                d.ellipse([bx - bw / 2 + ins, yy - 9 + ins,
                           bx + bw / 2 - ins, yy + 9 - ins],
                          fill=(36 + k * 4, 39 + k * 4, 44 + k * 4, 255))

    # ---------- 速度线：速度越大，越长越密 ----------
    n_lines = 5 + int(4 * v_frac)
    for i in range(n_lines):
        lx = 26 + (i * 47) % 250
        ly = Y0 + ((t * (70 + 150 * v_frac) + i * 61) % 300)
        ll = 8 + 16 * v_frac
        if ly + ll < Y1 - 2:
            d.line([(lx, ly), (lx, ly + ll)], fill=(58, 62, 68, 255), width=1)

    # ---------- 发射塔架：整体向下退去，离塔后彻底淡出（不越界到力图区）----------
    tower_off = climb * 420.0
    tx0, tx1 = 246, 280
    tyA = Y0 + 6 + tower_off
    tyB = min(Y1 - 4, Y1 - 8 + tower_off)
    if tyA < Y1 - 20 and climb < 0.60:
        fade = float(np.clip(1.0 - climb / 0.60, 0.0, 1.0))
        col_t = (int(30 + 66 * fade), int(33 + 69 * fade),
                 int(37 + 73 * fade), 255)
        d.line([(tx0, tyA), (tx0, tyB)], fill=col_t, width=3)
        d.line([(tx1, tyA), (tx1, tyB)], fill=col_t, width=3)
        yy = tyA
        while yy < tyB:
            d.line([(tx0, yy), (tx1, min(yy + 20, tyB))], fill=col_t, width=1)
            d.line([(tx1, yy), (tx0, min(yy + 20, tyB))], fill=col_t, width=1)
            yy += 20
        if climb < 0.30:  # 起飞前脐带摆杆仍连着箭体
            for arm_y in (120 + tower_off, 154 + tower_off):
                if arm_y < Y1 - 4:
                    d.line([(tx0, arm_y), (cx + 34, arm_y)], fill=col_t, width=2)

    # ---------- 地面 / 发射台：向下退去 ----------
    gy = 300 + climb * 56
    if gy < Y1 - 2:
        d.line([(X0 + 4, gy), (X1 - 4, gy)], fill=(76, 80, 84, 255), width=2)
        gx = X0 + 10
        while gx < X1 - 8:
            d.line([(gx, gy), (gx - 6, min(gy + 12, Y1 - 2))],
                   fill=(44, 47, 51, 255), width=1)
            gx += 16

    # ---------- 起飞烟雾：喷口下方两侧扩散 ----------
    if 1.8 < t < 7.0:
        sa = 1.0 - (t - 1.8) / 5.2
        rr = (1 - sa) * 68
        for k in range(6):
            ang = math.pi * (0.15 + 0.7 * k / 5)
            sx = cx + math.cos(ang) * rr * (1 if k % 2 == 0 else -1)
            sy = 298 + math.sin(ang) * 8
            sr = 10 + 13 * (1 - sa)
            col = (int(48 + 24 * sa), int(50 + 24 * sa), int(56 + 24 * sa))
            d.ellipse([sx - sr, sy - sr * 0.6, sx + sr, sy + sr * 0.6],
                      fill=(*col, 255))

    # ---------- 柔和粉红羽流：多层同心梯形，外暗内亮 ----------
    noz_y = 282 - rise
    if running:
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 2.6 * t)
        plen = (30 + 5 * pulse) * (1.0 + 0.22 * climb) * (0.30 + 0.70 * ignite)
        layers = [
            (1.00, (120, 52, 62)),
            (0.80, (168, 68, 78)),
            (0.60, (206, 92, 96)),
            (0.40, (232, 128, 122)),
            (0.22, (248, 176, 158)),
            (0.10, (255, 228, 208)),
        ]
        for sc, col in layers:
            topw = 15 * sc + 4
            botw = 62 * sc
            ly = noz_y + plen * (0.55 + 0.45 * sc)
            d.polygon([(cx - topw, noz_y), (cx + topw, noz_y),
                       (cx + botw, ly), (cx - botw, ly)], fill=(*col, 255))
        # 马赫环：羽流内的亮激波节，随时间轻微上下移动
        for m in range(3):
            my = noz_y + 8 + m * 9 + 2 * math.sin(2 * math.pi * 1.3 * t + m)
            mw = 14 + m * 9
            d.line([(cx - mw, my), (cx + mw, my)],
                   fill=(255, 216, 196, 205), width=2)
    else:
        d.text((cx - 34, 292), "ENGINES OFF",
               font=PIX_FONT_S, fill=(*C_GRID, 255))

    # ---------- 火箭本体（剖面）----------
    top = 30 - rise
    d.polygon([(cx, top), (cx - 34, top + 48), (cx + 34, top + 48)],
              fill=(*C_GRID, 255), outline=(*C_TEXT, 220), width=2)
    d.rectangle([cx - 34, top + 48, cx + 34, 262 - rise],
                fill=(38, 40, 44, 255), outline=(*C_TEXT, 220), width=2)
    d.line([(cx - 34, 96 - rise), (cx + 34, 96 - rise)],
           fill=(*C_GRID, 255), width=2)
    d.line([(cx - 34, 186 - rise), (cx + 34, 186 - rise)],
           fill=(*C_GRID, 255), width=2)

    FTOP, FBOT = 104.0 - rise, 256.0 - rise
    level = FBOT - (FBOT - FTOP) * frac
    for yy2 in range(int(level), int(FBOT)):
        col = C_BLUE if yy2 < 186 - rise else C_AMBER
        d.line([(cx - 29, yy2), (cx + 29, yy2)], fill=(*col, 210), width=1)
    d.line([(cx - 29, level), (cx + 29, level)], fill=(*C_TEXT, 240), width=2)
    if level > FTOP + 2:  # 空腔斜纹
        xx = cx - 27
        while xx < cx + 27:
            d.line([(xx, FTOP + 3), (xx + 12, level - 3)],
                   fill=(*C_GRID_DIM, 130), width=1)
            xx += 9
    for i in range(5):  # 9 台发动机（简化 5 喷口）
        ex = cx - 27 + i * 13.5
        d.polygon([(ex - 6, 262 - rise), (ex + 6, 262 - rise),
                   (ex + 9, 282 - rise), (ex - 9, 282 - rise)],
                  fill=(90, 84, 78, 255), outline=(*C_TEXT, 170), width=1)

    # ---------- 英文标注 + 引线 ----------
    labels = [
        (top + 20, "fairing"),
        (110 - rise, "2nd stage"),
        (150 - rise, "liquid O2"),
        (214 - rise, "kerosene"),
        (272 - rise, "9 engines"),
    ]
    for yy2, lab in labels:
        d.line([(cx + 34, yy2), (140, yy2)], fill=(*C_GRID, 200), width=1)
        d.text((144, yy2 - 8), lab, font=PIX_FONT_S, fill=(*C_GRID, 255))

    # ---------- 起飞瞬间标记 ----------
    if 1.9 < t < 4.6:
        arrow(d, 172, 254, 232, C_RED, width=3, head=8)
        d.text((180, 232), "LIFTOFF", font=PIX_FONT_B, fill=(*C_RED, 245))
    # 高度读数（左下，随燃烧时间自洽）
    d.text((X0 + 8, Y1 - 16), f"ALT {altitude_km(Tc):.0f} km",
           font=PIX_FONT_S, fill=(*C_CYAN, 245))


def draw_engine_bay(img, t):
    """右上：发动机舱剖视 + 推进剂流动动画。

    参考片 A 区动态：金色贮箱液位下降、蓝色主管内推进剂液滴下流、
    涡轮泵叶轮旋转、支管分流到 3 个喷口、喷口粉红/白火焰脉动、
    chamber pressure 压力表指针摆动；熄火时全部停转、火焰熄灭。
    """
    d = ScaledDraw(img, SS)
    X0, X1, Y0, Y1 = 300, 976, 20, 316
    Tc = T_of(t)
    running = t < 17.5
    frac = float(np.clip(fuel_frac(Tc), 0.0, 1.0))
    a_now = accel(Tc)
    spin = 2 * math.pi * 1.15 * (t if running else 17.5)
    flow = (t * 1.05) % 1.0 if running else 0.0
    ignite = smooth(float(np.clip((t - 1.6) / 0.8, 0.0, 1.0)))

    d.rectangle([X0, Y0, X1, Y1], outline=(*C_GRID, 190), width=2)
    d.rectangle([X0, Y0, X0 + 250, Y0 + 26], fill=(30, 32, 36, 255))
    d.text((X0 + 10, Y0 + 5), "A   ENGINE BAY (cut open)",
           font=PIX_FONT_B, fill=(*C_TEXT, 240))
    d.text((X1 - 156, Y0 + 5),
           "PROPELLANT FLOW" if running else "FLOW OFFLINE",
           font=PIX_FONT_S,
           fill=(*C_CYAN, 235) if running else (*C_GRID, 235))

    # ---------- 金色贮箱（上平下椭圆碗），液位随燃料下降 ----------
    tx0, tx1 = X0 + 52, X1 - 236
    ty0, ty1 = Y0 + 32, Y0 + 116
    ELL = 40.0
    yc = ty1 - ELL
    cxm = (tx0 + tx1) / 2.0
    HALF = (tx1 - tx0) / 2.0
    level = ty0 + (ty1 - ty0) * (1.0 - frac)
    for yy2 in range(int(level), int(ty1) + 1):
        if yy2 <= yc:
            xa, xb = tx0, tx1
        else:
            u = (yy2 - yc) / ELL
            hw = HALF * math.sqrt(max(0.0, 1 - u * u))
            xa, xb = cxm - hw, cxm + hw
        g = (yy2 - level) / max(1.0, ty1 - level)
        col = (int(C_AMBER[0] * (0.72 + 0.28 * g)),
               int(C_AMBER[1] * (0.72 + 0.28 * g)),
               int(C_AMBER[2] * (0.72 + 0.28 * g)))
        d.line([(xa, yy2), (xb, yy2)], fill=(*col, 255), width=1)
    d.line([(tx0, ty0), (tx0, yc)], fill=(*C_TEXT, 200), width=2)
    d.line([(tx1, ty0), (tx1, yc)], fill=(*C_TEXT, 200), width=2)
    d.arc([tx0, yc - ELL, tx1, yc + ELL], 0, 180,
          fill=(*C_TEXT, 200), width=2)
    # 液面线：按所在高度的碗形宽度收窄，避免排空时横线溢出轮廓
    if frac > 0.005:
        if level <= yc:
            lxa, lxb = tx0, tx1
        else:
            u = (level - yc) / ELL
            hw = HALF * math.sqrt(max(0.0, 1 - u * u))
            lxa, lxb = cxm - hw, cxm + hw
        d.line([(lxa, level), (lxb, level)], fill=(*C_TEXT, 235), width=2)
    # 空腔斜纹：只画在矩形段内，短斜线不越界、不压碗形轮廓
    hatch_bot = min(level - 3, yc - 2)
    if hatch_bot > ty0 + 4:
        xx = tx0 + 6
        while xx < tx1 - 6:
            d.line([(xx, ty0 + 4), (min(xx + 9, tx1 - 4), hatch_bot)],
                   fill=(*C_GRID_DIM, 105), width=1)
            xx += 15
    if frac < 0.02:  # 贮箱排空提示
        d.text((cxm - 52, ty0 + 22), "TANKS EMPTY",
               font=PIX_FONT_S, fill=(*C_GRID, 235))

    # ---------- 蓝色主管（贮箱底 → 涡轮泵 → 分流总管）----------
    py = Y0 + 152
    man_y = Y0 + 196
    pipe_y0 = ty1
    d.line([(cxm, pipe_y0), (cxm, py - 15)], fill=(*C_BLUE, 235), width=9)
    d.line([(cxm, py + 15), (cxm, man_y)], fill=(*C_BLUE, 235), width=9)
    d.line([(cxm, pipe_y0), (cxm, py - 15)], fill=(*C_CYAN, 120), width=3)
    d.line([(cxm, py + 15), (cxm, man_y)], fill=(*C_CYAN, 120), width=3)

    # 推进剂液滴：上下两段各自循环下流，亮点大且带亮芯，明显可见
    if running:
        for seg0, seg1, cnt in [(pipe_y0 + 5, py - 20, 2),
                                (py + 20, man_y - 5, 2)]:
            span = seg1 - seg0
            for k in range(cnt):
                ph = (flow + k / cnt) % 1.0
                yy2 = seg0 + span * ph
                d.ellipse([cxm - 5, yy2 - 6, cxm + 5, yy2 + 6],
                          fill=(*C_CYAN, 235))
                d.ellipse([cxm - 2.2, yy2 - 2.8, cxm + 2.2, yy2 + 2.8],
                          fill=(255, 248, 228, 255))
        # 向下流动箭头
        for ay in (pipe_y0 + 18, py + 30):
            d.polygon([(cxm - 6, ay), (cxm + 6, ay), (cxm, ay + 8)],
                      fill=(*C_CYAN, 220))

    # ---------- 涡轮泵：泵体 + 旋转叶轮 ----------
    d.rounded_rectangle([cxm - 40, py - 15, cxm + 40, py + 15], radius=4,
                        fill=(56, 60, 66, 255), outline=(*C_TEXT, 200), width=2)
    hub = 12.0
    d.ellipse([cxm - hub, py - hub, cxm + hub, py + hub],
              fill=(30, 34, 40, 255), outline=(*C_CYAN, 230), width=2)
    for k in range(6):
        ang = spin + k * math.pi / 3
        d.line([(cxm, py), (cxm + 10 * math.cos(ang), py + 10 * math.sin(ang))],
               fill=(*C_CYAN, 245), width=2)
    # 标签移到泵体左侧 + 引线（避免压住竖直主管）
    d.line([(cxm - 42, py), (cxm - 74, py)], fill=(*C_GRID, 200), width=1)
    d.text((cxm - 148, py - 8), "turbopump",
           font=PIX_FONT_S, fill=(*C_GRID, 245))

    # ---------- 分流总管 + 阀门块 + 支管 ----------
    nozzles = [X0 + 120, X0 + 300, X0 + 470]
    ntop, nbot = Y0 + 210, Y1 - 34
    d.line([(nozzles[0], man_y), (nozzles[2], man_y)],
           fill=(*C_GRID, 210), width=5)
    # 总管内水平流动亮点（从中间向两侧分流）
    if running:
        for sgn in (-1, 1):
            for k in range(3):
                ph = (flow + k / 3.0) % 1.0
                gx2 = cxm + sgn * (cxm - nozzles[0]) * ph
                d.ellipse([gx2 - 4, man_y - 4, gx2 + 4, man_y + 4],
                          fill=(*C_CYAN, 225))
    for nx in nozzles:
        d.rectangle([nx - 20, man_y - 15, nx + 20, man_y - 2],
                    fill=(60, 64, 70, 255), outline=(*C_GRID, 160), width=1)
        d.ellipse([nx - 5, man_y - 12, nx + 5, man_y - 5],
                  fill=(*C_CYAN, 190))
        d.line([(nx, man_y), (nx, ntop)], fill=(*C_BLUE, 200), width=5)
        if running:  # 支管里的流动亮点
            ph = (flow + nx / 900.0) % 1.0
            yy2 = man_y + (ntop - man_y) * ph
            d.ellipse([nx - 3.5, yy2 - 4, nx + 3.5, yy2 + 4],
                      fill=(*C_CYAN, 255))

    # ---------- 3 个钟形喷管 + 内壁竖纹 ----------
    for nx in nozzles:
        d.polygon([(nx - 17, ntop), (nx + 17, ntop),
                   (nx + 34, nbot), (nx - 34, nbot)],
                  fill=(78, 60, 50, 255), outline=(*C_TEXT, 160), width=1)
        for k in range(-3, 4):
            d.line([(nx + k * 5, ntop + 3), (nx + k * 10, nbot - 3)],
                   fill=(*C_GRID_DIM, 130), width=1)

    # ---------- 喷口火焰：脉动 + 随加速度增强 ----------
    if running:
        for j, nx in enumerate(nozzles):
            # 三个喷口错相脉动，避免齐刷刷闪
            fk = 0.5 + 0.5 * math.sin(2 * math.pi * 2.4 * t + j * 1.9)
            fl = (14 + 9 * fk) * (0.66 + 0.34 * min(1.0, a_now / 40.9)) \
                 * (0.45 + 0.55 * ignite)
            for sc, col in [(1.0, (150, 60, 66)),
                            (0.6, (214, 106, 104)),
                            (0.28, (255, 216, 190))]:
                d.polygon([(nx - 26 * sc, nbot), (nx + 26 * sc, nbot),
                           (nx, nbot + fl * (0.55 + 0.45 * sc))],
                          fill=(*col, 255))
    else:
        d.text((X0 + 20, nbot + 6), "FLOW STOPPED",
               font=PIX_FONT_S, fill=(*C_GRID, 245))

    # ---------- chamber pressure 压力表（指针摆动）----------
    gx, gy, gr = X1 - 92, Y0 + 112, 44
    d.ellipse([gx - gr, gy - gr, gx + gr, gy + gr],
              outline=(*C_TEXT, 220), width=2)
    for k in range(9):
        ang = math.pi * (0.75 + 1.5 * k / 8.0)
        r0, r1 = gr - 9, gr - 3
        d.line([(gx + r0 * math.cos(ang), gy + r0 * math.sin(ang)),
                (gx + r1 * math.cos(ang), gy + r1 * math.sin(ang))],
               fill=(*C_GRID, 245), width=1)
    # 表盘刻度从左下 0.75π 顺时针扫到右下 2.25π；0 位在左下
    if running:
        # 推力恒定 → 室压恒定 97 bar，指针在中段小幅摆动
        pang = math.pi * 1.30 + 0.07 * math.sin(2 * math.pi * 0.9 * t)
    else:
        pang = math.pi * 0.78   # 熄火归零：落回最低刻度（左下）
    d.line([(gx, gy), (gx + 27 * math.cos(pang), gy + 27 * math.sin(pang))],
           fill=(*C_RED, 255), width=2)
    d.ellipse([gx - 3, gy - 3, gx + 3, gy + 3], fill=(*C_TEXT, 255))
    d.text((gx - 42, gy + gr + 6), "chamber pressure",
           font=PIX_FONT_S, fill=(*C_GRID, 255))
    d.text((gx - 20, gy + gr + 22), ("97 bar" if running else "0 bar"),
           font=PIX_FONT, fill=(*C_TEXT, 240))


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
