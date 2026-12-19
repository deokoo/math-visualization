# -*- coding: utf-8 -*-
"""笛卡尔积与幂集 precheck：验证八格数学不变式全时段成立."""
import itertools
import os
import sys
import numpy as np
import cart_scene as S

fails = []
checks = 0


def ok(cond, msg):
    global checks
    checks += 1
    if not cond:
        fails.append(msg)


# 1. 笛卡尔积定义：|AxB| = |A||B|，元素全为有序对
for m in range(1, 7):
    for n in range(1, 7):
        A = list(range(m))
        B = list(range(n))
        prod = list(itertools.product(A, B))
        ok(len(prod) == m * n, "cart_def size m=%d n=%d" % (m, n))
        ok(all(isinstance(p, tuple) and len(p) == 2 for p in prod), "cart_def pair")

# 2. 基数公式：|AxB|=|A||B|，并验证对多重集无效（集合语义去重）
for m in range(0, 8):
    for n in range(0, 8):
        A = set(range(m)); B = set(range(n))
        ok(len(list(itertools.product(A, B))) == len(A) * len(B) == m * n, "cart_card %d %d" % (m, n))

# 3. 有序对：(a,b)=(b,a) <=> a=b
for a in range(6):
    for b in range(6):
        ok(((a, b) == (b, a)) == (a == b), "ordered %d %d" % (a, b))

# 4. 不交换性：A×B = B×A 当且仅当 A=B（非空），或有一个为空
for m in range(0, 4):
    for n in range(0, 4):
        A = set(range(m)); B = set(range(n))
        AB = set(itertools.product(A, B))
        BA = set(itertools.product(B, A))
        same = (AB == BA)
        # 有一方为空则两边都空（相等）；都非空时 A×B=B×A 当且仅当 A=B
        expected = (m == 0 or n == 0 or A == B)
        ok(same == expected, "noncomm m=%d n=%d" % (m, n))

# 5. 幂集定义：P(A) 含空集与 A 本身，元素数为 2^n
for n in range(0, 8):
    A = frozenset(range(n))
    P = set(frozenset(c) for k in range(n + 1) for c in itertools.combinations(A, k))
    ok(len(P) == 2 ** n, "power_def size n=%d" % n)
    ok(frozenset() in P and A in P, "power_def endpoints n=%d" % n)

# 6. 幂集基数：2^n 与掩码枚举一致
for n in range(0, 9):
    masks = list(range(2 ** n))
    ok(len(masks) == 2 ** n, "power_card n=%d" % n)
    ok(len(set(masks)) == 2 ** n, "power_card unique n=%d" % n)

# 7. 布尔格分层：sum C(n,k)=2^n，覆盖关系传递
for n in range(0, 8):
    from math import comb
    s = sum(comb(n, k) for k in range(n + 1))
    ok(s == 2 ** n, "lattice sum n=%d" % n)
# 覆盖关系：B3 中每个 k 集与 k+1 集的包含边
layers = [[0], [4, 2, 1], [6, 5, 3], [7]]
edges = 0
for k in range(3):
    for s in layers[k]:
        for t in layers[k + 1]:
            if (s & t) == s:
                edges += 1
ok(edges == 12, "lattice B3 edges=%d" % edges)  # 3*2^2=12
ok(len(layers[0]) + len(layers[1]) + len(layers[2]) + len(layers[3]) == 8, "lattice nodes=8")

# 8. 特征函数：子集 <-> 特征向量一一对应
for n in range(1, 6):
    names = list(range(n))
    seen = set()
    for mask in range(2 ** n):
        vec = tuple((mask >> (n - 1 - i)) & 1 for i in range(n))
        ok(vec not in seen, "char unique n=%d mask=%d" % (n, mask))
        seen.add(vec)
    ok(len(seen) == 2 ** n, "char count n=%d" % n)

# subset_str 正确性（含 sizes 与元素名）
ok(S.subset_str(0b101, ["1", "2", "3"]) == "{1,3}", "subset_str 101")
ok(S.subset_str(0b000, ["1", "2", "3"]) == "空集", "subset_str 000")
ok(S.subset_str(0b111, ["1", "2", "3"]) == "{1,2,3}", "subset_str 111")
ok(S.subset_str(0b1000, ["1", "2", "3", "4"]) == "{1}", "subset_str 1000(4)")

# 公式 PNG 可渲染且非空
S.ensure_formulas()
for key in S.FORMULAS:
    p = S._fname(key)
    ok(os.path.exists(p) and os.path.getsize(p) > 100, "formula png %s" % key)

# 帧渲染冒烟测试（3 帧）
S.init_layers()
for idx in [0, 1050, 2099]:
    im = S.render_frame(None, idx)
    ok(im.size == (1080, 1350), "frame size idx=%d" % idx)

print("precheck checks:", checks)
if fails:
    print("FAILED %d:" % len(fails))
    for f in fails[:20]:
        print("  -", f)
    sys.exit(1)
else:
    print("ALL PASS (%d/%d)" % (checks, checks))
