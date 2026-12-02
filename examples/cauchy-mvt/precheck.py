"""数值预检：柯西中值点、割线一致性、时间轴、投影边界与公式宽度。"""
from fractions import Fraction

import numpy as np
from PIL import Image

import cauchy_mvt_scene as m

# 1) 精确分数核对：3/7 = 2/(3c) => c = 14/9
assert m._K_FRAC == Fraction(3, 7)
assert m._C_FRAC == Fraction(14, 9)
assert Fraction(2, 1) / (3 * m._C_FRAC) == m._K_FRAC
assert Fraction(1) < m._C_FRAC < Fraction(2)
assert abs(m.hratio(m.C_STAR) - m.K_MEAN) < 1e-12
print(f"k = {m.K_MEAN:.6f}, c* = {m.C_STAR:.6f}, "
      f"h(c*) - k = {m.hratio(m.C_STAR) - m.K_MEAN:.2e}  ✓")

# 2) 端点割线两点式一致
for x in np.linspace(m.A, m.B, 21):
    g, f = m.gval(x), m.fval(x)
    y = m.fval(m.A) + m.K_MEAN * (g - m.gval(m.A))
    assert abs(y - (m.fval(m.A) + (m.fval(m.B) - m.fval(m.A))
                    * (g - m.gval(m.A)) / (m.gval(m.B) - m.gval(m.A)))) < 1e-12
print("割线两点式与 Δf/Δg = 3/7 一致  ✓")

# 3) 时间轴连续
assert abs(m.PHASES[0][1]) < 1e-9
assert abs(m.PHASES[-1][2] - m.DURATION) < 1e-9
for a, b in zip(m.PHASES, m.PHASES[1:]):
    assert abs(a[2] - b[1]) < 1e-9
print(f"时间轴阶段连续，总时长 {m.DURATION}s  ✓")

# 4) 整段滑动中，切线与导数游标都落在面板内
for c in np.linspace(m.A, m.B, 61):
    pts = m.tangent_points(float(c))
    assert len(pts) > 2, c
    assert all(m.LX0 - 1 <= p[0] <= m.LX1 + 1 and
               m.LY0 - 1 <= p[1] <= m.LY1 + 1 for p in pts), c
    q = m.right_px(float(c), m.hratio(float(c)))
    assert m.RX0 - 1 <= q[0] <= m.RX1 + 1 and m.RY0 - 1 <= q[1] <= m.RY1 + 1, (c, q)
print("切线与导数比游标全程落在画布内  ✓")

# 5) 公式 PNG 生成成功且宽度不溢出画幅（frame_width=8，留 0.3 边距）
for expr, name, height in m.FORMULA_SPECS:
    im = m._math_img(expr, 27, m.C_FORMULA)
    p = m.FORMULA_DIR / f"cauchy_{name}.png"
    im.save(p)
    w_units = im.width / im.height * height
    assert w_units < 7.6, (name, w_units)
    print(f"  {p.name}: {im.width}x{im.height}, 显示高 {height}, "
          f"显示宽 {w_units:.2f} 单位  ✓")

print("预检通过")
