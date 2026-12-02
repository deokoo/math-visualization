#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""悬链面 catenoid 数值预检：H≈0、κ1=-κ2、κ=1/(a cosh²(z/a))。

参数化 (θ, z)： r(θ,z) = (a cosh(z/a) cosθ, a cosh(z/a) sinθ, z)。
用中心差分求第一/第二基本形式，再解形状算子特征值。
"""
from __future__ import annotations

import math

import numpy as np

A = 1.0
H = 1e-4


def surf(th: float, z: float) -> np.ndarray:
    c = A * math.cosh(z / A)
    return np.array([c * math.cos(th), c * math.sin(th), z])


def derivs(th: float, z: float):
    r_t = (surf(th + H, z) - surf(th - H, z)) / (2 * H)
    r_z = (surf(th, z + H) - surf(th, z - H)) / (2 * H)
    r_tt = (surf(th + H, z) - 2 * surf(th, z) + surf(th - H, z)) / (H * H)
    r_tz = (surf(th + H, z + H) - surf(th + H, z - H)
            - surf(th - H, z + H) + surf(th - H, z - H)) / (4 * H * H)
    r_zz = (surf(th, z + H) - 2 * surf(th, z) + surf(th, z - H)) / (H * H)
    return r_t, r_z, r_tt, r_tz, r_zz


def curvatures(th: float, z: float):
    r_t, r_z, r_tt, r_tz, r_zz = derivs(th, z)
    cross = np.cross(r_t, r_z)
    n = cross / np.linalg.norm(cross)
    E, F, G = r_t @ r_t, r_t @ r_z, r_z @ r_z
    L, M, N = n @ r_tt, n @ r_tz, n @ r_zz
    I = np.array([[E, F], [F, G]])
    II = np.array([[L, M], [M, N]])
    k = np.linalg.eigvals(np.linalg.solve(I, II))
    k = np.sort(k.real)[::-1]
    return float(k[0]), float(k[1])


def area(z0: float) -> float:
    """S = 2π a² ∫ cosh²(z/a) dz/a（数值积分）。"""
    zs = np.linspace(-z0, z0, 200001)
    return 2 * math.pi * A * A * float(np.trapezoid(np.cosh(zs / A) ** 2 / A, zs))


def main():
    print("悬链面数值预检  a =", A)
    print(f"{'theta':>7} {'z':>6} {'k1':>11} {'k2':>11} {'H':>11} {'1/(a cosh^2)':>14}")
    worst_h = worst_pair = worst_exact = 0.0
    for th in (0.0, 0.7, 1.9, 3.4, 5.1):
        for z in (-1.5, -0.6, 0.0, 0.6, 1.5):
            k1, k2 = curvatures(th, z)
            hm = 0.5 * (k1 + k2)
            exact = 1.0 / (A * math.cosh(z / A) ** 2)
            worst_h = max(worst_h, abs(hm))
            worst_pair = max(worst_pair, abs(k1 + k2))
            worst_exact = max(worst_exact, abs(max(abs(k1), abs(k2)) - exact))
            print(f"{th:7.2f} {z:6.2f} {k1:11.6f} {k2:11.6f} {hm:11.3e} {exact:14.6f}")
    s = area(1.5)
    print(f"\nS(z0=1.5) = {s:.5f}   解析值 = "
          f"{math.pi * (2 * 1.5 + math.sinh(3.0)):.5f}")
    print(f"最大 |H|           = {worst_h:.3e}")
    print(f"最大 |k1 + k2|     = {worst_pair:.3e}")
    print(f"最大 |k| - 精确值   = {worst_exact:.3e}")
    assert worst_h < 1e-3, "平均曲率不为零"
    assert worst_pair < 1e-3, "两主曲率不相反"
    assert worst_exact < 1e-3, "主曲率与解析式不符"
    print("预检通过：H≈0，κ1=-κ2，κ=1/(a cosh²(z/a))。")


if __name__ == "__main__":
    main()
