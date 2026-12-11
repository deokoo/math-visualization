# -*- coding: utf-8 -*-
"""
有限状态自动机 (Finite State Automaton / DFA) — 风格 A 经典单主题公式链
识别「被 3 整除的二进制串」的确定性有限状态自动机。
1080x1350 / 30fps / 22s = 660 frames. Self-contained: numpy + PIL + mathtext PNG.
视觉：固定公式链全程不动；只动输入带游标、当前状态高亮、转移箭头与逐位读数。
几何：三状态 q0/q1/q2 = 当前值 mod 3 的余数；δ(q,b)=(2q+b) mod 3；q0 既是初态又是唯一接受态。
无 Manim、无 LaTeX。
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
GREEN = (116, 214, 140)

import matplotlib as _mpl
_MPL_TTF = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf")
FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_EN = os.path.join(_MPL_TTF, "DejaVuSans.ttf")
FONT_EN_B = os.path.join(_MPL_TTF, "DejaVuSans-Bold.ttf")

FFMPEG_DEFAULT = "C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe"
FFMPEG = FFMPEG_DEFAULT if os.path.exists(FFMPEG_DEFAULT) else __import__("imageio_ffmpeg").get_ffmpeg_exe()

# ---------------- DFA 数学（确定性：余数 mod 3）----------------
# 状态 qk 表示「已读前缀的数值 mod 3 = k」，读一位 b 后新余数 (2q+b) mod 3。
def delta(q, b):
    return (2 * q + b) % 3


INIT = 0
ACCEPT = 0
SAMPLES = [
    ("110", True),    # 6
    ("101", False),   # 5
    ("1111", True),   # 15
    ("1110", False),  # 14
]


def simulate(word):
    """返回每一步状态序列，含初态。"""
    states = [INIT]
    for ch in word:
        states.append(delta(states[-1], int(ch)))
    return states


def value(word):
    return int(word, 2)


FORMULAS = {
    "f1": r"$M=(Q,\ \Sigma,\ \delta,\ q_0,\ F)$",
    "f2": r"$Q=\{q_0,q_1,q_2\},\ \ \Sigma=\{0,1\}$",
    "f3": r"$\delta(q,b)=(2q+b)\ \mathrm{mod}\ 3$",
    "f4": r"$q_0\ \mathrm{init},\ \ F=\{q_0\}$",
    "f5": r"$L(M)=\{\,w\in\Sigma^{*}:\ \delta^{*}(q_0,w)=q_0\,\}$",
}
FORMULA_KEYS = ["f1", "f2", "f3", "f4", "f5"]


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


def en_text(im, d, text, xy, size, fill, anchor=None, bold=False):
    f = ImageFont.truetype(FONT_EN_B if bold else FONT_EN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def cn_text(im, d, text, xy, size, fill, anchor=None):
    f = ImageFont.truetype(FONT_CN, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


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
    TITLE_LAYER = _text_layer("有限状态自动机", FONT_CN, 46, WHITE)
    SUB_LAYER = _text_layer("F I N I T E   S T A T E   A U T O M A T O N", FONT_EN, 15, CYAN)
    WATER_LAYER = _text_layer("AIMaker-Lab", FONT_EN, 16, DIMTEXT)


def paste_faded(im, layer, cx, cy, fade):
    w, h = layer.size
    xy = (int(cx - w / 2), int(cy - h / 2))
    if fade >= 0.999:
        im.paste(layer, xy, layer)
    else:
        tmp = layer.copy()
        tmp.putalpha(layer.getchannel("A").point(lambda p: int(p * fade)))
        im.paste(tmp, xy, tmp)


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)



# ---------------- 时间线 ----------------
PHASES = [
    (0.0, 3.5,  "intro",  "三个状态就是当前数值除以 3 的余数：0、1、2，记住余数就够了。", 0),
    (3.5, 8.0,  "rules",  "读入一位 b，新余数 = (2 × 旧余数 + b) mod 3；六条边就是全部规则。", 2),
    (8.0, 14.5, "accept", "读入 110（二进制 = 6）：q0 → q1 → q0 → q0，终态 q0 在 F 中，接受。", 3),
    (14.5, 22.0,"reject", "读入 101（二进制 = 5）：q0 → q1 → q2 → q2，终态 q2 不在 F 中，拒绝。", 4),
]

RUN1 = {"word": "110", "t0": 9.0, "step": 1.25, "verdict_t": 12.85, "ok": True}
RUN2 = {"word": "101", "t0": 15.4, "step": 1.25, "verdict_t": 19.25, "ok": False}
RUNS = [RUN1, RUN2]


def phase_at(t):
    for lo, hi, key, cap, hi_line in PHASES:
        if lo <= t < hi:
            return key, cap, hi_line
    return PHASES[-1][2], PHASES[-1][3], PHASES[-1][4]


def run_state(t):
    """返回 (word, cur_idx, frac, from_q, to_q, bit, done, verdict_ok)。
    cur_idx 为已完整读入位数；frac∈[0,1) 为正在读第 cur_idx 位的进度。"""
    for ri, run in enumerate(RUNS):
        # 到达下一个 run 的起点后，当前 run 不再命中
        if ri + 1 < len(RUNS) and t >= RUNS[ri + 1]["t0"]:
            continue
        word = run["word"]
        L = len(word)
        t0, step, vt = run["t0"], run["step"], run["verdict_t"]
        states = simulate(word)
        end = t0 + step * L
        if t < t0:
            return word, 0, 0.0, None, None, None, False, None
        if t < end:
            x = (t - t0) / step
            k = min(L - 1, int(x))
            frac = x - k
            return word, k, frac, states[k], states[k + 1], int(word[k]), False, None
        return word, L, 1.0, None, None, None, True, run["ok"]
    return None, 0, 0.0, None, None, None, False, None


# ---------------- 状态图几何 ----------------
NODES = {0: (540, 322), 1: (322, 566), 2: (758, 566)}
R = 47

# from, to, bit, bend；反向边 bend 同号即可在世界坐标里错开
EDGES = [
    (0, 1, 1, 78),
    (1, 0, 1, 78),
    (1, 2, 0, 78),
    (2, 1, 0, 78),
]
SELF = [
    (0, 0, 0, -math.pi / 2),   # q0 自环 (0)，朝上
    (2, 2, 1, -0.20),          # q2 自环 (1)，朝右下
]


def bezier_points(p0, p1, bend, n=40):
    pa, pb = np.array(p0, float), np.array(p1, float)
    d = pb - pa
    L = np.hypot(d[0], d[1])
    if L < 1e-6:
        return [tuple(pa), tuple(pb)]
    u = d / L
    perp = np.array([-u[1], u[0]])
    start = pa + u * R
    end = pb - u * R
    ctrl = (start + end) / 2 + perp * bend
    pts = []
    for i in range(n + 1):
        s = i / n
        pt = (1 - s) ** 2 * start + 2 * (1 - s) * s * ctrl + s ** 2 * end
        pts.append((float(pt[0]), float(pt[1])))
    return pts, ctrl


def bezier_at(p0, p1, bend, s, n=40):
    pts, _ = bezier_points(p0, p1, bend, n)
    idx = min(n, max(0, int(round(s * n))))
    return pts[idx]


def draw_arrow_head(d, pts, color, width):
    x1, y1 = pts[-1]
    x0, y0 = pts[-2]
    ang = math.atan2(y1 - y0, x1 - x0)
    head = 14
    a1 = ang + math.pi * 0.84
    a2 = ang - math.pi * 0.84
    d.polygon([(x1, y1),
               (x1 + head * math.cos(a1), y1 + head * math.sin(a1)),
               (x1 + head * math.cos(a2), y1 + head * math.sin(a2))], fill=color)
    d.line(pts, fill=color, width=width)


def self_loop_pts(node, a, n=40):
    cx, cy = node
    start = (cx + R * math.cos(a - 0.88), cy + R * math.sin(a - 0.88))
    end = (cx + R * math.cos(a + 0.88), cy + R * math.sin(a + 0.88))
    ctrl = (cx + R * 2.7 * math.cos(a), cy + R * 2.7 * math.sin(a))
    pts = []
    for i in range(n + 1):
        s = i / n
        pt = (1 - s) ** 2 * np.array(start) + 2 * (1 - s) * s * np.array(ctrl) + s ** 2 * np.array(end)
        pts.append((float(pt[0]), float(pt[1])))
    return pts, ctrl


def edge_active(fq, tq, bit):
    if fq is None:
        return None
    for e in EDGES:
        if e[0] == fq and e[1] == tq and e[2] == bit:
            return ("edge", e)
    for s in SELF:
        if s[0] == fq and s[1] == tq and s[2] == bit:
            return ("self", s)
    return None


def draw_graph(im, d, phase, cur_state, active, frac, verdict_ok, reveal_edges):
    for (fq, tq, bit, bend) in EDGES:
        if not reveal_edges:
            break
        act = active and active[0] == "edge" and active[1] == (fq, tq, bit, bend)
        col = GOLD if act else (DIMTEXT if phase == "intro" else (86, 92, 101))
        wid = 6 if act else 3
        pts, ctrl = bezier_points(NODES[fq], NODES[tq], bend)
        draw_arrow_head(d, pts, col, wid)
        lx = int(0.25 * pts[0][0] + 0.5 * ctrl[0] + 0.25 * pts[-1][0])
        ly = int(0.25 * pts[0][1] + 0.5 * ctrl[1] + 0.25 * pts[-1][1]) - 8
        d.ellipse((lx - 15, ly - 15, lx + 15, ly + 15), fill=BG, outline=col, width=2)
        en_text(None, d, str(bit), (lx, ly), 20, col, anchor="mm", bold=True)

    for (sq, tq, bit, ang) in SELF:
        if not reveal_edges:
            break
        act = active and active[0] == "self" and active[1][0] == sq and active[1][2] == bit
        col = GOLD if act else (DIMTEXT if phase == "intro" else (86, 92, 101))
        pts, ctrl = self_loop_pts(NODES[sq], ang)
        draw_arrow_head(d, pts, col, 6 if act else 3)
        lx = int(0.25 * pts[0][0] + 0.5 * ctrl[0] + 0.25 * pts[-1][0])
        ly = int(0.25 * pts[0][1] + 0.5 * ctrl[1] + 0.25 * pts[-1][1])
        d.ellipse((lx - 15, ly - 15, lx + 15, ly + 15), fill=BG, outline=col, width=2)
        en_text(None, d, str(bit), (lx, ly), 20, col, anchor="mm", bold=True)

    if active and active[0] == "edge" and 0.0 < frac < 1.0:
        fq, tq, bit, bend = active[1]
        bx, by = bezier_at(NODES[fq], NODES[tq], bend, smooth(frac))
        for rr, al in [(16, 60), (10, 120), (5, 255)]:
            d.ellipse((bx - rr, by - rr, bx + rr, by + rr), fill=GOLD + (al,))

    for q in (0, 1, 2):
        cx, cy = NODES[q]
        is_cur = (q == cur_state)
        is_accept = (q == ACCEPT)
        base = CYAN if is_cur else (72, 78, 88)
        if is_cur and verdict_ok is True:
            base = GREEN
        elif is_cur and verdict_ok is False:
            base = RED
        if is_cur:
            for rr, al in [(R + 20, 45), (R + 10, 85)]:
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=base + (al,))
        if is_accept:
            d.ellipse((cx - R - 7, cy - R - 7, cx + R + 7, cy + R + 7), outline=GOLD, width=3)
        d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(22, 25, 29),
                  outline=base, width=5 if is_cur else 3)
        en_text(None, d, "q" + str(q), (cx, cy), 30, base if is_cur else TEXT, anchor="mm", bold=True)
        cn_text(None, d, "余 " + str(q), (cx, cy + R + 22), 17, base if is_cur else DIMTEXT, anchor="mt")

    if reveal_edges:
        sy = NODES[0][1] - R - 92
        d.line([(NODES[0][0], sy), (NODES[0][0], NODES[0][1] - R - 12)], fill=GOLD, width=4)
        hx, hy = NODES[0][0], NODES[0][1] - R - 10
        ang = math.pi / 2
        d.polygon([(hx, hy),
                   (hx + 13 * math.cos(ang + 0.6), hy + 13 * math.sin(ang + 0.6)),
                   (hx + 13 * math.cos(ang - 0.6), hy + 13 * math.sin(ang - 0.6))], fill=GOLD)
        en_text(None, d, "START", (NODES[0][0], sy - 16), 15, GOLD, anchor="mb", bold=True)



def draw_input_tape(d, t, word, cur_idx, frac, done, verdict_ok):
    """输入带：每个字符一个方格，已读入的填充青色，正在读的填金色，未读暗色。"""
    shown = word if word else "___"
    n = len(shown)
    cw, ch = 112, 90
    gap = 14
    total = n * cw + (n - 1) * gap
    x0 = int((W - total) / 2)
    y0 = 690
    en_text(None, d, "INPUT TAPE", (W // 2, y0 - 30), 17, DIMTEXT, anchor="mb")
    for i, ch_ in enumerate(shown):
        x = x0 + i * (cw + gap)
        if word and i < cur_idx:
            fill, col = (24, 60, 58), CYAN
        elif word and i == cur_idx and not done:
            fill, col = (74, 58, 24), GOLD
        elif word and done:
            fill, col = (24, 60, 58), CYAN
        else:
            fill, col = (24, 26, 30), (72, 78, 88)
        d.rounded_rectangle((x, y0, x + cw, y0 + ch), radius=8, fill=fill, outline=col, width=3)
        en_text(None, d, ch_, (x + cw // 2, y0 + ch // 2 - 6), 46,
                col if (word and i <= cur_idx) else DIMTEXT, anchor="mm", bold=True)
        # 位序小标
        en_text(None, d, "b" + str(i), (x + cw // 2, y0 + ch - 16), 15, DIMTEXT, anchor="mm")
        # 正在读的游标三角
        if word and i == cur_idx and not done:
            cx = x + cw // 2
            d.polygon([(cx - 11, y0 - 6), (cx + 11, y0 - 6), (cx, y0 + 6)], fill=GOLD)

    # 当前读数：二进制值 -> mod 3
    if word:
        if done:
            prefix = word
            st = simulate(prefix)[-1]
        else:
            prefix = word[:cur_idx]
            st = simulate(prefix)[-1] if prefix else INIT
        val = value(prefix) if prefix else 0
        mod = val % 3
        y1 = y0 + ch + 26
        box_w = 250
        xs = [W // 2 - box_w - 14, W // 2, W // 2 + box_w + 14]
        labels = ["已读前缀", "前缀值", "mod 3 = 状态"]
        vals = [prefix if prefix else "(none)", str(val) + ("b" if prefix else ""), "q" + str(st)]
        for x, lab, vlab in zip(xs, labels, vals):
            cx = int(x)
            d.rounded_rectangle((cx - box_w // 2, y1, cx + box_w // 2, y1 + 74), radius=8,
                                fill=(24, 26, 30), outline=GRID, width=1)
            cn_text(None, d, lab, (cx, y1 + 8), 17, DIMTEXT, anchor="mt")
            en_text(None, d, vlab, (cx, y1 + 36), 26, CYAN, anchor="mt", bold=True)

    # 判定结果条
    if done and verdict_ok is not None:
        ok = verdict_ok
        col = GREEN if ok else RED
        txt_cn = "接受：终态在 F 中" if ok else "拒绝：终态不在 F 中"
        d.rounded_rectangle((W // 2 - 320, 898, W // 2 + 320, 946), radius=10,
                            fill=(20, 34, 26) if ok else (40, 22, 22), outline=col, width=3)
        cn_text(None, d, txt_cn, (W // 2, 922), 25, col, anchor="mm")


def draw_formula_chain(im, d, hi_line):
    fy = 956
    maxh = 40
    for i, fk in enumerate(FORMULA_KEYS):
        img = formula_img(fk)
        fw, fh = img.size
        maxw = W - 120
        sc = min(1.0, maxw / fw, maxh / fh)
        if sc < 1.0:
            img = img.resize((max(1, int(fw * sc)), max(1, int(fh * sc))), Image.LANCZOS)
        if i == hi_line:
            d.rounded_rectangle((52, fy - 3, W - 52, fy + maxh + 3), radius=6,
                                fill=(30, 32, 37), outline=(70, 74, 82), width=1)
        im.paste(img, (int((W - img.size[0]) // 2), fy + (maxh - img.size[1]) // 2), img)
        fy += 47


def render_frame(idx):
    t = idx / FPS
    key, cap, hi_line = phase_at(t)
    word, cur_idx, frac, fq, tq, bit, done, verdict_ok = run_state(t)
    active = edge_active(fq, tq, bit)

    # 当前状态节点
    if done:
        cur_state = simulate(word)[-1]
    elif fq is not None:
        cur_state = fq if frac < 0.5 else tq
    else:
        cur_state = INIT

    reveal_edges = key != "intro" or t > 2.0

    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    fade = min(1.0, t / 1.4)
    paste_faded(im, TITLE_LAYER, W // 2, 42, fade)
    paste_faded(im, SUB_LAYER, W // 2, 90, fade)
    ww, wh = WATER_LAYER.size
    paste_faded(im, WATER_LAYER, W - 14 - ww // 2, 42, fade)

    # 顶部图例
    en_text(None, d, "Q = {q0, q1, q2}", (82, 132), 17, CYAN)
    en_text(None, d, "SIGMA = {0, 1}", (360, 132), 17, GOLD)
    en_text(None, d, "F = {q0}", (620, 132), 17, GREEN)
    en_text(None, d, "delta(q,b) = (2q+b) mod 3", (790, 132), 15, DIMTEXT)

    draw_graph(im, d, key, cur_state, active, frac, verdict_ok, reveal_edges)
    draw_input_tape(d, t, word, cur_idx, frac, done, verdict_ok)
    draw_formula_chain(im, d, hi_line)

    # 底部讲述 + 进度条
    top = 1192
    d.rectangle((0, top, W, H), fill=(20, 22, 26))
    d.line([(0, top), (W, top)], fill=GRID, width=1)
    d.rectangle((40, top + 12, W - 40, top + 14), fill=(48, 52, 58))
    d.rectangle((40, top + 12, 40 + int((W - 80) * idx / NFRAMES), top + 14), fill=CYAN)
    cn_text(im, d, cap, (W // 2, top + 34), 19, WHITE, anchor="mt")
    en_text(im, d, "A FINITE MACHINE RECOGNIZES AN INFINITE LANGUAGE",
            (W // 2, top + 76), 13, DIMTEXT, anchor="mt")
    return im


def render_preview():
    out = os.path.join(HERE, "preview_grid")
    os.makedirs(out, exist_ok=True)
    for i in range(21):
        idx = int(i * (NFRAMES - 1) / 20)
        render_frame(idx).resize((W // 2, H // 2), Image.LANCZOS).save(
            os.path.join(out, "k%02d.png" % i))
    print("preview frames: 21", out)


def render_full():
    ensure_formulas()
    init_layers()
    out = os.path.join(HERE, "fa_silent.mp4")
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
