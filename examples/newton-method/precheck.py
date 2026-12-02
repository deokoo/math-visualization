#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数值预检：牛顿迭代收敛、二次误差、时间轴连续与边界。"""
import math

import numpy as np

from newton_scene import (DURATION, PHASES, PX0, PX1, PY0, PY1,
                          SCALE_WIDE, SCALE_ZOOM, XS, FS, SQRT2,
                          f_val, tangent_y, plot_px, state_at, readout_at)

# 1) 迭代序列正确：x_{n+1}=(x_n+2/x_n)/2
assert abs(XS[0] - 2.0) < 1e-12
for i in range(3):
    nxt = 0.5 * (XS[i] + 2.0 / XS[i])
    assert abs(nxt - XS[i + 1]) < 1e-12, (i, nxt, XS[i + 1])
# 牛顿步：切线在轴上的根就是下一个 x
for i in range(3):
    root = XS[i] - FS[i] / (2.0 * XS[i])
    assert abs(root - XS[i + 1]) < 1e-12
print("x0=2 -> x1=1.5 -> x2=1.416667 -> x3=1.414216  迭代公式与切线交点一致  OK")

# 2) 二次收敛：误差逐次平方缩小
errs = [abs(x - SQRT2) for x in XS]
for i in range(2):
    assert errs[i + 1] < errs[i] * 0.2, (i, errs)
assert errs[3] < 1e-5
print("误差序列: " + "  ".join(f"{e:.3e}" for e in errs) + "  OK")

# 3) f(x)=x²−2 在 √2 处归零
assert abs(f_val(SQRT2)) < 1e-12
print("f(√2)=0  OK")

# 4) 时间轴连续、单调、缩放范围内落点不越界
assert abs(PHASES[0][1]) < 1e-9
assert abs(PHASES[-1][2] - DURATION) < 1e-9
for a, b in zip(PHASES, PHASES[1:]):
    assert abs(a[2] - b[1]) < 1e-9
for t in np.linspace(0, DURATION, 649):
    ph, level, scale, cx, cy = state_at(float(t))
    assert ph in {p[0] for p in PHASES}
    assert SCALE_WIDE - 1e-6 <= scale <= SCALE_ZOOM + 1e-6, (t, scale)
    assert -1e-9 <= level <= 3.0 + 1e-9
    q = plot_px(SQRT2, 0.0, scale, cx, cy)
    assert PX0 - 40 <= q[0] <= PX1 + 40 and PY0 - 40 <= q[1] <= PY1 + 40
print(f"时间轴连续，镜头缩放 {SCALE_WIDE:.0f}→{SCALE_ZOOM:.0f} 全程根点不越界，总时长 {DURATION}s  OK")

# 5) 关键阶段读数
for t, want in ((0.5, "intro"), (3.5, "guess"), (7.0, "tangent"),
                (12.0, "iterate"), (16.5, "zoom"), (20.0, "final")):
    ph, level, scale, cx, cy = state_at(t)
    assert ph == want, (t, ph)
    print(f"t={t:5.1f}s  phase={ph:8s}  level={level:.2f}  scale={scale:8.0f}  "
          f"readout={readout_at(t)}")
print("预检全部通过")
