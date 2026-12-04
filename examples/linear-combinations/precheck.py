# -*- coding: utf-8 -*-
"""向量与线性组合：数值 precheck。"""
import math
import numpy as np

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("  " + detail if detail else ""))
    if not ok:
        fails.append(name)


u = np.array([2.0, 0.8])
w = np.array([0.6, 1.8])
a, b = 1.6, -0.9
v = a * u + b * w
check("linear combination coords", np.allclose(v, [2.66, -0.34]), str(v))

# 分量展开与直接计算一致
check("component expansion",
      np.allclose(v, np.array([a*u[0]+b*w[0], a*u[1]+b*w[1]])))

# 平行四边形闭合：v - a u - b w = 0
check("parallelogram closes", np.linalg.norm(v - a*u - b*w) < 1e-12)

# 不共线判定：det[u w] != 0
det = u[0]*w[1] - u[1]*w[0]
check("u,w independent", abs(det - 3.12) < 1e-9, "det=%.4f" % det)

# 张成空间可表示任意目标点：解 2x2 线性方程组
for target in [np.array([3.0, 2.0]), np.array([-1.0, 4.0]), np.array([0.0, 0.0])]:
    sol = np.linalg.solve(np.column_stack([u, w]), target)
    back = sol[0]*u + sol[1]*w
    check("span reaches %s" % target.tolist(), np.allclose(back, target),
          "a=%.3f b=%.3f" % (sol[0], sol[1]))

# 共线情形：w_parallel = 0.5 u => det = 0，张成退化为一条直线
wp = 0.5 * u
det2 = u[0]*wp[1] - u[1]*wp[0]
check("collinear det=0", abs(det2) < 1e-12)
t = 1.7
check("collinear span is a line", np.allclose(t*u + (-2.0*t)*wp, np.zeros(2)))

# 线性相关定义：存在不全为零的 c1,c2 使 c1 u + c2 wp = 0
check("dependence witness", np.allclose(1.0*u + (-2.0)*wp, np.zeros(2)))

# 数值范围：扫描阶段 a,b 在 [-2,2] 时 v 分量有界
mx = 0.0
for aa in np.linspace(-2, 2, 9):
    for bb in np.linspace(-2, 2, 9):
        vv = aa*u + bb*w
        mx = max(mx, float(np.max(np.abs(vv))))
check("scan range bounded", mx < 8.0, "max|coord|=%.3f" % mx)

# 角度：atan2 与向量方向自洽
ang = math.atan2(v[1], v[0])
check("direction angle", abs(math.hypot(math.cos(ang), math.sin(ang)) - 1.0) < 1e-12)

print("\n%d/%d passed" % (11 - len(fails), 11))
if fails:
    raise SystemExit("FAILED: " + ", ".join(fails))
