#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数值预检：0/0、导数比、有理化交叉验证、阶段时间轴与边界。"""
import math

import numpy as np

from lhopital_scene import (DURATION, PHASES, PX0, PX1, PY0, PY1,
                            SCALE_WIDE, SCALE_ZOOM, fg_ratio, fp_val,
                            f_val, g_val, plot_px, state_at)

# 1) 0/0 与导数
assert abs(f_val(1.0)) < 1e-12 and abs(g_val(1.0)) < 1e-12
assert abs(fp_val(1.0) - 0.5) < 1e-12
print("f(1)=g(1)=0, f'(1)=0.500, g'(1)=1.000  OK")

# 2) 两条路径都收敛到 1/2
for x in (2.6, 2.0, 1.5, 1.2, 1.05, 1.01, 1.001):
    a, b = fg_ratio(x), fp_val(x)
    assert abs(a - 0.5) < 0.2 and abs(b - 0.5) < 0.2
    assert abs(a - 1.0 / (math.sqrt(x) + 1.0)) < 1e-12
    print(f"x={x:6.3f}  f/g={a:.6f}  f'/g'={b:.6f}  有理化={1/(math.sqrt(x)+1):.6f}")
assert abs(fg_ratio(1.0) - 0.5) < 1e-12
print("f/g 与 f'/g' 同收敛于 1/2，且与有理化恒等式一致  OK")

# 3) 时间轴连续、单调、无越界
assert abs(PHASES[0][1]) < 1e-9
assert abs(PHASES[-1][2] - DURATION) < 1e-9
for a, b in zip(PHASES, PHASES[1:]):
    assert abs(a[2] - b[1]) < 1e-9
for t in np.linspace(0, DURATION, 641):
    ph, x, scale, cx, cy, ta, fg, fp = state_at(float(t))
    assert ph in dict((p[0], 1) for p in PHASES)
    assert 1.0 <= x <= 2.61 and SCALE_WIDE - 1e-9 <= scale <= SCALE_ZOOM + 1e-9
    assert -1e-9 <= ta <= 1.0 + 1e-9
    q = plot_px(1.0, 0.0, scale, cx, cy)
    assert PX0 + 20 < q[0] < PX1 - 20 and PY0 + 20 < q[1] < PY1 - 20
print(f"时间轴连续，游标/放大/切线全程在画幅内，总时长 {DURATION}s  OK")

# 4) 关键阶段读数
for t, want_phase in ((0.5, "intro"), (4.0, "approach"), (8.5, "zoom"),
                      (12.0, "tangent"), (16.5, "equation"), (20.0, "final")):
    ph, x, scale, cx, cy, ta, fg, fp = state_at(t)
    assert ph == want_phase, (t, ph)
    print(f"t={t:5.1f}s  phase={ph:9s}  x={x:.3f}  scale={scale:.0f}  "
          f"f/g={fg:.3f}  f'/g'={fp:.3f}  tan={ta:.2f}")
print("预检全部通过")
