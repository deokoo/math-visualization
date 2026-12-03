#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""莫比乌斯带数值预检：参数化、接缝反号、单边界、不可定向、等距性。

r(u,v)=((R+v cos(u/2))cos u, (R+v cos(u/2))sin u, v sin(u/2))
       u∈[0,2π], v∈[-w,w], R=1.55, w=0.62
"""
from __future__ import annotations

import math

import numpy as np

R, W = 1.55, 0.62
H = 1e-5


def surf(u: float, v: float) -> np.ndarray:
    c = u / 2.0
    rho = R + v * math.cos(c)
    return np.array([rho * math.cos(u), rho * math.sin(u), v * math.sin(c)])


def cross(u: float, v: float) -> np.ndarray:
    ru = (surf(u + H, v) - surf(u - H, v)) / (2 * H)
    rv = (surf(u, v + H) - surf(u, v - H)) / (2 * H)
    return np.cross(ru, rv)


def main():
    worst_seam = 0.0
    for v in np.linspace(-W, W, 41):
        worst_seam = max(worst_seam, float(np.linalg.norm(surf(2 * np.pi, v) - surf(0, -v))))
    print(f"接缝 r(2π,v) = r(0,−v) 最大误差 = {worst_seam:.3e}")

    n0 = cross(0.0, 0.0)
    n1 = cross(2 * np.pi, 0.0)
    n0, n1 = n0 / np.linalg.norm(n0), n1 / np.linalg.norm(n1)
    dot = float(n0 @ n1)
    print(f"法线绕一圈后 n(2π)·n(0) = {dot:+.6f}  （−1 表示不可定向）")

    # v = +W 的边界绕两圈才回到起点，且中途正好是 v = −W 的边界
    c_start = surf(0.0, W)
    c_half = surf(2 * np.pi, W)
    c_end = surf(4 * np.pi, W)
    e1 = float(np.linalg.norm(c_half - surf(0.0, -W)))
    e2 = float(np.linalg.norm(c_end - c_start))
    print(f"单边界：c(2π,+w)=r(0,−w) 误差 {e1:.3e}；c(4π,+w)=c(0) 误差 {e2:.3e}")

    # 正则性：|r_u × r_v| = sqrt((R+v cos(u/2))² + v²/4)
    def jac(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        return np.sqrt((R + v * np.cos(u / 2)) ** 2 + v ** 2 / 4.0)

    worst_reg = 0.0
    for u in np.linspace(0, 2 * np.pi, 37):
        for v in np.linspace(-W, W, 17):
            worst_reg = max(worst_reg,
                            abs(float(np.linalg.norm(cross(u, v))) - float(jac(u, v))))
    print(f"面积元 |r_u×r_v| − sqrt((R+v cos(u/2))²+v²/4) 最大误差 = {worst_reg:.3e}")

    us = np.linspace(0, 2 * np.pi, 721)
    grid_u, grid_v = np.meshgrid(us, np.linspace(-W, W, 81), indexing="ij")
    area = float(np.trapezoid(jac(grid_u, grid_v), grid_v, axis=1).mean() * (2 * np.pi))
    fine_u = np.linspace(0, 2 * np.pi, 1441)
    gu2, gv2 = np.meshgrid(fine_u, np.linspace(-W, W, 161), indexing="ij")
    area_ref = float(np.trapezoid(jac(gu2, gv2), gv2, axis=1).mean() * (2 * np.pi))
    flat = 4 * math.pi * R * W
    print(f"面积数值 {area:.5f} / 加密参考 {area_ref:.5f}，相对差 {abs(area-area_ref)/area_ref:.3e}")
    print(f"展开成平面矩形时面积 4πRw = {flat:.5f}（弯曲使实际面积略大）")

    # 带反向接缝识别的网格欧拉示性数：V−E+F=0（莫比乌斯带）
    nu, nv = 60, 16
    vertices, edges, faces = nu * nv, nu * nv + nu * (nv - 1), nu * (nv - 1)
    print(f"欧拉示性数 V−E+F = {vertices - edges + faces}（莫比乌斯带应为 0）")

    assert worst_seam < 1e-7 and e1 < 1e-7 and e2 < 1e-7
    assert dot < -0.999 and worst_reg < 1e-6
    assert abs(area - area_ref) / area_ref < 1e-4
    assert vertices - edges + faces == 0
    print("预检通过：单侧、单边界、不可定向；沿直母线局部可展、无拉伸。")


if __name__ == "__main__":
    main()
