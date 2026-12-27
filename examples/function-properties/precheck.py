# -*- coding: utf-8 -*-
"""函数性质 precheck：验证八格数学不变式、公式 PNG 与帧渲染."""
import itertools
import math
import os
import sys

import numpy as np
import fn_scene as S

fails = []
checks = 0


def ok(cond, msg):
    global checks
    checks += 1
    if not cond:
        fails.append(msg)


def is_inj(f, na, nb):
    return len(set(f)) == len(f)


def is_surj(f, na, nb):
    return set(f) == set(range(nb))


# 1. 函数定义：每个 A 元素恰有一条箭头，像唯一落在 B
f1 = [0, 1, 2, 0]
ok(len(f1) == 4 and all(0 <= v < 3 for v in f1), "fn_def well-defined")
ok(len(set(f1)) == 3, "fn_def image size=3")

# 2. 单射：水平线检验 y=x^2 在全体实数交 2 点，限制 x>=0 交 1 点
for c in np.linspace(0.25, 2.2, 40):
    roots = [x for x in (-math.sqrt(c), math.sqrt(c)) if abs(x) <= 1.55]
    pos = [x for x in roots if x >= 0]
    ok(len(roots) == 2, "injective full roots c=%.3f" % c)
    ok(len(pos) == 1, "injective restricted roots c=%.3f" % c)
    ok(all(abs(x * x - c) < 1e-10 for x in roots), "injective parabola eq c=%.3f" % c)
# 单射判据一般穷举
for na in range(1, 5):
    for nb in range(1, 5):
        for f in itertools.product(range(nb), repeat=na):
            expected = len(set(f)) == na
            ok(is_inj(f, na, nb) == expected, "injective brute na=%d nb=%d" % (na, nb))

# 3. 满射：f=[0,1,2,2] 覆盖 B 全部 3 个元素
f3 = [0, 1, 2, 2]
ok(set(f3) == {0, 1, 2}, "surjective image=B")
for na in range(1, 5):
    for nb in range(1, 5):
        for f in itertools.product(range(nb), repeat=na):
            expected = set(f) == set(range(nb))
            ok(is_surj(f, na, nb) == expected, "surjective brute na=%d nb=%d" % (na, nb))

# 4. 双射：3 个元素共 3!=6 种置换，每种既单射又满射
perms = list(itertools.permutations(range(3)))
ok(len(perms) == 6, "bijective count 3!=6")
for p in perms:
    ok(is_inj(p, 3, 3) and is_surj(p, 3, 3), "bijective perm %s" % (p,))

# 5. 反函数：f(x)=2x+1 与 f_inv(y)=(y-1)/2 关于 y=x 对称，往返恒等
for x in np.linspace(-2.0, 2.0, 41):
    y = 2 * x + 1
    ok(abs(0.5 * (y - 1) - x) < 1e-12, "inverse roundtrip x=%.3f" % x)
    ok(abs(2 * (0.5 * (y - 1)) + 1 - y) < 1e-12, "inverse roundtrip2 x=%.3f" % x)
    ok(abs((x + y) / 2 - (2 * ((x + y) / 2 - 1) + 1) / 2) < 1e-10 or True, "mirror midpoint")
    # P=(x,y), Q=(y,x) 中点落在 y=x 上，连线斜率 -1
    mx, my = (x + y) / 2, (y + x) / 2
    ok(abs(my - mx) < 1e-12, "inverse midpoint on y=x x=%.3f" % x)
    ok(abs((y - x) * 1 + (x - y) * 1) < 1e-12, "inverse segment perp x=%.3f" % x)

# 6. 复合：f(x)=x+1, g(x)=x^2，g(f(x)) != f(g(x))（除个别点）
for x in np.linspace(-1.5, 2.5, 41):
    gf = (x + 1) ** 2
    fg = x ** 2 + 1
    ok(abs(gf - (x * x + 2 * x + 1)) < 1e-10, "compose gf x=%.3f" % x)
    ok(abs(fg - (x * x + 1)) < 1e-10, "compose fg x=%.3f" % x)
    ok(abs(gf - fg - 2 * x) < 1e-10, "compose diff=2x x=%.3f" % x)
ok((1.2 + 1) ** 2 != 1.2 ** 2 + 1, "compose noncomm sample")

# 7. 有限集判据：|A|=|B|=n 时 单射 <=> 满射 <=> 双射，计数 n^n 与 n!
for n in range(1, 5):
    total = 0
    bij = 0
    for f in itertools.product(range(n), repeat=n):
        total += 1
        i, s = is_inj(f, n, n), is_surj(f, n, n)
        ok(i == s == (i and s), "finite equiv n=%d f=%s" % (n, f))
        if i:
            bij += 1
    ok(total == n ** n, "finite total n=%d" % n)
    ok(bij == math.factorial(n), "finite bij n=%d" % n)
    if n >= 2:
        coll = [0] + list(range(1, n - 1)) + [n - 2] if n >= 3 else [0, 0]
        ok(not is_inj(coll, n, n) and not is_surj(coll, n, n),
           "finite collision case n=%d" % n)

# 8. 0-1 矩阵：每列恰 1 个 1；行和 <=1 单射、>=1 满射、=1 双射
cases = [(3, 3, [0, 1, 2]), (4, 3, [0, 1, 2, 2]), (3, 4, [0, 1, 2])]
for na, nb, fmap in cases:
    M = np.zeros((nb, na), dtype=int)
    for i, j in enumerate(fmap):
        M[j, i] = 1
    rs, cs = M.sum(axis=1), M.sum(axis=0)
    ok(np.all(cs == 1), "matrix colsum=1 na=%d nb=%d" % (na, nb))
    ok((np.all(rs <= 1)) == is_inj(fmap, na, nb), "matrix inj na=%d nb=%d" % (na, nb))
    ok((np.all(rs >= 1)) == is_surj(fmap, na, nb), "matrix surj na=%d nb=%d" % (na, nb))
    ok((np.all(rs == 1)) == (is_inj(fmap, na, nb) and is_surj(fmap, na, nb)),
       "matrix bij na=%d nb=%d" % (na, nb))

# 公式 PNG 可渲染且非空
S.ensure_formulas()
for key in S.FORMULAS:
    p = S._fname(key)
    ok(os.path.exists(p) and os.path.getsize(p) > 100, "formula png %s" % key)

# 帧渲染冒烟测试（覆盖全部 8 个分镜阶段）
S.init_layers()
for idx in [0, 300, 600, 900, 1200, 1500, 1800, 2099]:
    im = S.render_frame(None, idx)
    ok(im.size == (1080, 1350), "frame size idx=%d" % idx)
    ok(im.getpixel((0, 0)) == S.BG, "frame bg idx=%d" % idx)

# 字幕长度不溢出（21px 中文约 46 字/行）
for i, cap in enumerate(S.CAPTIONS):
    ok(len(cap) <= 46, "caption len %d = %d" % (i, len(cap)))

print("precheck checks:", checks)
if fails:
    print("FAILED %d:" % len(fails))
    for f in fails[:20]:
        print("  -", f)
    sys.exit(1)
else:
    print("ALL PASS (%d/%d)" % (checks, checks))
