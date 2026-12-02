#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数值预检：左端点黎曼和公式、收敛性、单调性、时间轴与镜头边界。"""
import math

import numpy as np

from riemann_scene import (DURATION, PHASES, PX0, PX1, PY0, PY1,
                           BASE_SX, BASE_SY, XCENTER, YCENTER, ZOOM_MAX,
                           TRUE_VALUE, f_val, riemann_sum, plot_px, state_at)

# 1) 闭式公式与直接求和一致
for n in (1, 2, 3, 4, 8, 16, 32, 64, 128, 1000):
    dx = 2.0 / n
    direct = dx * sum(float(f_val(i * dx)) for i in range(n))
    assert abs(direct - riemann_sum(n)) < 1e-9, (n, direct, riemann_sum(n))
print("闭式 S_n = 20/3 - 4/n + 4/(3n^2) 与直接求和逐项一致  OK")

# 2) 真值：∫_0^2 (x^2+2) dx = 8/3 + 4 = 20/3
exact = 8.0 / 3.0 + 4.0
assert abs(exact - TRUE_VALUE) < 1e-12
assert abs(TRUE_VALUE - 6.666666666666667) < 1e-12
print(f"∫_0^2 (x^2+2) dx = 20/3 = {TRUE_VALUE:.7f}  OK")

# 3) 收敛到 20/3，且单调递增、误差递减
vals = [riemann_sum(n) for n in (4, 8, 16, 32, 64, 128, 512, 4096)]
for a, b in zip(vals, vals[1:]):
    assert b > a
assert abs(vals[-1] - TRUE_VALUE) < 1e-3
assert abs(riemann_sum(1e9) - TRUE_VALUE) < 1e-8
print("S_n: " + "  ".join(f"{v:.4f}" for v in vals[:5]) + "  → 6.6667  单调递增  OK")
for n in (4, 8, 16, 32, 64):
    err = abs(TRUE_VALUE - riemann_sum(n))
    print(f"  n={n:3d}  S_n={riemann_sum(n):.6f}  误差={err:.6f}")

# 4) 时间轴连续、阶段覆盖、终值定格
assert abs(PHASES[0][1]) < 1e-9
assert abs(PHASES[-1][2] - DURATION) < 1e-9
for a, b in zip(PHASES, PHASES[1:]):
    assert abs(a[2] - b[1]) < 1e-9
for t in np.linspace(0, DURATION, 661):
    ph, layers, nd, s, err, zoom = state_at(float(t))
    assert ph in {p[0] for p in PHASES}
    assert 1.0 - 1e-9 <= zoom <= ZOOM_MAX + 1e-9
    for n, a in layers:
        assert n in (4, 8, 16, 32, 64) and -1e-9 <= a <= 1.0 + 1e-9
    # 画布上下界：区间端点与曲线在全景下均可见
    if abs(zoom - 1.0) < 1e-9:
        for xv in (0.0, 2.0):
            q = plot_px(xv, float(f_val(xv)), zoom)
            assert PX0 - 2 <= q[0] <= PX1 + 2 and PY0 - 2 <= q[1] <= PY1 + 2, (t, q)
print(f"时间轴连续，镜头缩放 1.00→{ZOOM_MAX:.2f}，全景端点均在画面内，总时长 {DURATION}s  OK")

# 5) 关键阶段读数
for t, want in ((0.5, "intro"), (3.5, "bars4"), (7.0, "bars8"),
                (11.0, "refine"), (15.0, "zoom"), (21.5, "final")):
    ph, layers, nd, s, err, zoom = state_at(t)
    assert ph == want, (t, ph)
    print(f"t={t:5.1f}s  phase={ph:7s}  n={nd:>3s}  "
          f"S_n={'—' if s is None else f'{s:.4f}':>6s}  zoom={zoom:.3f}")
ph, layers, nd, s, err, zoom = state_at(DURATION - 1.0 / 30.0)
assert abs(s - TRUE_VALUE) < 1e-9 and err == 0.0
print("终帧定格 S_n = 6.6667  OK")
print("预检全部通过")
