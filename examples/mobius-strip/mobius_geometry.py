#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""莫比乌斯带的参数化与投影（风格 B · 实心曲面复刻的几何内核）。"""
from __future__ import annotations

import math

import numpy as np

R = 1.55
W = 0.62
NU = 57                       # u = 0 .. 2π（开口纸带，扭转完成后两端重合）
NV = 22                       # v = -W .. W
TILT = 0.42
SZ_FACTOR = 1.85

US = np.linspace(0.0, 2 * math.pi, NU)
VS = np.linspace(-W, W, NV)


def twist_q(t: float) -> float:
    """0→1：纸带从平环扭成莫比乌斯带（0~4s 成型）。"""
    x = float(np.clip(t / 3.6, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


def rot_angle(t: float) -> float:
    """持续 6.3°/s，末段缓停。"""
    if t <= 20.0:
        return -0.42 + 0.11 * t
    e = float(np.clip((t - 20.0) / 1.4, 0.0, 1.0))
    e = e * e * (3 - 2 * e)
    return -0.42 + 0.11 * (20.0 + 1.4 * e)


def surf(u, v, q: float = 1.0):
    """r(u,v)=((R+v cos(qu/2))cos u, (R+v cos(qu/2))sin u, v sin(qu/2))。"""
    u = np.asarray(u, dtype=float)
    v = np.asarray(v, dtype=float)
    h = q * u / 2.0
    rho = R + v * np.cos(h)
    return np.stack((rho * np.cos(u), rho * np.sin(u), v * np.sin(h)), axis=-1)


def normal(u, v, q: float = 1.0):
    """解析法线：圆柱基底分量 (ρ sin h, q v / 2, −ρ cos h)。"""
    u = np.asarray(u, dtype=float)
    v = np.asarray(v, dtype=float)
    h = q * u / 2.0
    rho = R + v * np.cos(h)
    a = rho * np.sin(h)
    b = q * v / 2.0
    c = -rho * np.cos(h)
    n = np.stack((a * np.cos(u) - b * np.sin(u),
                  a * np.sin(u) + b * np.cos(u), c), axis=-1)
    return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)


def make_projector(cx: float, cy: float, width: float, t: float):
    """返回把世界坐标/参数坐标投到屏幕的闭包。"""
    ang = rot_angle(t)
    ca, sa = math.cos(ang), math.sin(ang)
    s = width / (2 * (R + W))
    sz = SZ_FACTOR * s

    def from_xyz(P: np.ndarray):
        X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
        Xr = X * ca - Y * sa
        Yr = X * sa + Y * ca
        x = cx + Xr * s
        y = cy - Z * sz + Yr * s * TILT
        depth = Yr + 0.42 * Z
        return x, y, depth

    def from_uv(u, v, q: float = 1.0):
        return from_xyz(surf(u, v, q))

    return from_xyz, from_uv, (ca, sa, s, sz)


def contour_segments(levels: int = 9):
    """在 (u,v) 参数域做 marching squares，预计算等高线线段。"""
    segs = []
    for k in range(1, levels + 1):
        level = -W + 2 * W * k / (levels + 1)
        for i in range(NU - 1):
            u0, u1 = US[i], US[i + 1]
            for j in range(NV - 1):
                v0, v1 = VS[j], VS[j + 1]
                z00 = v0 * math.sin(u0 / 2)
                z10 = v1 * math.sin(u0 / 2)
                z11 = v1 * math.sin(u1 / 2)
                z01 = v0 * math.sin(u1 / 2)
                zs = (z00, z10, z11, z01)
                pts = []
                corners = ((u0, v0), (u0, v1), (u1, v1), (u1, v0))
                for e in range(4):
                    a, b = e, (e + 1) % 4
                    za, zb = zs[a], zs[b]
                    if (za <= level < zb) or (zb <= level < za):
                        f = (level - za) / (zb - za)
                        ua, va = corners[a]
                        ub, vb = corners[b]
                        pts.append((ua + f * (ub - ua), va + f * (vb - va)))
                for m in range(0, len(pts) - 1, 2):
                    segs.append((k, pts[m], pts[m + 1]))
    return segs


CONTOURS = contour_segments()
