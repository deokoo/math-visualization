"""预检：数学条件、阶段时间轴、投影边界与公式 PNG。"""
import math
from pathlib import Path

import numpy as np

from laplace_trio_scene import (DURATION, PHASES, NARR, FORMULAS,
                                RES_W, RES_H, phase_info, render_frame,
                                smooth, z_value, zoom_weight)

# 1) Laplace 曲面的离散拉普拉斯算子应近似为 0
xs = np.linspace(-1.0, 1.0, 41)
h = xs[1] - xs[0]
lap = z_value("laplace", h, 0.0, 0.0) + z_value("laplace", -h, 0.0, 0.0) \
    + z_value("laplace", 0.0, h, 0.0) + z_value("laplace", 0.0, -h, 0.0) \
    - 4 * z_value("laplace", 0.0, 0.0, 0.0)
assert abs(lap) < 1e-12, lap
print(f"离散 ∇²(x²-y²) = {lap:.2e} ≈ 0  OK")

# 2) 热核峰值随时间单调下降；波动曲面随时间改变符号（振动）
peaks = [z_value("heat", 0.0, 0.0, t) for t in (0.0, 2.0, 4.0, 6.0)]
assert all(a > b for a, b in zip(peaks, peaks[1:])), peaks
vals = [z_value("wave", 0.5, 0.0, t) for t in np.linspace(0, 4, 81)]
assert min(vals) < 0 < max(vals)
print(f"热核峰值单调下降 {peaks[0]:.3f}→{peaks[-1]:.3f}，波动正负交替  OK")

# 3) 时间轴连续、讲述行覆盖全部阶段、缩放权重 0→1→0
assert abs(PHASES[0][1]) < 1e-9
assert abs(PHASES[-1][2] - DURATION) < 1e-9
for a, b in zip(PHASES, PHASES[1:]):
    assert abs(a[2] - b[1]) < 1e-9
assert {p[0] for p in PHASES} == {n[0] for n in NARR}
for t in np.linspace(0, DURATION, 301):
    name, prog = phase_info(float(t))
    assert 0.0 <= prog <= 1.0
    assert -1e-9 <= zoom_weight(float(t)) <= 1.0 + 1e-9
assert zoom_weight(0.0) == 0.0 and zoom_weight(5.0) == 1.0
assert zoom_weight(DURATION - 0.01) < 0.02
print(f"时间轴连续、讲述行覆盖 {len(PHASES)} 阶段、缩放权重 0→1→0，总时长 {DURATION}s  OK")

# 4) 公式 PNG 与关键帧渲染
for k, im in FORMULAS.items():
    assert im.width > 20 and im.height > 10, (k, im.size)
    im.save(Path(__file__).resolve().parent / "formulas" / f"lt_{k}.png")
print("三条公式 mathtext PNG 生成成功  OK")
for t in (0.5, 4.0, 9.0, 14.0, 20.5):
    im = render_frame(t)
    assert im.size == (RES_W, RES_H)
    arr = np.asarray(im)
    assert arr.shape == (RES_H, RES_W, 4)
    assert arr[0, 0, 3] == 255
print("关键帧渲染尺寸与背景正确  OK")
print("预检全部通过")
