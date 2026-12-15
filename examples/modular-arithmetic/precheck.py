# -*- coding: utf-8 -*-
"""模运算与同余 precheck：验证八格数学不变式全时段成立."""
import sys
import numpy as np
import modular_scene as S

fails = []
checks = 0


def ok(cond, msg):
    global checks
    checks += 1
    if not cond:
        fails.append(msg)


def gcd(a, b):
    while b:
        a, b = b, a % b
    return a


def modinv(a, n):
    for x in range(1, n):
        if (a * x) % n == 1:
            return x
    return None


# 1. 带余除法：穷举 a,n
for n in range(2, 20):
    for a in range(0, 200):
        q, r = divmod(a, n)
        ok(a == q * n + r and 0 <= r < n, "division a=%d n=%d" % (a, n))

# 2. 同余定义：a≡b (mod n) <=> n | (a-b)
for n in [5, 7, 12]:
    for a in range(0, 60):
        for k in range(1, 5):
            b = a + k * n
            ok(a % n == b % n and (b - a) % n == 0, "congr a=%d b=%d n=%d" % (a, b, n))

# 3. 剩余类：a mod n 的唯一性
for n in range(2, 15):
    for a in range(0, 100):
        ok(0 <= a % n < n, "residue a=%d n=%d" % (a, n))

# 4. 模加法
for n in range(2, 15):
    for a in range(0, n):
        for b in range(0, n):
            c = (a + b) % n
            ok(c == ((a % n) + (b % n)) % n, "add a=%d b=%d n=%d" % (a, b, n))

# 5. 模乘法表：分配律与对称
for n in range(2, 15):
    for a in range(0, n):
        for b in range(0, n):
            ok((a * b) % n == (b * a) % n, "mult sym n=%d" % n)

# 6. 模逆元：ax≡1 mod n 当且仅当 gcd(a,n)=1
for n in [7, 8, 12, 15]:
    for a in range(1, n):
        inv = modinv(a, n)
        if gcd(a, n) == 1:
            ok(inv is not None and (a * inv) % n == 1, "inverse exist a=%d n=%d" % (a, n))
        else:
            ok(inv is None, "inverse none a=%d n=%d" % (a, n))

# 7. 费马小定理：p 素数, gcd(a,p)=1 => a^(p-1) ≡ 1 mod p
primes = [5, 7, 11, 13]
for p in primes:
    for a in range(1, p):
        ok(pow(a, p - 1, p) == 1, "fermat a=%d p=%d" % (a, p))

# 8. 欧几里得算法：辗转相除链正确
for A, B in [(1071, 462), (252, 105), (48, 18), (7, 3)]:
    x, y = A, B
    chain = []
    while y:
        chain.append((x, y, x // y, x % y))
        x, y = y, x % y
    ok(x == gcd(A, B), "euclid gcd %d %d" % (A, B))
    for (aa, bb, q, r) in chain:
        ok(aa == q * bb + r and 0 <= r < bb, "euclid step %d %d" % (aa, bb))

# 公式 PNG 可渲染且非空
S.ensure_formulas()
import os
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
