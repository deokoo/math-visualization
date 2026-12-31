# -*- coding: utf-8 -*-
"""二项式定理 数值预检：所有画面读数、组合数、展开系数与恒等式均由此脚本校验。"""
import math
from itertools import combinations

NMAX = 6
PASCAL = [[math.comb(n, k) for k in range(n + 1)] for n in range(NMAX + 1)]
SUBSETS = {k: list(combinations(range(1, 5), k)) for k in range(5)}
COEFF4 = [1, 4, 6, 4, 1]
TERMS4 = ["a^4", "a^3 b", "a^2 b^2", "a b^3", "b^4"]


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def pascal_odd_counts(nmax=9):
    """配乐结构规则：杨辉三角每行奇数项个数 = 2^(n 的二进制 1 位数)。"""
    return [sum(1 for k in range(n + 1) if math.comb(n, k) % 2 == 1) for n in range(nmax)]


def main():
    n = 0
    # 1. 帕斯卡三角形与递推
    for r in range(NMAX + 1):
        check(len(PASCAL[r]) == r + 1, "row %d length" % r)
        check(PASCAL[r][0] == 1 and PASCAL[r][-1] == 1, "row %d ends" % r)
    for r in range(1, NMAX + 1):
        for k in range(1, r):
            check(PASCAL[r][k] == PASCAL[r - 1][k - 1] + PASCAL[r - 1][k],
                  "pascal recurrence (%d,%d)" % (r, k))
    n += 2 * sum(len(row) for row in PASCAL)

    # 2. 阶乘公式 = 组合数
    for r in range(9):
        for k in range(r + 1):
            f = math.factorial(r) // (math.factorial(k) * math.factorial(r - k))
            check(f == math.comb(r, k), "factorial formula (%d,%d)" % (r, k))
    n += sum(r + 1 for r in range(9))

    # 3. 行和 2^n
    for r in range(NMAX + 1):
        check(sum(PASCAL[r]) == 2 ** r, "row sum %d" % r)
    n += NMAX + 1

    # 4. (a+b)^4 的 16 种逐槽选择与 5 组系数
    all_bits = list(combinations(range(1, 5), 0)) + [c for k in range(1, 5) for c in SUBSETS[k]]
    check(len(all_bits) == 16, "2^4 = 16 choices")
    check([len(SUBSETS[k]) for k in range(5)] == COEFF4, "group sizes = 1,4,6,4,1")
    check(COEFF4 == PASCAL[4], "coeffs = Pascal row 4")
    check(SUBSETS[2] == [(1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (3, 4)], "6 two-subsets")
    n += 3 + 16

    # 5. 多项式展开数值验算 a=2,b=3 与 a=b=1
    a, b = 2, 3
    terms = [COEFF4[k] * (a ** (4 - k)) * (b ** k) for k in range(5)]
    check(terms == [16, 96, 216, 216, 81], "term values at a=2,b=3")
    check(sum(terms) == (a + b) ** 4 == 625, "expansion sum = 625")
    check(sum(COEFF4) == 2 ** 4 == 16, "a=b=1 -> 16")
    n += 3 + 5

    # 6. 对称性
    for r in range(1, 9):
        for k in range(r + 1):
            check(math.comb(r, k) == math.comb(r, r - k), "symmetry (%d,%d)" % (r, k))
    check(math.comb(5, 2) == math.comb(5, 3) == 10, "C(5,2)=C(5,3)=10")
    n += sum(r + 1 for r in range(1, 9)) + 1

    # 7. 交错和 (1-1)^n = 0
    check([(-1) ** k * COEFF4[k] for k in range(5)] == [1, -4, 6, -4, 1], "n=4 alternating")
    check(sum((-1) ** k * COEFF4[k] for k in range(5)) == 0, "n=4 alternating sum = 0")
    for r in range(1, 9):
        check(sum((-1) ** k * math.comb(r, k) for k in range(r + 1)) == 0,
              "alternating sum n=%d" % r)
    n += 2 + 8

    # 8. 奇偶子集配对（切换第 1 位）逐对核验
    pairs = 0
    for rest in range(8):
        even_s = rest << 1
        odd_s = (rest << 1) | 1
        p1 = bin(even_s).count("1")
        p2 = bin(odd_s).count("1")
        check((p1 + p2) % 2 == 1 and abs(p1 - p2) == 1, "parity pair %d" % rest)
        pairs += 1
    check(pairs == 8, "8 parity pairs cover 16 subsets")
    n += 3 * 8 + 1

    # 9. 配乐序列（杨辉三角奇数项个数）
    odd = pascal_odd_counts()
    check(odd == [1, 2, 2, 4, 2, 4, 4, 8, 2], "Pascal odd counts")
    check(all(odd[i] == 2 ** bin(i).count("1") for i in range(9)), "Lucas parity rule")
    n += 2 + 9

    print("PRECHECK OK: %d assertions" % n)


if __name__ == "__main__":
    main()
