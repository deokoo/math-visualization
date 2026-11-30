"""预检：海森判别数学条件、时间轴连续性与公式/关键帧。"""
from pathlib import Path

import numpy as np

from hessian_scene import (DURATION, PHASES, NARR, FORMULAS, F_CHAIN,
                           RES_W, RES_H, phase_info, render_frame, layout, z_value)

# 1) 原点处三类驻点的二阶判别（D = f_xx f_yy - f_xy²）
h = 0.01
for kind, sign in (("min", 1), ("max", -1), ("saddle", -1)):
    fxx = (z_value(kind, h, 0.0, 5.0) - 2 * z_value(kind, 0.0, 0.0, 5.0)
           + z_value(kind, -h, 0.0, 5.0)) / h ** 2
    fyy = (z_value(kind, 0.0, h, 5.0) - 2 * z_value(kind, 0.0, 0.0, 5.0)
           + z_value(kind, 0.0, -h, 5.0)) / h ** 2
    fxy = (z_value(kind, h, h, 5.0) - z_value(kind, h, -h, 5.0)
           - z_value(kind, -h, h, 5.0) + z_value(kind, -h, -h, 5.0)) / (4 * h ** 2)
    D = fxx * fyy - fxy ** 2
    print(f"{kind:7s}: fxx={fxx:+.2f} fyy={fyy:+.2f} fxy={fxy:+.2e} D={D:+.3f}")
    assert D > 0 if kind in ("min", "max") else D < 0
    if kind == "min":
        assert fxx > 0
    if kind == "max":
        assert fxx < 0
print("三类驻点判别（极小 D>0/fxx>0、极大 D>0/fxx<0、鞍点 D<0）  OK")

# 2) 时间轴连续、讲述行覆盖全部阶段、布局 0→1→0
assert abs(PHASES[0][1]) < 1e-9 and abs(PHASES[-1][2] - DURATION) < 1e-9
for a, b in zip(PHASES, PHASES[1:]):
    assert abs(a[2] - b[1]) < 1e-9
zoom_names = {n[0] for n in NARR}
for name, t0, t1 in PHASES:
    key = name.replace("zoom_", "").replace("unzoom", "trio2")
    assert key in zoom_names, (name, key)
for t in np.linspace(0, DURATION, 261):
    name, prog = phase_info(float(t))
    assert 0.0 <= prog <= 1.0
    for k, (cx, cy, w, h, al, n) in layout(float(t)).items():
        assert al >= -1e-9 and w > 0 and h > 0 and n >= 20
print(f"时间轴连续、讲述覆盖 {len(PHASES)} 阶段、布局合法，总时长 {DURATION}s  OK")

# 3) 公式 PNG 与关键帧渲染
for k, im in list(FORMULAS.items()) + [("chain", F_CHAIN)]:
    assert im.width > 20 and im.height > 10, (k, im.size)
    im.save(Path(__file__).resolve().parent / "formulas" / f"hessian_{k}.png")
for t in (0.5, 4.5, 7.0, 12.0, 17.0, 22.0):
    im = render_frame(t)
    assert im.size == (RES_W, RES_H)
    arr = np.asarray(im)
    assert arr.shape == (RES_H, RES_W, 4) and arr[0, 0, 3] == 255
print("公式 mathtext PNG 生成 + 6 张关键帧尺寸/背景  OK")
print("预检全部通过")
