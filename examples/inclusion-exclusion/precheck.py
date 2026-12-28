# -*- coding: utf-8 -*-
"""容斥原理 数值预检：所有动画读数、集合基数、区域计数均由此脚本校验。"""
import math
from itertools import combinations

U = list(range(1, 31))
A = {x for x in U if x % 2 == 0}
B = {x for x in U if x % 3 == 0}
C = {x for x in U if x % 5 == 0}

# 两集合小例
S1 = {1, 2, 3, 4, 5}
S2 = {4, 5, 6, 7}

# 三圆文氏图 7 个原子区（用于左栏逐块点亮）
ATOMS = {
    "a": {2, 4, 8, 14, 16, 22, 26, 28},          # 只属 A
    "b": {3, 9, 21, 27},                          # 只属 B
    "c": {5, 25},                                 # 只属 C
    "ab": {6, 12, 18, 24},                        # A∩B 非 C
    "ac": {10, 20},                               # A∩C 非 B
    "bc": {15},                                   # B∩C 非 A
    "abc": {30},                                  # A∩B∩C
}
NONE = {1, 7, 11, 13, 17, 19, 23, 29}


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def main():
    n = 0
    # 1. 两集合例子
    check(len(S1) == 5, "|S1|=5")
    check(len(S2) == 4, "|S2|=4")
    check(S1 & S2 == {4, 5}, "S1∩S2={4,5}")
    check(len(S1 | S2) == len(S1) + len(S2) - len(S1 & S2) == 7, "2-set PIE")
    check(S1 - S2 == {1, 2, 3} and S2 - S1 == {6, 7}, "2-set partition")
    n += 7

    # 2. 三集合原子区划分完备且互斥
    union_atoms = set().union(*ATOMS.values())
    check(union_atoms == (A | B | C), "atoms cover A|B|C")
    check(sum(len(v) for v in ATOMS.values()) == len(union_atoms), "atoms disjoint")
    check(union_atoms | NONE == set(U) and not (union_atoms & NONE), "atoms + none = U")
    check(len(union_atoms) == 22 and len(NONE) == 8, "|union|=22, |none|=8")
    n += 5

    # 3. 单/双/三重交集
    check(len(A) == 15 and len(B) == 10 and len(C) == 6, "singles 15/10/6")
    check(len(A & B) == 5 and len(A & C) == 3 and len(B & C) == 2, "pairs 5/3/2")
    check(len(A & B & C) == 1 and (A & B & C) == {30}, "triple = {30}")
    n += 3

    # 4. 容斥公式 = 22
    pie3 = (len(A) + len(B) + len(C)
            - len(A & B) - len(A & C) - len(B & C)
            + len(A & B & C))
    check(pie3 == 22, "3-set PIE = 22")
    check(30 - len(NONE) == 22, "complement = 22")
    n += 2

    # 5. 补集与欧拉函数 phi(30)=8
    check(all(math.gcd(x, 30) == 1 for x in NONE), "NONE are coprime to 30")
    check(NONE == {x for x in U if math.gcd(x, 30) == 1}, "phi(30) set")
    check(abs(30 * (1 - 1 / 2) * (1 - 1 / 3) * (1 - 1 / 5) - 8) < 1e-12, "phi(30) product")
    n += 3

    # 6. 每个区域在容斥公式中的净计数 = 1（出现于恰好 k 个集合）
    for name, elems in ATOMS.items():
        k = len(name)
        net = sum((-1) ** (j + 1) * math.comb(k, j) for j in range(1, k + 1))
        check(net == 1, "net count for %s = 1" % name)
    for x in NONE:
        check(x not in A and x not in B and x not in C, "none membership")
    n += 7 + 8

    # 7. 一般恒等式 sum (-1)^(j+1) C(k,j) = 1
    for k in range(1, 9):
        s = sum((-1) ** (j + 1) * math.comb(k, j) for j in range(1, k + 1))
        check(s == 1, "identity k=%d" % k)
    n += 8

    # 8. 文氏图区域→元素映射与三个集合归属一致
    for name, elems in ATOMS.items():
        for x in elems:
            check((x in A) == ("a" in name), "A membership for %d" % x)
            check((x in B) == ("b" in name), "B membership for %d" % x)
            check((x in C) == ("c" in name), "C membership for %d" % x)
    n += 3 * sum(len(v) for v in ATOMS.values())

    # 9. Mersenne 序列（配乐结构规则）与 2^n 子集计数呼应
    mers = [2 ** k - 1 for k in range(1, 9)]
    check(mers == [1, 3, 7, 15, 31, 63, 127, 255], "Mersenne sequence")
    check(sum(math.comb(3, k) for k in range(4)) == 8 == 2 ** 3, "2^3 subsets")
    n += 2

    print("PRECHECK OK: %d assertions" % n)


if __name__ == "__main__":
    main()
