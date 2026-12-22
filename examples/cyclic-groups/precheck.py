#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""循环群动画数值与布局预检。"""
import math
from fractions import Fraction

N = 12
PHI12 = len([k for k in range(1, N + 1) if math.gcd(k, N) == 1])
GENERATORS = [k for k in range(1, N) if math.gcd(k, N) == 1]
CHECKS = 0


def ck(cond, msg):
    global CHECKS
    CHECKS += 1
    assert cond, "FAIL: " + msg


def order_add(k, n=N):
    """k 在加法群 Z_n 中的阶（最小 m>0 使 m*k ≡ 0 mod n）。"""
    if k % n == 0:
        return 1
    m = 1
    while (m * k) % n != 0:
        m += 1
    return m


def orbit(k, n=N):
    """从 0 出发反复加 k，直到回到 0；返回含首尾 0 的序列。"""
    seq = [0]
    cur = 0
    for _ in range(n + 2):
        cur = (cur + k) % n
        seq.append(cur)
        if cur == 0:
            break
    return seq


def main():
    # 1. 阶公式 ord(k) = n / gcd(n,k) 逐元素核对
    for k in range(0, N):
        g = math.gcd(N, k) if k != 0 else N
        expected = N // g
        got = order_add(k)
        ck(got == expected, f"ord({k})={got} != {expected}")
        ck((got * k) % N == 0, f"{got}*{k} not 0 mod {N}")
        ck(all((m * k) % N != 0 for m in range(1, got)), f"ord({k}) not minimal")

    # 2. φ(12) = 4 与生成元集合
    ck(PHI12 == 4, "phi(12) != 4")
    ck(GENERATORS == [1, 5, 7, 11], f"generators={GENERATORS}")
    for k in range(0, N):
        ck((math.gcd(N, k) == 1) == (order_add(k) == N), f"generator criterion fail k={k}")

    # 3. 各阶段生成元轨道核对
    expected_orbits = {
        1: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0],
        5: [0, 5, 10, 3, 8, 1, 6, 11, 4, 9, 2, 7, 0],
        4: [0, 4, 8, 0],
        7: [0, 7, 2, 9, 4, 11, 6, 1, 8, 3, 10, 5, 0],
    }
    for k, exp in expected_orbits.items():
        got = orbit(k)
        ck(got == exp, f"orbit({k})={got} != {exp}")
        ck(len(got) - 1 == order_add(k), f"orbit({k}) length mismatch")
        ck(sorted(set(got)) == sorted(set((j * k) % N for j in range(order_add(k)))),
           f"orbit({k}) element set mismatch")
        ck(len(set(got[:-1])) == order_add(k), f"orbit({k}) repeats before closure")

    # 4. ⟨4⟩ = {0,4,8} 为 3 阶真子群；封闭性
    H = set(orbit(4)[:-1])
    ck(H == {0, 4, 8}, f"<4>={H}")
    ck(all((a + b) % N in H for a in H for b in H), "<4> not closed")
    ck(all((-a) % N in H for a in H), "<4> no inverses")

    # 5. 拉格朗日：所有子群阶整除 12；各元素阶集合
    ords = sorted(set(order_add(k) for k in range(N)))
    ck(ords == [1, 2, 3, 4, 6, 12], f"orders={ords}")
    ck(all(N % d == 0 for d in ords), "Lagrange fail")
    ck(sum(1 for k in range(N) if order_add(k) == 3) == 2, "order-3 count")
    ck(sum(1 for k in range(N) if order_add(k) == 4) == 2, "order-4 count")
    ck(sum(1 for k in range(N) if order_add(k) == 6) == 2, "order-6 count")
    ck(sum(1 for k in range(N) if order_add(k) == 2) == 1, "order-2 count")
    ck(sum(1 for k in range(N) if order_add(k) == 1) == 1, "order-1 count")
    ck(sum(1 for k in range(N) if order_add(k) == 12) == 4, "order-12 count")

    # 6. 帧时序与几何边界
    PHASES = [0.0, 4.0, 9.0, 15.0, 19.0, 22.0]
    ck(PHASES == sorted(PHASES) and PHASES[0] == 0.0 and PHASES[-1] == 22.0, "phase timeline")
    ck(int(22.0 * 30) == 660, "frame count")
    CX, CY, R = 540, 445, 185
    ck(CX - R > 310 and CX + R < 770, "circle overlaps side cards")
    ck(CY - R > 200 and CY + R < 685, "circle overlaps header/strip")
    ck(len(orbit(1)) == 13, "orbit tiles count")

    # 7. BGM 分组（293/8 与库内不重复）
    ck(Fraction(293, 8).denominator == 8, "group fraction")
    ck(all(k not in [0, 2, 3, 4, 6, 8, 9, 10] for k in GENERATORS), "generator table")

    print(f"循环群 precheck: {CHECKS}/{CHECKS} 通过")
    print("  Z_12 生成元:", GENERATORS, " φ(12) =", PHI12)
    print("  阶分布:", {d: [k for k in range(N) if order_add(k) == d] for d in ords})
    for k in (1, 5, 4, 7):
        print(f"  g={k:2d}: gcd={math.gcd(N,k) if k else N}, ord={order_add(k):2d}, orbit={orbit(k)}")


if __name__ == "__main__":
    main()
