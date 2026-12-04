#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数值 precheck：特征值与特征向量公式链核对。"""
import numpy as np

A = np.array([[2.0, 1.0], [1.0, 2.0]])
w, V = np.linalg.eigh(A)

def check(name, cond, detail=""):
    print(("PASS" if cond else "FAIL"), name, detail)
    assert cond, name

# eigenvalues 3, 1
check("eigenvalues", np.allclose(np.sort(w), [1.0, 3.0]), f"w={np.sort(w)}")
i3, i1 = int(np.argmax(w)), int(np.argmin(w))
v3, v1 = V[:, i3], V[:, i1]
check("lambda=3 eigenvector", np.allclose(A @ v3, 3 * v3), f"v3={np.round(v3,4)}")
check("lambda=1 eigenvector", np.allclose(A @ v1, 1 * v1), f"v1={np.round(v1,4)}")

# det(A - lambda I) = (2-l)^2 - 1 = l^2 - 4l + 3
for lam in np.linspace(0, 4.5, 10):
    det = np.linalg.det(A - lam * np.eye(2))
    check(f"char poly l={lam:.2f}", abs(det - (lam**2 - 4*lam + 3)) < 1e-9, f"{det:.4f}")
check("root 1", abs(np.linalg.det(A - 1*np.eye(2))) < 1e-9)
check("root 3", abs(np.linalg.det(A - 3*np.eye(2))) < 1e-9)

# generic vector rotates; eigenvector stays on same ray
for theta in [0.3, 0.8, 1.2, 2.0]:
    v = np.array([np.cos(theta), np.sin(theta)])
    av = A @ v
    cross = v[0]*av[1] - v[1]*av[0]
    check(f"generic rotates theta={theta}", abs(cross) > 1e-3, f"cross={cross:.4f}")
for v in [v3, v1, -v3, -v1]:
    av = A @ v
    cross = v[0]*av[1] - v[1]*av[0]
    check("eigenvector no rotation", abs(cross) < 1e-9, f"cross={cross:.2e}")

# angle of v3 is 45deg, v1 is -45deg (or 135)
check("v3 angle 45", abs(abs(np.degrees(np.arctan2(v3[1], v3[0]))) - 45) < 1e-6)
check("v1 angle 135/45", abs(abs(np.degrees(np.arctan2(v1[1], v1[0]))) - 135) < 1e-6 or
      abs(abs(np.degrees(np.arctan2(v1[1], v1[0]))) - 45) < 1e-6)

# trace = sum of eigenvalues, det = product
check("trace", abs(np.trace(A) - (3+1)) < 1e-9)
check("det product", abs(np.linalg.det(A) - 3*1) < 1e-9)
print("ALL PRECHECK PASS")
