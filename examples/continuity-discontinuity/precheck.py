#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""连续性与间断点图鉴 —— 数值与几何预检"""
import math
import numpy as np

OK = 0
BAD = 0


def ok(name, cond):
    global OK, BAD
    if cond:
        OK += 1
    else:
        BAD += 1
        print("FAIL:", name)


A = 0.2          # 间断点位置
XMIN, XMAX = -1.2, 1.2


def f_cont(x):
    return 0.32 * np.sin(1.8 * x) + 0.10 * x


def f_rem(x):
    return x + A          # (x^2 - A^2)/(x - A) 在 x != A 时恒等于 x + A


def f_jump(x):
    # 逻辑斯蒂陡崖，宽度 0.012，左右极限 -0.45 与 +0.85
    return -0.45 + 1.30 / (1.0 + np.exp(-(x - A) / 0.012))


def f_inf(x):
    return np.clip(0.22 / (x - A), -1.45, 1.45)


def f_osc(x):
    return 0.42 * np.sin(1.0 / (x - A)) * np.exp(-0.15 * np.abs(x - A))


FUNCS = {"continuous": f_cont, "removable": f_rem,
         "jump": f_jump, "infinite": f_inf, "oscillatory": f_osc}

# 1. 域内函数有界、无 NaN
xs = np.linspace(XMIN, XMAX, 481)
for name, fn in FUNCS.items():
    v = fn(xs)
    ok("%s finite" % name, bool(np.all(np.isfinite(v))))
    ok("%s bounded" % name, float(np.max(np.abs(v))) < 1.60)

# 2. 连续函数：Lipshitz 常数 < 0.68，数值双侧极限 = 函数值
for x0 in (-0.9, -0.3, 0.0, 0.2, 0.7, 1.1):
    for h in (0.04, 0.01, 0.0025):
        v = float(f_cont(x0))
        ok("cont lim x0=%.2f h=%.4f" % (x0, h),
           abs(float(f_cont(x0 + h)) - v) < 0.75 * h + 1e-6 and
           abs(float(f_cont(x0 - h)) - v) < 0.75 * h + 1e-6)

# 3. 可去间断：lim_{x->A} (x^2-A^2)/(x-A) = 2A = 0.4，但 x=A 无定义
for h in (0.05, 0.01, 0.001, 0.0002):
    def quotient(x):
        return (x * x - A * A) / (x - A)
    ok("removable quotient h=%.4f" % h,
       abs(quotient(A + h) - (2 * A + h)) < 1e-9 and
       abs(quotient(A - h) - (2 * A - h)) < 1e-9 and
       abs(quotient(A + h) - 2 * A) < 1.2 * h and
       abs(quotient(A - h) - 2 * A) < 1.2 * h)
ok("removable limit value", abs(2 * A - 0.4) < 1e-12)

# 4. 跳跃间断：左右极限 -0.45 / +0.85，跳跃量 1.30
for h in (0.12, 0.10, 0.08):
    lo, hi = float(f_jump(A - h)), float(f_jump(A + h))
    ok("jump sides h=%.3f" % h, abs(lo + 0.45) < 0.02 and abs(hi - 0.85) < 0.02)
    ok("jump gap h=%.3f" % h, abs((hi - lo) - 1.30) < 0.04)

# 5. 无穷间断：x->A+ 为正大、x->A- 为负大，逼近时单调发散
vals_p = [float(f_inf(A + h)) for h in (0.60, 0.40, 0.25, 0.16)]
vals_n = [float(f_inf(A - h)) for h in (0.60, 0.40, 0.25, 0.16)]
ok("infinite right positive", all(v > 0 for v in vals_p))
ok("infinite left negative", all(v < 0 for v in vals_n))
ok("infinite right grows", all(vals_p[i] < vals_p[i + 1] for i in range(3)))
ok("infinite left falls", all(vals_n[i] > vals_n[i + 1] for i in range(3)))
ok("infinite clip", abs(float(f_inf(A + 1e-6)) - 1.45) < 1e-9)

# 6. 振荡间断：两侧各存在达到 +0.42 与 -0.42 的子列，极限不存在
for sgn in (-1, 1):
    ph_p = (math.pi / 2 if sgn > 0 else 3 * math.pi / 2)
    ph_n = (3 * math.pi / 2 if sgn > 0 else math.pi / 2)
    hp = [1.0 / (ph_p + 2 * math.pi * k) for k in (6, 10, 20, 40)]
    hn = [1.0 / (ph_n + 2 * math.pi * k) for k in (6, 10, 20, 40)]
    vp = [float(f_osc(A + sgn * h)) for h in hp]
    vn = [float(f_osc(A + sgn * h)) for h in hn]
    ok("oscillatory has +peak side=%+d" % sgn, all(v > 0.36 for v in vp))
    ok("oscillatory has -peak side=%+d" % sgn, all(v < -0.36 for v in vn))
    ok("oscillatory peaks approach 0.42", abs(vp[-1] - 0.42) < 0.01)

# 7. 朗伯着色法线有限（陡崖处也不产生 NaN）
for name, fn in FUNCS.items():
    xx = np.linspace(XMIN, XMAX, 80)
    yy = np.linspace(-1.1, 1.1, 40)
    Z = np.tile(fn(xx)[:, None], (1, len(yy)))
    dzdx, dzdy = np.gradient(Z, xx, yy)
    nx, ny, nz = -dzdx, -dzdy, np.ones_like(Z)
    lam = np.clip((nx * -0.42 + ny * -0.58 + nz * 0.70) /
                  np.sqrt(nx * nx + ny * ny + 1.0), 0.0, 1.0)
    ok("%s lambert finite" % name, bool(np.all(np.isfinite(lam))))

# 8. 等高线层级：每个阶段按值域自适应取 9 层
for name, fn in FUNCS.items():
    v = fn(xs)
    lo, hi = float(v.min()), float(v.max())
    levels = np.linspace(lo + 0.05 * (hi - lo), hi - 0.05 * (hi - lo), 9)
    ok("contours %s 9 levels in range" % name,
       len(levels) == 9 and bool(np.all(levels >= lo) and np.all(levels <= hi)))

# 9. 画幅与旋转角速度
W, H, FPS, DURATION = 1080, 1350, 30, 22.0
ok("portrait 1080x1350", W == 1080 and H == 1350)
ok("frame count", int(FPS * DURATION) == 660)
ok("rotation 6.3 deg/s", abs(0.11 * 180 / math.pi - 6.30) < 0.02)

print("PRECHECK: %d passed, %d failed" % (OK, BAD))
if BAD:
    raise SystemExit(1)
