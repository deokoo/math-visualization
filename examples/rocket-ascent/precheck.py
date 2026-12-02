#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""火箭发射动力学数值预检。

参考片模型：恒定推力 F=7.60 MN，起飞质量 m0=550 t，
质量流率 mdot=2.50 t/s，g=9.81 N/kg，垂直上升、忽略空气阻力。

  m(t)  = m0 - mdot*t
  W(t)  = m(t)*g                        (重力)
  a(t)  = F/m(t) - g                   (净加速度)
  v(t)  = (F/mdot)*ln(m0/m(t)) - g*t  (齐奥尔科夫斯基 + 重力损失)

有效排气速度 ve = F/mdot = 7.60e6 / 2500 = 3040 m/s。
参考片关键读数：T+47.6s: 431t / 4.23MN / 7.8 / 274
                 T+141s : 197t / 1.93MN / 28.8 / 1736
                 T+160s : 150t / 1.47MN / 40.9 / 2380 (熄火)
"""
from __future__ import annotations

import math

F = 7.60e6          # N
M0 = 550e3          # kg
MDOT = 2.50e3       # kg/s
G = 9.81            # m/s^2
VE = F / MDOT       # m/s
T_CUT = 160.0       # s

assert abs(VE - 3040.0) < 1e-9, VE


def mass(t):
    return M0 - MDOT * t


def weight(t):
    return mass(t) * G


def accel(t):
    return F / mass(t) - G


def speed(t):
    return VE * math.log(M0 / mass(t)) - G * t


def report(t):
    m = mass(t) / 1000.0
    w = weight(t) / 1e6
    a = accel(t)
    v = speed(t)
    return f"T+{t:6.1f}s | m={m:7.1f} t | mg={w:5.3f} MN | a={a:6.2f} m/s² | v={v:7.1f} m/s"


def main():
    print("ve =", VE, "m/s")
    print("-" * 78)
    for t in (0.0, 20.0, 38.0, 47.6, 80.0, 120.0, 141.0, 155.0, T_CUT):
        print(report(t))
    print("-" * 78)

    # 与参考片读数比对
    checks = [
        (47.6, 431.0, 4.23, 7.8, 274.0),
        (141.0, 197.0, 1.93, 28.8, 1736.0),
        (160.0, 150.0, 1.47, 40.9, 2380.0),
    ]
    for t, m_ref, w_ref, a_ref, v_ref in checks:
        m = mass(t) / 1000.0
        w = weight(t) / 1e6
        a = accel(t)
        v = speed(t)
        assert abs(m - m_ref) <= 1.0, (t, m, m_ref)
        assert abs(w - w_ref) <= 0.02, (t, w, w_ref)
        assert abs(a - a_ref) <= 0.2, (t, a, a_ref)
        assert abs(v - v_ref) <= 12.0, (t, v, v_ref)
        print(f"OK  T+{t}s  m {m:.1f}≈{m_ref}  mg {w:.3f}≈{w_ref}  "
              f"a {a:.2f}≈{a_ref}  v {v:.1f}≈{v_ref}")

    # 单调性 / 物理合理性
    assert accel(0) > 0, "起飞加速度必须为正"
    assert accel(T_CUT) > accel(0) * 9, "末段加速度应约为起飞 10 倍"
    assert speed(T_CUT) > 0
    ts = [i * 0.5 for i in range(int(T_CUT * 2) + 1)]
    aa = [accel(t) for t in ts]
    vv = [speed(t) for t in ts]
    mm = [mass(t) for t in ts]
    assert all(x < y for x, y in zip(aa, aa[1:])), "a 必须严格递增"
    assert all(x < y for x, y in zip(vv, vv[1:])), "v 必须严格递增"
    assert all(x > y for x, y in zip(mm, mm[1:])), "m 必须严格递减"
    assert mass(T_CUT) > 0, "熄火时仍有干质量"
    print("-" * 78)
    print(f"a: {accel(0):.3f} -> {accel(T_CUT):.3f} m/s²  "
          f"(×{accel(T_CUT)/accel(0):.2f})")
    print(f"v: {speed(0):.1f} -> {speed(T_CUT):.1f} m/s")
    print(f"m: {mass(0)/1000:.0f} -> {mass(T_CUT)/1000:.0f} t")
    print("全部数值预检通过。")


if __name__ == "__main__":
    main()
