#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""张成空间与线性相关 数值预检：张成面参数化、共线塌缩、行列式、投影边界。"""
import numpy as np

AX = 1.30
BX = 1.10
BZ = 0.55
ok = []


def check(name, cond, detail=""):
    ok.append(bool(cond))
    print(("PASS" if cond else "FAIL"), name, detail)


def a_vec():
    return np.array([AX, 0.0, 0.0])


def b_vec(deg):
    th = np.deg2rad(deg)
    return BX * np.array([np.cos(th), np.sin(th), BZ * np.sin(th)])


A = a_vec()
# 线性无关时张成平面法线（方向恒定，随 sinθ 缩放的是张开面积）
for deg in (78.0, 60.0, 40.0, 20.0, 3.0):
    b = b_vec(deg)
    n = np.cross(A, b)
    check("normal nonzero deg=%.0f" % deg, np.linalg.norm(n) > 1e-8,
          "|n|=%.4f" % np.linalg.norm(n))
    check("normal ⟂ a,b deg=%.0f" % deg,
          abs(n @ A) < 1e-12 and abs(n @ b) < 1e-12)

# 行列式 / 张开面积随 θ→0 归零；θ=78 时饱满
def det2(deg):
    b = b_vec(deg)
    return AX * b[1] - 0.0 * b[0]  # det[[a,b]] 在 xy 平面

d78, d3 = det2(78.0), det2(3.0)
check("det large at 78deg", d78 > 1.3, "det=%.4f" % d78)
check("det small at 3deg", d3 < 0.10, "det=%.4f" % d3)
check("area ∝ sinθ", np.isclose(det2(30.0) / det2(90.0), np.sin(np.deg2rad(30.0)), atol=1e-9),
      "%.5f" % (det2(30.0) / det2(90.0)))

# 共线判定：θ→0 时 b 平行 a
b0 = b_vec(0.0)
check("b(0) parallel a", np.allclose(np.cross(A, b0), 0), "b0=%s" % b0)
check("b(0) normalized dir +x", b0[0] > 0 and abs(b0[1]) < 1e-12 and abs(b0[2]) < 1e-12)

# 张成面采样是否落在合理世界范围（s,t ∈ [-1,1]）
S = np.linspace(-1.0, 1.0, 9)
T = np.linspace(-1.0, 1.0, 9)
SS, TT = np.meshgrid(S, T, indexing="ij")
for deg in (78.0, 45.0, 3.0):
    b = b_vec(deg)
    P = SS[..., None] * A + TT[..., None] * b
    check("span patch finite deg=%.0f" % deg, np.all(np.isfinite(P)))
    check("span patch origin included deg=%.0f" % deg,
          np.min(np.linalg.norm(P, axis=-1)) < 1e-9)

# 琥珀等值圈：参数 (ρ cosψ, ρ sinψ) → ρ(cosψ a + sinψ b)，始终在片内 (ρ<=1)
psi = np.linspace(0, 2 * np.pi, 97)
b = b_vec(78.0)
for rho in (0.25, 0.5, 0.75, 1.0):
    s = rho * np.cos(psi)
    t = rho * np.sin(psi)
    Q = s[:, None] * A + t[:, None] * b
    check("iso-ring inside patch rho=%.2f" % rho,
          np.max(np.abs(s)) <= rho + 1e-12 and np.max(np.abs(t)) <= rho + 1e-12
          and np.all(np.isfinite(Q)))

# 投影范围（旋转 6.3°/s，22s 内若干时刻；张成角随阶段变化）
cx, cy, scale = 540.0, 600.0, 175.0
Sf = np.linspace(-1.0, 1.0, 25)
Tf = np.linspace(-1.0, 1.0, 25)
SSf, TTf = np.meshgrid(Sf, Tf, indexing="ij")


def theta_at(t):
    def sm(x):
        x = float(np.clip(x, 0, 1))
        return x * x * (3 - 2 * x)
    if t < 8:
        return 78.0
    if t < 13:
        return 78.0 - 53.0 * sm((t - 8) / 5.0)
    if t < 17.5:
        return 25.0 - 22.0 * sm((t - 13) / 4.5)
    return 3.0 + 3.0 * sm((t - 17.5) / 2.0)


for t in (0.0, 4.0, 8.0, 10.5, 13.0, 15.0, 17.5, 20.0, 22.0):
    deg = theta_at(t)
    phi = np.deg2rad(55.0 + 6.3 * t)
    b = b_vec(deg)
    P = SSf[..., None] * A + TTf[..., None] * b
    ca, sa = np.cos(phi), np.sin(phi)
    Xr = P[..., 0] * ca - P[..., 1] * sa
    Yr = P[..., 0] * sa + P[..., 1] * ca
    px = cx + Xr * scale
    py = cy - P[..., 2] * scale * 0.92 + Yr * scale * 0.38
    within = px.min() > 110 and px.max() < 970 and py.min() > 210 and py.max() < 970
    check("projection deg=%.1f t=%.1f" % (deg, t), within,
          "x[%.0f,%.0f] y[%.0f,%.0f]" % (px.min(), px.max(), py.min(), py.max()))

print("TOTAL %d/%d" % (sum(ok), len(ok)))
raise SystemExit(0 if all(ok) else 1)
