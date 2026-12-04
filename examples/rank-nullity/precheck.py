#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""秩-零化度场景数值预检：核、像、奇异值、柱面参数化与投影边界。"""
import numpy as np

A = np.array([[1.0, 1.0, 0.0], [0.0, 1.0, 1.0]])
K = np.array([-1.0, 1.0, -1.0]) / np.sqrt(3.0)
E1 = np.array([1.0, 0.0, -1.0]) / np.sqrt(2.0)
E2 = np.array([-1.0, -2.0, -1.0]) / np.sqrt(6.0)
ok = []


def check(name, cond, detail=""):
    ok.append(bool(cond))
    print(("PASS" if cond else "FAIL"), name, detail)


check("rank A = 2", np.linalg.matrix_rank(A) == 2)
check("A*kernel = 0", np.allclose(A @ K, 0), str(A @ K))
check("basis orthonormal", np.allclose(np.array([K, E1, E2]) @ np.array([K, E1, E2]).T, np.eye(3)))
check("E1,E2 orthogonal to kernel", abs(K @ E1) < 1e-12 and abs(K @ E2) < 1e-12)
AE1, AE2 = A @ E1, A @ E2
check("singular basis orthogonal", abs(AE1 @ AE2) < 1e-12,
      "Ae1=%s Ae2=%s" % (AE1, AE2))
s1, s2 = np.linalg.norm(AE2), np.linalg.norm(AE1)
check("singular values sqrt3,1", np.isclose(s1, np.sqrt(3)) and np.isclose(s2, 1.0),
      "%.5f, %.5f" % (s1, s2))

th = np.linspace(0, 2 * np.pi, 241, endpoint=False)
rho = 1.0 / np.sqrt(np.cos(th) ** 2 + 3.0 * np.sin(th) ** 2)
P = rho[:, None] * (np.cos(th)[:, None] * E1 + np.sin(th)[:, None] * E2)
q = np.einsum("ij,ij->i", P @ A.T, P @ A.T)
check("cylinder level q=1", np.max(np.abs(q - 1.0)) < 1e-10, "maxerr %.2e" % np.max(np.abs(q - 1)))
S = np.linspace(-1.4, 1.4, 21)
X = P[:, None, :] + S[None, :, None] * K
qq = np.einsum("ijk,ijk->ij", X @ A.T, X @ A.T)
check("full cylinder level q=1", np.max(np.abs(qq - 1.0)) < 1e-10)
check("kernel shift leaves image fixed", np.allclose((P[0] + 3.1 * K) @ A.T, P[0] @ A.T))
check("singular values svd", np.allclose(np.linalg.svd(A)[1], [np.sqrt(3), 1]))

# 投影范围（旋转 6.3°/s，取 22s 内若干时刻）
cx, cy, scale = 540.0, 595.0, 205.0
for t in (0.0, 5.0, 11.0, 17.0, 22.0):
    phi = np.deg2rad(6.3 * t)
    Xr = X[..., 0] * np.cos(phi) - X[..., 1] * np.sin(phi)
    Yr = X[..., 0] * np.sin(phi) + X[..., 1] * np.cos(phi)
    px = cx + Xr * scale
    py = cy - X[..., 2] * scale * 0.92 + Yr * scale * 0.38
    within = px.min() > 140 and px.max() < 940 and py.min() > 220 and py.max() < 960
    check("projection bounds t=%.0f" % t, within,
          "x[%.0f,%.0f] y[%.0f,%.0f]" % (px.min(), px.max(), py.min(), py.max()))

print("TOTAL %d/%d" % (sum(ok), len(ok)))
raise SystemExit(0 if all(ok) else 1)
