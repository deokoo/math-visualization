# -*- coding: utf-8 -*-
"""排列与组合 precheck：验证八格数学不变式、公式 PNG、文本宽度与帧渲染."""
import itertools
import math
import os
import sys

import pc_scene as S

fails = []
checks = 0


def ok(cond, msg):
    global checks
    checks += 1
    if not cond:
        fails.append(msg)


# 1. 有序与无序：P(3,2)=6, C(3,2)=3, 每个无序对对应 2!=2 个有序对
ord3 = list(itertools.permutations("ABC", 2))
unb3 = list(itertools.combinations("ABC", 2))
ok(len(ord3) == 6, "P(3,2)=6")
ok(len(unb3) == 3, "C(3,2)=3")
ok(len(ord3) == len(unb3) * math.factorial(2), "P(3,2)=2!*C(3,2)")
for u in unb3:
    cnt = sum(1 for o in ord3 if set(o) == set(u))
    ok(cnt == 2, "fiber size 2! for %s" % (u,))
for n in range(1, 7):
    for k in range(0, n + 1):
        ok(S.math.comb(n, k) * math.factorial(k) == math.perm(n, k),
           "P(n,k)=k!C(n,k) n=%d k=%d" % (n, k))

# 2. 排列数 P(5,3)=5*4*3=60 与阶乘式一致
for n in range(1, 8):
    for k in range(0, n + 1):
        prod = math.prod(range(n - k + 1, n + 1))
        ok(prod == math.perm(n, k) == math.factorial(n) // math.factorial(n - k),
           "P(n,k) factorial n=%d k=%d" % (n, k))
ok(5 * 4 * 3 == 60, "P(5,3)=60")

# 3. 杨辉三角递推与第 5 行
for n in range(1, 8):
    for k in range(0, n + 1):
        left = math.comb(n - 1, k - 1) if k >= 1 else 0
        right = math.comb(n - 1, k) if k < n else 0
        ok(math.comb(n, k) == left + right, "pascal n=%d k=%d" % (n, k))
ok([math.comb(5, k) for k in range(6)] == [1, 5, 10, 10, 5, 1], "row 5")

# 4. 全排列 4!=24，字典序无重复
perms4 = list(itertools.permutations("ABCD"))
ok(len(perms4) == math.factorial(4) == 24, "4!=24")
ok(len(set(perms4)) == 24, "perms4 unique")
ok(math.factorial(0) == 1, "0!=1")
ok([math.factorial(i) for i in range(1, 6)] == [1, 2, 6, 24, 120], "factorials")

# 5. 对称性 C(5,2)=C(5,3)=10；补集一一配对穷举
pairs2 = list(itertools.combinations(range(1, 6), 2))
triples3 = list(itertools.combinations(range(1, 6), 3))
ok(len(pairs2) == len(triples3) == 10, "C(5,2)=C(5,3)=10")
seen = set()
for sub in pairs2:
    comp = tuple(x for x in range(1, 6) if x not in sub)
    ok(len(comp) == 3 and comp in triples3, "complement of %s" % (sub,))
    ok(len(set(sub) & set(comp)) == 0 and set(sub) | set(comp) == set(range(1, 6)),
       "partition %s" % (sub,))
    seen.add(comp)
ok(seen == set(triples3), "complement bijection")
for n in range(1, 8):
    for k in range(0, n + 1):
        ok(math.comb(n, k) == math.comb(n, n - k), "sym n=%d k=%d" % (n, k))

# 6. 二项式定理 (a+b)^4 系数与求和 2^4
coeffs = [math.comb(4, k) for k in range(5)]
ok(coeffs == [1, 4, 6, 4, 1], "binomial row 4")
ok(sum(coeffs) == 16 == 2 ** 4, "sum coeffs = 2^4")
for a, b in [(1, 1), (2, 3), (1.5, -0.7), (-2, 4)]:
    lhs = (a + b) ** 4
    rhs = sum(math.comb(4, k) * a ** (4 - k) * b ** k for k in range(5))
    ok(abs(lhs - rhs) < 1e-9, "binomial identity a=%s b=%s" % (a, b))

# 7. 可重复 3^3=27、不可重复 P(3,3)=6、多重集 AABC=4!/2!=12
ok(3 ** 3 == 27 and math.perm(3, 3) == 6, "repeat vs no-repeat")
aac_perms = len(set(itertools.permutations("AABC")))
ok(aac_perms == math.factorial(4) // math.factorial(2) == 12, "AABC multiset=12")
ok(len(set(itertools.permutations("MISSISSIPPI"))) ==
   math.factorial(11) // (math.factorial(4) * math.factorial(4) * math.factorial(2)),
   "MISSISSIPPI multiset")

# 8. 圆排列 (5-1)!=24；隔板法 7 星 2 板 C(9,2)=36 且三盒计数守恒
ok(math.factorial(5 - 1) == 24, "circular 5!=24")
bars = list(itertools.combinations(range(9), 2))
ok(len(bars) == math.comb(9, 2) == 36, "stars bars C(9,2)=36")
counts = set()
for b1, b2 in bars:
    c1, c2, c3 = b1, b2 - b1 - 1, 8 - b2
    ok(c1 >= 0 and c2 >= 0 and c3 >= 0 and c1 + c2 + c3 == 7,
       "stars bars split (%d,%d,%d)" % (c1, c2, c3))
    counts.add((c1, c2, c3))
ok(len(counts) == 36, "stars bars distinct triples = 36")

# 公式 PNG 可渲染且非空，检查缩放后的视觉高度
S.ensure_formulas()
for key in S.FORMULAS:
    p = S._fname(key)
    ok(os.path.exists(p) and os.path.getsize(p) > 100, "formula png %s" % key)
    im = S.formula_img(key)
    fw, fh = im.size
    scale = min(1.0, 314.0 / fw, 34.0 / fh)
    ok(scale * fh >= 9.0, "formula readability %s: scaled_h=%.1f" % (key, scale * fh))

# 帧渲染冒烟测试 + 文本像素宽度检查
S.init_layers()
for idx in [0, 300, 600, 900, 1200, 1500, 1800, 2099]:
    im = S.render_frame(None, idx)
    ok(im.size == (1080, 1350), "frame size idx=%d" % idx)
    ok(im.getpixel((0, 0)) == S.BG, "frame bg idx=%d" % idx)

fnt11 = S._font(S.FONT_CN, 11)
fnt10 = S._font(S.FONT_CN, 10)
fnt21 = S._font(S.FONT_CN, 21)
fnt20 = S._font(S.FONT_CN, 20)
for key, row, col, ncols, painter in S.SPECS:
    total = S.W - 2 * S.MARGIN - (ncols - 1) * S.GUTTER
    pw = total // ncols
    # 标题宽度
    tw = S.ImageDraw.Draw(S.Image.new("RGB", (8, 8))).textbbox(
        (0, 0), S.PANEL_CN[key], font=fnt20)[2]
    ok(tw <= pw - 20, "panel title width %s: %d <= %d" % (key, tw, pw - 20))
for i, cap in enumerate(S.CAPTIONS):
    bb = S.ImageDraw.Draw(S.Image.new("RGB", (8, 8))).textbbox((0, 0), cap, font=fnt21)
    ok(bb[2] - bb[0] <= S.W - 40, "caption width %d = %d" % (i, bb[2] - bb[0]))

print("precheck checks:", checks)
if fails:
    print("FAILED %d:" % len(fails))
    for f in fails[:30]:
        print("  -", f)
    sys.exit(1)
else:
    print("ALL PASS (%d/%d)" % (checks, checks))
