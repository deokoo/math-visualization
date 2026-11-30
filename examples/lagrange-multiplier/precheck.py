"""数值预检：相切条件、λ 符号、阶段时间轴与投影边界。"""
import math

import numpy as np

from lagrange_scene import (DURATION, PHASES, SPAN, SCALE_PX, PCX, PCY,
                            plot_px, state_at, theta_deg)

# 1) 两个极值点：∇f=λ∇g、λ=±1/2、f=±1/2
for deg, want_c, want_lam in ((45.0, 0.5, 0.5), (-45.0, -0.5, -0.5),
                              (135.0, -0.5, -0.5), (225.0, 0.5, 0.5)):
    r = math.radians(deg)
    x, y = math.cos(r), math.sin(r)
    gf = np.array([y, x])
    gg = np.array([2 * x, 2 * y])
    cos_phi = float(np.dot(gf, gg) / (np.linalg.norm(gf) * np.linalg.norm(gg)))
    assert abs(x * y - want_c) < 1e-12
    assert abs(cos_phi - 2 * x * y) < 1e-12
    assert abs(cos_phi - abs(want_c * 2) * (1 if want_lam > 0 else -1)) < 1e-12
    print(f"theta={deg:6.1f}  xy={x*y:+.6f}  cos(phi)={cos_phi:+.6f}  lambda={want_lam:+.1f}  OK")
print("∇f=λ∇g 与 λ=±1/2 的对应关系成立  OK")

# 2) 时间轴连续、θ 全程在 [-45°,45°] 内
assert abs(PHASES[0][1]) < 1e-9
assert abs(PHASES[-1][2] - DURATION) < 1e-9
for a, b in zip(PHASES, PHASES[1:]):
    assert abs(a[2] - b[1]) < 1e-9
for t in np.linspace(0, DURATION, 501):
    th = theta_deg(float(t))
    assert -45.0001 <= th <= 45.0001, (t, th)
    _, x, y, c, phi, _, _ = state_at(float(t))
    assert abs(x * x + y * y - 1.0) < 1e-12
    assert abs(c - 0.5 * math.sin(math.radians(2 * th))) < 1e-12
    assert -1e-9 <= phi <= 180.0 + 1e-9
print(f"时间轴连续，theta 全程在 [-45°,45°]，P 始终在单位圆上，总时长 {DURATION}s  OK")

# 3) 关键帧数值：P 对齐时读数应为 ±0.500 / 0.0° 或 180.0°
for t, want_c, want_phi in ((12.0, 0.5, 0.0), (20.0, -0.5, 180.0)):
    _, x, y, c, phi, lam, al = state_at(t)
    assert abs(c - want_c) < 1e-3, (t, c)
    assert abs(phi - want_phi) < 1e-2, (t, phi)
    assert al > 0.9999 and lam is not None
    print(f"t={t:4.1f}s  c={c:+.4f}  phi={phi:6.1f}°  lambda={lam:+.3f}  OK")

# 4) 投影边界：单位圆与四象限接触点留在绘图框内
for deg in range(0, 360, 15):
    r = math.radians(deg)
    px, py = plot_px(math.cos(r), math.sin(r))
    assert PCX - 260 <= px <= PCX + 260 and PCY - 260 <= py <= PCY + 260, (deg, px, py)
assert abs(SCALE_PX - 250.0) < 1e-9
print("投影边界检查通过，单位圆半径 250px 且未溢出面板  OK")
print("预检全部通过")
