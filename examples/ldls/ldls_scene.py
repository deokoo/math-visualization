# -*- coding: utf-8 -*-
"""
LDLS 激光驱动光源 (Laser-Driven Light Source) 技术动画
1080x1350 (4:5) 30fps 56s · 暗底科技风 · numpy + PIL 逐帧渲染
无 LaTeX：所有文字用 PIL 预装字体直接绘制，曲线为物理示意模型。
"""
import math
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
FPS = 30
DURATION = 56.0
NFRAMES = int(FPS * DURATION)
HERE = os.path.dirname(os.path.abspath(__file__))

FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_CN_B = "C:/Windows/Fonts/msyhbd.ttc"
import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

BG = (14, 16, 20)
PANEL = (21, 24, 30)
LINE = (52, 58, 68)
TEXT = (216, 223, 232)
DIM = (126, 136, 150)
GOLD = (250, 190, 86)
AMBER = (255, 140, 64)
CYAN = (76, 218, 232)
WHITE = (244, 247, 252)
VIOLET = (168, 138, 236)
RED = (232, 100, 96)
GREEN = (122, 212, 150)
BLUE = (98, 152, 240)

_fc = {}


def font(size, cn=True, bold=False):
    key = (size, cn, bold)
    if key not in _fc:
        path = (FONT_CN_B if bold else FONT_CN) if cn else (FONT_EN_B if bold else FONT_EN)
        _fc[key] = ImageFont.truetype(path, size)
    return _fc[key]


def cn(d, xy, s, size=18, fill=TEXT, anchor="lt", bold=False):
    d.text(xy, s, font=font(size, True, bold), fill=fill, anchor=anchor)


def en(d, xy, s, size=14, fill=DIM, anchor="lt", bold=False):
    d.text(xy, s, font=font(size, False, bold), fill=fill, anchor=anchor)


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def smooth(v, a, b):
    x = clamp((v - a) / max(1e-6, b - a))
    return x * x * (3 - 2 * x)


# ---------- glow sprite cache ----------
_GLOW_CACHE = {}


def glow_sprite(radius, color, power=2.0):
    key = (int(radius), color, power)
    if key in _GLOW_CACHE:
        return _GLOW_CACHE[key]
    r = max(4, int(radius))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    dist = np.sqrt(xx * xx + yy * yy) / float(r)
    a = np.clip(1.0 - dist, 0.0, 1.0) ** power
    arr = np.zeros((2 * r + 1, 2 * r + 1, 4), dtype=np.uint8)
    arr[..., 0] = color[0]
    arr[..., 1] = color[1]
    arr[..., 2] = color[2]
    arr[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    _GLOW_CACHE[key] = im
    return im


def glow(im, cx, cy, r, color, alpha=1.0, power=2.0):
    if alpha <= 0.01:
        return
    sp = glow_sprite(r, color, power)
    if alpha < 0.999:
        sp = sp.copy()
        a = np.asarray(sp.getchannel("A"), dtype=np.float32) * alpha
        sp.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    im.paste(sp, (int(cx - r), int(cy - r)), sp)


def line(d, pts, fill, width=2):
    if len(pts) >= 2:
        d.line(pts, fill=fill, width=width, joint="curve")


def arrow(d, x0, y0, x1, y1, fill, width=2, head=8):
    d.line([(x0, y0), (x1, y1)], fill=fill, width=width)
    ang = math.atan2(y1 - y0, x1 - x0)
    for s in (-1, 1):
        px = x1 - head * math.cos(ang + s * 0.48)
        py = y1 - head * math.sin(ang + s * 0.48)
        d.line([(x1, y1), (px, py)], fill=fill, width=width)


def chip(d, cx, cy, s, col, w=110, h=30, tcol=None, size=14, cnf=True):
    d.rounded_rectangle((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2),
                        radius=6, fill=(28, 32, 40), outline=col, width=2)
    (cn if cnf else en)(d, (cx, cy), s, size, tcol or col, anchor="mm")


def card(d, box, col, title, sub, title_size=22, sub_size=14):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=10, fill=PANEL, outline=(46, 52, 62), width=1)
    d.rectangle((x0, y0 + 10, x0 + 4, y1 - 10), fill=col)
    cn(d, (x0 + 20, y0 + 20), title, title_size, WHITE, bold=True)
    cn(d, (x0 + 20, y0 + 20 + title_size + 12), sub, sub_size, DIM)


def laser_beam(im, d, x0, y0, x1, y1, power=1.0, t=0.0):
    """Converging/propagating CW laser beam with glowing core and travelling photons."""
    p = clamp(power)
    if p <= 0.01:
        return
    for w, col, a in [(16, (20, 120, 160), 0.20), (8, CYAN, 0.45), (3, WHITE, 0.95)]:
        c = tuple(int(v * a * p + BG[i] * (1 - a * p)) for i, v in enumerate(col))
        d.line([(x0, y0), (x1, y1)], fill=c, width=max(1, int(w * (0.55 + 0.45 * p))))
    n = 9
    for k in range(n):
        f = ((k / n) + 0.55 * t) % 1.0
        px = x0 + (x1 - x0) * f
        py = y0 + (y1 - y0) * f
        glow(im, px, py, 9, CYAN, 0.65 * p)
        d.ellipse((px - 2, py - 2, px + 2, py + 2), fill=WHITE)


def broadband_fan(im, d, cx, cy, power=1.0, t=0.0, spread=0.62, length=200):
    """Broadband light fan from plasma: DUV/violet -> visible -> NIR."""
    p = clamp(power)
    if p <= 0.01:
        return
    cols = [(140, 96, 240), (110, 140, 245), (80, 210, 232),
            (130, 224, 160), (250, 210, 96), (250, 132, 78), (210, 80, 76)]
    for i, c in enumerate(cols):
        frac = (i / (len(cols) - 1)) * 2 - 1
        ang = frac * spread
        flick = 0.86 + 0.14 * math.sin(3.1 * t + i * 1.7)
        ex = cx + math.cos(ang) * length * p
        ey = cy + math.sin(ang) * length * p
        cc = tuple(int(BG[j] + (c[j] - BG[j]) * 0.55 * flick * p) for j in range(3))
        d.line([(cx, cy), (ex, ey)], fill=cc, width=2)
        glow(im, cx + (ex - cx) * 0.55, cy + (ey - cy) * 0.55, 14, c, 0.22 * flick * p)


def plasma_orb(im, d, cx, cy, strength=1.0, t=0.0, r_core=20):
    """Laser-sustained Xe plasma: white-hot core, amber halo, slow turbulent flicker."""
    s = clamp(strength)
    if s <= 0.01:
        return
    flick = 1.0 + 0.045 * math.sin(7.3 * t) + 0.03 * math.sin(13.1 * t + 1.2)
    glow(im, cx, cy, int(118 * s * flick), AMBER, 0.30 * s, 2.4)
    glow(im, cx, cy, int(64 * s * flick), GOLD, 0.52 * s, 2.0)
    glow(im, cx, cy, int(32 * s * flick), (255, 226, 170), 0.78 * s, 1.6)
    rc = max(3, int(r_core * s * flick))
    d.ellipse((cx - rc, cy - rc, cx + rc, cy + rc), fill=(255, 250, 236))
    # subtle plasma filaments
    for k in range(6):
        a = k * 1.047 + 0.6 * t
        rr = (r_core + 9 + 5 * math.sin(2.7 * t + k)) * s
        px = cx + math.cos(a) * rr
        py = cy + math.sin(a) * rr
        d.ellipse((px - 2, py - 2, px + 2, py + 2), fill=(255, 212, 140))


def bulb(d, cx, cy, rx=86, ry=108, electrodes=True, arc=0.0):
    """Sealed xenon bulb + ellipsoidal reflector outline."""
    # outer collector mirror (ellipsoidal arc on the right/back)
    d.arc((cx - rx - 18, cy - ry - 20, cx + rx + 22, cy + ry + 20),
          start=118, end=242, fill=(104, 114, 128), width=7)
    d.arc((cx - rx - 18, cy - ry - 20, cx + rx + 22, cy + ry + 20),
          start=118, end=242, fill=(176, 188, 204), width=2)
    # glass envelope
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(24, 30, 38),
              outline=(132, 152, 172), width=2)
    d.arc((cx - rx + 10, cy - ry + 10, cx + rx - 10, cy + ry - 10),
          start=195, end=255, fill=(92, 118, 140), width=2)
    # Xe label
    en(d, (cx - rx + 14, cy - ry + 18), "Xe", 16, (140, 156, 174))
    if electrodes:
        a = clamp(arc)
        c = tuple(int(DIM[i] + (CYAN[i] - DIM[i]) * a) for i in range(3))
        d.line([(cx, cy - ry - 6), (cx, cy - 38)], fill=c, width=4)
        d.line([(cx, cy + 38), (cx, cy + ry + 6)], fill=c, width=4)
        d.ellipse((cx - 5, cy - 42, cx + 5, cy - 32), fill=c)
        d.ellipse((cx - 5, cy + 32, cx + 5, cy + 42), fill=c)


def frame_base(idx, phase_name, phase_en):
    t = idx / FPS
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # subtle grid
    for gx in range(0, W, 60):
        d.line([(gx, 0), (gx, H)], fill=(19, 22, 27))
    for gy in range(0, H, 60):
        d.line([(0, gy), (W, gy)], fill=(19, 22, 27))
    return im, d, t


def paint_header(d, phase_en):
    cn(d, (36, 30), "LDLS 激光驱动光源", 34, WHITE, bold=True)
    en(d, (36, 78), "LASER-DRIVEN LIGHT SOURCE   ·   " + phase_en, 13, DIM)
    en(d, (W - 30, 40), "AIMaker-Lab", 13, (118, 128, 142), anchor="rt")
    d.line([(36, 108), (W - 36, 108)], fill=LINE, width=1)
    d.rectangle((36, 108, 36 + 150, 110), fill=CYAN)


def caption_bar(im, d, idx, phase_text, small=""):
    top = H - 124
    d.rectangle((0, top, W, H), fill=(19, 22, 28))
    d.line([(0, top), (W, top)], fill=LINE, width=1)
    d.rectangle((36, top + 14, W - 36, top + 16), fill=(42, 48, 58))
    d.rectangle((36, top + 14, 36 + int((W - 72) * idx / NFRAMES), top + 16), fill=CYAN)
    cn(d, (W // 2, top + 30), phase_text, 21, WHITE, anchor="mt")
    if small:
        cn(d, (W // 2, top + 68), small, 14, DIM, anchor="mt")
    en(d, (W // 2, top + 96), "LDLS   ·   ELECTRODELESS XENON PLASMA", 11, (96, 106, 120), anchor="mt")


def finish(im, idx, phase_en, caption, sub):
    """Header + caption are painted on the FINAL blended image."""
    d = ImageDraw.Draw(im)
    paint_header(d, phase_en)
    caption_bar(im, d, idx, caption, sub)
    return im


# ======================= PHASE 1: TITLE (0-7s) =======================
def phase_title(idx, alpha):
    im, d, t = frame_base(idx, "title", "OVERVIEW")
    layer = Image.new("RGB", (W, H), BG)
    ld = ImageDraw.Draw(layer)

    cx, cy = W // 2, 520
    # converging laser from left & right? single from left
    laser_power = smooth(t, 0.7, 2.2)
    laser_beam(layer, ld, 90, cy, cx - 30, cy, laser_power, t)
    chip(ld, 132, cy - 62, "CW LASER ~1000 nm", CYAN, 210, 34, size=13, cnf=False)
    # bulb appears
    bulb(ld, cx, cy, rx=76, ry=96, electrodes=True, arc=smooth(t, 2.4, 3.2))
    # ignition: arc flash then laser-sustained plasma
    p = smooth(t, 2.6, 4.4)
    plasma_orb(layer, ld, cx, cy, p, t, r_core=18)
    broadband_fan(layer, ld, cx + 18, cy, smooth(t, 3.4, 5.2), t, spread=0.55, length=260)

    cn(ld, (W // 2, 270), "一束激光，点亮一颗「人造太阳」", 30, WHITE, anchor="mt", bold=True)
    cn(ld, (W // 2, 325), "无电极氙等离子体 · 深紫外到近红外超高亮度宽谱光源", 17, DIM, anchor="mt")
    en(ld, (W // 2, 710), "Laser Sustained Plasma   ·   170 - 2100 nm", 17, GOLD, anchor="mt")

    # three spec chips
    chips = [("170–2100 nm", "全光谱", VIOLET), ("30×+", "亮度/氙灯", GOLD), ("10,000 h", "长寿命", CYAN)]
    for i, (big, small, col) in enumerate(chips):
        bx = 180 + i * 360
        card(ld, (bx - 150, 780, bx + 150, 920), col, big, small, title_size=30, sub_size=17)
    im = Image.blend(im, layer, alpha)
    return finish(im, idx, "OVERVIEW", "激光驱动光源（LDLS）：用连续激光维持氙等离子体发光，取代传统电极灯。",
                  "Laser-Driven Light Source · 半导体检测与光谱测量核心光源")


# ======================= PHASE 2: SYSTEM ARCHITECTURE (7-20s) =======================
def phase_architecture(idx, alpha):
    im, d, t = frame_base(idx, "architecture", "SYSTEM ARCHITECTURE")
    layer = Image.new("RGB", (W, H), BG)
    ld = ImageDraw.Draw(layer)
    lt = t - 7.0
    cx, cy = 470, 600

    # Section title
    cn(ld, (40, 140), "系统光路架构", 27, WHITE, bold=True)
    en(ld, (40, 180), "CW LASER  →  FOCUSING  →  Xe PLASMA  →  COLLECTION  →  OUTPUT", 13, DIM)

    # main optical axis
    ld.line([(70, cy), (W - 70, cy)], fill=(38, 44, 52), width=1)
    # 1. laser module
    ld.rounded_rectangle((60, cy - 62, 190, cy + 62), radius=8, fill=PANEL, outline=CYAN, width=2)
    cn(ld, (125, cy - 28), "连续激光器", 17, WHITE, anchor="mm", bold=True)
    en(ld, (125, cy + 4), "~1000 nm CW", 12, CYAN, anchor="mm")
    cn(ld, (125, cy + 32), "高功率稳频", 12, DIM, anchor="mm")
    # laser beam to lens
    laser_beam(layer, ld, 190, cy, 290, cy, smooth(lt, 0.5, 1.8), t)
    # 2. focusing lens
    ld.line([(290, cy - 72), (290, cy + 72)], fill=(120, 180, 210), width=4)
    ld.arc((270, cy - 72, 310, cy + 72), start=270, end=90, fill=(186, 220, 240), width=3)
    cn(ld, (290, cy + 96), "聚焦透镜", 14, DIM, anchor="mt")
    # converging cone
    lp = smooth(lt, 1.2, 2.4)
    if lp > 0.01:
        c = tuple(int(BG[i] + (CYAN[i] - BG[i]) * 0.45 * lp) for i in range(3))
        ld.polygon([(292, cy - 34), (292, cy + 34), (cx - 12, cy)], fill=c)
        laser_beam(layer, ld, 292, cy, cx - 10, cy, lp, t)
    # 3. bulb & plasma
    bulb(ld, cx, cy, rx=74, ry=96, electrodes=True, arc=smooth(lt, 2.0, 3.0))
    p = smooth(lt, 2.6, 4.2)
    plasma_orb(layer, ld, cx, cy, p, t, r_core=17)
    cn(ld, (cx, cy + 130), "密封氙灯室", 16, GOLD, anchor="mt")
    en(ld, (cx, cy + 156), "ELECTRODELESS LSP", 11, DIM, anchor="mt")
    # 4. collection mirror + output cone
    broadband_fan(layer, ld, cx + 22, cy, smooth(lt, 3.6, 5.4), t, spread=0.30, length=230)
    # output aperture & fiber / spectrometer
    ld.rounded_rectangle((760, cy - 56, 880, cy + 56), radius=8, fill=PANEL, outline=GOLD, width=2)
    cn(ld, (820, cy - 20), "宽谱输出", 16, WHITE, anchor="mm", bold=True)
    en(ld, (820, cy + 12), "170–2100 nm", 12, GOLD, anchor="mm")
    cn(ld, (820, cy + 36), "自由空间 / 光纤", 11, DIM, anchor="mm")
    arrow(ld, 895, cy, 1000, cy, GOLD, 3)
    cn(ld, (960, cy - 44), "晶圆检测", 16, WHITE, anchor="mm")
    cn(ld, (960, cy + 44), "光谱分析", 16, WHITE, anchor="mm")

    # bottom architecture note cards
    notes = [
        ("① 高压点火", "电极短暂击穿 Xe 气体", CYAN),
        ("② 关闭高压", "激光持续加热氙离子", GOLD),
        ("③ 无电极稳态", "无溅射、无电极损耗", GREEN),
    ]
    for i, (tt, ss, col) in enumerate(notes):
        bx = 40 + i * 340
        card(ld, (bx, 880, bx + 320, 1010), col, tt, ss, title_size=20, sub_size=14)

    en(ld, (40, 1060), "KEY:  LASER ENERGY IN  →  Xe IONIZATION  →  BROADBAND CONTINUUM OUT", 13, (110, 122, 138))
    im = Image.blend(im, layer, alpha)
    return finish(im, idx, "SYSTEM ARCHITECTURE", "光路：连续激光经透镜聚焦进密封氙灯室，先由高压电极点火，随后关断电极、由激光维持等离子体。",
                  "Laser-Sustained Plasma：无电极结构避免电极烧蚀与光斑漂移")


# ======================= PHASE 3: IGNITION & STABILITY (20-33s) =======================
def phase_ignition(idx, alpha):
    im, d, t = frame_base(idx, "ignition", "IGNITION & STABILITY")
    layer = Image.new("RGB", (W, H), BG)
    ld = ImageDraw.Draw(layer)
    lt = t - 20.0
    cx, cy = 340, 560

    cn(ld, (40, 140), "点火与稳态维持", 27, WHITE, bold=True)
    en(ld, (40, 180), "IGNITION  →  LASER-SUSTAINED PLASMA  →  STABLE EMISSION", 13, DIM)

    # bulb close-up
    bulb(ld, cx, cy, rx=118, ry=150, electrodes=True, arc=smooth(lt, 0.8, 2.0))
    ign = smooth(lt, 1.6, 2.6)
    steady = smooth(lt, 3.0, 5.0)
    # initial arc flash
    if 1.4 < lt < 3.2:
        glow(layer, cx, cy, 90, CYAN, 0.35 * ign * (1 - smooth(lt, 2.4, 3.2)))
    laser_beam(layer, ld, 60, cy, cx - 18, cy, smooth(lt, 0.0, 1.0), t)
    plasma_orb(layer, ld, cx, cy, 0.35 * ign + 0.65 * steady, t, r_core=22)
    broadband_fan(layer, ld, cx + 26, cy, steady, t, spread=0.55, length=220)
    cn(ld, (cx, cy + 180), "Xe 高压灯室（无电极稳态）", 16, GOLD, anchor="mt")

    # right-hand 4-step timeline
    steps = [
        ("1", "高压电极点火", "瞬间击穿氙气，产生初始等离子体", CYAN),
        ("2", "激光聚焦注入", "~1 μm 连续激光被氙离子逆韧致吸收", GOLD),
        ("3", "关断高压", "无需电极，激光独自维持高温等离子体", GREEN),
        ("4", "稳态宽谱辐射", "极小发光点稳定输出 DUV–NIR", VIOLET),
    ]
    act = min(3, int(lt / 2.6))
    for i, (num, tt, ss, col) in enumerate(steps):
        y0 = 250 + i * 145
        on = i <= act
        c = col if on else (72, 80, 92)
        ld.rounded_rectangle((530, y0, 1030, y0 + 118), radius=8, fill=PANEL,
                             outline=c if on else (42, 48, 56), width=2 if on else 1)
        ld.ellipse((550, y0 + 28, 594, y0 + 72), outline=c, width=2)
        en(ld, (572, y0 + 50), num, 20, c, anchor="mm", bold=True)
        cn(ld, (610, y0 + 22), tt, 19, WHITE if on else DIM, bold=on)
        cn(ld, (610, y0 + 62), ss, 13, DIM)
        if on and i == act:
            ld.rectangle((530, y0 + 10, 535, y0 + 108), fill=c)

    # stability monitor
    mon_y = 900
    ld.rounded_rectangle((40, mon_y, 1030, mon_y + 190), radius=10, fill=PANEL, outline=(46, 52, 62))
    cn(ld, (62, mon_y + 16), "光斑位置与功率稳定性", 18, WHITE, bold=True)
    # spot size comparison
    en(ld, (62, mon_y + 54), "EMISSION SPOT  (schematic scale)", 11, DIM)
    ld.ellipse((70, mon_y + 88, 170, mon_y + 138), fill=(52, 58, 66), outline=DIM, width=1)
    cn(ld, (120, mon_y + 150), "氙灯  >2 mm", 12, DIM, anchor="mt")
    glow(layer, 300, mon_y + 113, 26, GOLD, 0.7)
    ld.ellipse((292, mon_y + 105, 308, mon_y + 121), fill=WHITE)
    cn(ld, (300, mon_y + 150), "LDLS  70×145 μm", 12, GOLD, anchor="mt")
    # stability trace
    xa, xb, ya, yb = 480, 1000, mon_y + 56, mon_y + 150
    ld.line([(xa, yb), (xb, yb)], fill=LINE)
    ld.line([(xa, (ya + yb) // 2), (xb, (ya + yb) // 2)], fill=(70, 78, 90))
    pts = []
    for k in range(120):
        xx = xa + (xb - xa) * k / 119.0
        yy = (ya + yb) / 2 + 5.5 * math.sin(k * 0.37 + lt * 2) + 3.5 * math.sin(k * 0.91)
        pts.append((xx, yy))
    line(ld, pts, CYAN, 2)
    en(ld, (xa, mon_y + 28), "INTENSITY RMS < 0.3%  ·  POSITION DRIFT ~0.1 μm", 11, CYAN)

    im = Image.blend(im, layer, alpha)
    return finish(im, idx, "IGNITION & STABILITY", "点火完成后关断高压：激光能量直接维持氙等离子体，光斑仅约 70×145 μm，位置与强度高度稳定。",
                  "无电极 → 无电极溅射、无灯丝烧蚀，可 7×24 连续运行")


# ======================= PHASE 4: SPECTRUM & BENCHMARK (33-45s) =======================
def spectrum_radiance(nm, kind):
    """Schematic relative broadband spectral radiance (not calibrated data)."""
    u = (nm - 170.0) / (2100.0 - 170.0)
    if kind == "ldls":
        base = 0.68 + 0.20 * math.exp(-((nm - 480) / 320) ** 2) - 0.10 * math.exp(-((nm - 195) / 35) ** 2)
        base = base * (0.86 + 0.14 * math.cos(2.4 * u))
        lines = 0.08 * math.exp(-((nm - 823) / 9) ** 2) + 0.06 * math.exp(-((nm - 992) / 10) ** 2)
        return base + lines
    if kind == "xe":
        return 0.20 * (0.55 + 0.45 * math.sin(2.0 * u + 0.6)) + 0.10 * math.exp(-((nm - 460) / 120) ** 2)
    if kind == "d2":
        return 0.34 * math.exp(-((nm - 230) / 110) ** 2) if nm < 420 else 0.015
    return 0.25 * (1 - smooth(nm, 1500, 2300)) * smooth(nm, 320, 480)


def phase_spectrum(idx, alpha):
    im, d, t = frame_base(idx, "spectrum", "SPECTRUM & PERFORMANCE")
    layer = Image.new("RGB", (W, H), BG)
    ld = ImageDraw.Draw(layer)
    lt = t - 33.0

    cn(ld, (40, 140), "宽光谱与性能对比", 27, WHITE, bold=True)
    en(ld, (40, 180), "DUV  →  VISIBLE  →  NIR   ·   CONTINUOUS BROADBAND", 13, DIM)

    # Spectrum chart
    x0, y0, x1, y1 = 70, 230, 1010, 620
    ld.rounded_rectangle((x0 - 10, y0 - 10, x1 + 10, y1 + 10), radius=10, fill=PANEL, outline=(46, 52, 62))
    # band shading
    band = [(170, 400, (96, 72, 160)), (400, 760, (72, 130, 150)), (760, 2100, (140, 100, 62))]
    for a, b, c in band:
        bx0 = x0 + (a - 170) / 1930 * (x1 - x0)
        bx1 = x0 + (b - 170) / 1930 * (x1 - x0)
        ld.rectangle((bx0, y0, bx1, y1), fill=tuple(int(BG[i] + (c[i] - BG[i]) * 0.16) for i in range(3)))
    for g in range(5):
        yy = y0 + (y1 - y0) * g / 4
        ld.line([(x0, yy), (x1, yy)], fill=(40, 46, 54))
    for nm in [170, 400, 760, 1200, 1600, 2100]:
        xx = x0 + (nm - 170) / 1930 * (x1 - x0)
        ld.line([(xx, y0), (xx, y1)], fill=(42, 48, 58))
        en(ld, (xx, y1 + 8), "%d" % nm, 12, DIM, anchor="mt")
    en(ld, ((x0 + x1) // 2, y1 + 34), "WAVELENGTH / nm", 12, DIM, anchor="mt")
    cn(ld, (x0 + 40, y0 + 18), "DUV 深紫外", 14, VIOLET)
    cn(ld, (x0 + 300, y0 + 18), "VIS 可见", 14, CYAN)
    cn(ld, (x0 + 540, y0 + 18), "NIR 近红外", 14, GOLD)

    prog = smooth(lt, 0.4, 3.0)
    nms = np.linspace(170, 2100, 260)
    for kind, col, wd in [("halogen", (110, 118, 130), 2), ("d2", (150, 110, 190), 2),
                          ("xe", (160, 170, 182), 2), ("ldls", GOLD, 4)]:
        pts = []
        for nm in nms:
            xx = x0 + (nm - 170) / 1930 * (x1 - x0)
            yy = y1 - 14 - spectrum_radiance(nm, kind) * (y1 - y0 - 46) * prog
            pts.append((xx, yy))
        line(ld, pts, col, wd)
    if prog > 0.4:
        # glow on LDLS curve
        for nm in [250, 480, 900, 1500]:
            xx = x0 + (nm - 170) / 1930 * (x1 - x0)
            yy = y1 - 14 - spectrum_radiance(nm, "ldls") * (y1 - y0 - 46) * prog
            glow(layer, xx, yy, 18, GOLD, 0.28 * prog)
    # legend
    leg = [("LDLS", GOLD), ("氙灯 Xe", (160, 170, 182)), ("氘灯 D₂", (150, 110, 190)), ("卤素灯", (110, 118, 130))]
    for i, (s, col) in enumerate(leg):
        xx = 120 + i * 225
        ld.line([(xx, 680), (xx + 28, 680)], fill=col, width=3)
        cn(ld, (xx + 38, 680), s, 14, col, anchor="lm")

    # metric cards
    metrics = [
        ("170–2100 nm", "DUV 至 NIR 全覆盖", VIOLET),
        (">30×", "普通氙灯亮度（DUV ≥10×）", GOLD),
        ("10,000 h", "仍保持约 90% 初始输出", CYAN),
        ("RMS < 0.3%", "短期功率不稳定度", GREEN),
    ]
    for i, (big, sub, col) in enumerate(metrics):
        col_i, row_i = i % 2, i // 2
        bx = 40 + col_i * 510
        by = 740 + row_i * 165
        card(ld, (bx, by, bx + 490, by + 145), col, big, sub, title_size=32, sub_size=16)

    en(ld, (40, 1090), "SPECTRAL RADIANCE IS SCHEMATIC  ·  KEY FIGURES FROM VENDOR SPECIFICATIONS", 11, (100, 110, 124))
    im = Image.blend(im, layer, alpha)
    return finish(im, idx, "SPECTRUM & PERFORMANCE", "一支光源取代氘灯 + 卤素灯 + 氙灯：170–2100 nm 连续覆盖，紫外亮度比传统氙灯高一个数量级。",
                  "亮度来自极小的等离子体发光点与高空间稳定性")


# ======================= PHASE 5: APPLICATIONS / OUTRO (45-56s) =======================
def phase_application(idx, alpha):
    im, d, t = frame_base(idx, "applications", "SEMICONDUCTOR APPLICATIONS")
    layer = Image.new("RGB", (W, H), BG)
    ld = ImageDraw.Draw(layer)
    lt = t - 45.0

    cn(ld, (40, 140), "半导体检测中的 LDLS", 27, WHITE, bold=True)
    en(ld, (40, 180), "INSPECTION   ·   METROLOGY   ·   SPECTROSCOPY", 13, DIM)

    cx, cy = 540, 470
    # source on left
    glow(layer, 175, cy, 75, GOLD, 0.40)
    ld.ellipse((165, cy - 12, 185, cy + 12), fill=WHITE)
    cn(ld, (175, cy + 72), "LDLS 光源", 16, GOLD, anchor="mt")
    broadband_fan(layer, ld, 195, cy, 0.9, t, spread=0.22, length=260)
    # focusing optics
    ld.line([(440, cy - 86), (440, cy + 86)], fill=(140, 180, 210), width=4)
    cn(ld, (440, cy + 105), "照明/聚光镜组", 13, DIM, anchor="mt")
    # wafer
    ld.rounded_rectangle((560, cy - 95, 950, cy - 55), radius=4, fill=(56, 64, 76), outline=(150, 166, 184), width=2)
    for k in range(8):
        xx = 580 + k * 48
        ld.line([(xx, cy - 92), (xx + 20, cy - 58)], fill=(96, 110, 128), width=1)
    cn(ld, (755, cy - 120), "晶圆 / 掩模", 16, WHITE, anchor="mt")
    # defect marker
    glow(layer, 720, cy - 75, 18, RED, 0.75)
    ld.ellipse((717, cy - 78, 723, cy - 72), fill=RED)
    arrow(ld, 720, cy - 55, 720, cy + 10, RED, 2)
    cn(ld, (720, cy + 30), "缺陷散射信号", 14, RED, anchor="mt")
    arrow(ld, 742, cy + 18, 828, cy + 96, CYAN, 2)
    # detector
    ld.rounded_rectangle((830, cy + 70, 970, cy + 130), radius=6, fill=PANEL, outline=CYAN, width=2)
    cn(ld, (900, cy + 100), "CMOS / 光谱仪", 14, CYAN, anchor="mm")

    # application cards
    apps = [
        ("晶圆缺陷检测", "高亮度缩短曝光时间，提升吞吐", CYAN),
        ("掩模 / DUV 量测", "深紫外高亮度，稳定重复测量", VIOLET),
        ("光谱与材料表征", "单光源覆盖 UV-Vis-NIR 全波段", GOLD),
    ]
    for i, (tt, ss, col) in enumerate(apps):
        bx = 40 + i * 340
        card(ld, (bx, 710, bx + 320, 860), col, tt, ss, title_size=20, sub_size=14)

    # outro slogan
    ld.rounded_rectangle((40, 910, 1040, 1080), radius=12, fill=(24, 28, 36), outline=(62, 70, 82))
    cn(ld, (W // 2, 950), "无电极 · 超亮 · 超稳 · 长寿命", 30, WHITE, anchor="mt", bold=True)
    en(ld, (W // 2, 1008), "LASER-DRIVEN LIGHT SOURCE   ·   LIGHT FROM LASER-SUSTAINED XENON PLASMA", 13, GOLD, anchor="mt")
    cn(ld, (W // 2, 1040), "一束连续激光，重新定义宽谱光源", 16, DIM, anchor="mt")

    im = Image.blend(im, layer, alpha)
    return finish(im, idx, "APPLICATIONS", "在半导体量测与检测中，LDLS 以高亮度、小光斑和极高稳定性支撑高速缺陷识别与精密光谱分析。",
                  "Laser-Driven Light Source · 无电极氙等离子体的工程化应用")


PHASES = [
    (0.0, 7.0, phase_title),
    (7.0, 20.0, phase_architecture),
    (20.0, 33.0, phase_ignition),
    (33.0, 45.0, phase_spectrum),
    (45.0, 56.0, phase_application),
]


def phase_alpha(t, a, b):
    fade = 0.45
    if t < a or t >= b:
        return 0.0
    return min(smooth(t, a, a + fade), smooth(b - t, 0.0, fade))


def render_frame(idx):
    t = idx / FPS
    for a, b, fn in PHASES:
        if a <= t < b:
            return fn(idx, phase_alpha(t, a, b))
    return phase_title(idx, 0.0)


def render_preview(out_dir=None):
    out = out_dir or os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(20):
        idx = int(i * (NFRAMES - 1) / 19)
        im = render_frame(idx)
        im.resize((W // 2, H // 2), Image.LANCZOS).save(os.path.join(out, "k%02d.png" % i))
    print("preview frames: 20 ->", out)


def render_full(out_path=None):
    out = out_path or os.path.join(HERE, "ldls_silent.mp4")
    ff = os.environ.get("FFMPEG", "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe")
    cmd = [ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NFRAMES):
        p.stdin.write(render_frame(i).tobytes())
        if i % 300 == 0:
            print("frame", i, flush=True)
    p.stdin.close()
    p.wait()
    print("rendered", out)


if __name__ == "__main__":
    if "--preview" in sys.argv:
        render_preview()
    else:
        render_full()
