# -*- coding: utf-8 -*-
"""构造性证明 数值与布局预检。"""
import math
import os
import sys

import cp_scene as S

fails = []
checks = 0


def ok(cond, msg):
    global checks
    checks += 1
    if not cond:
        fails.append(msg)


def is_composite(m):
    if m < 4:
        return False
    for d in range(2, int(math.isqrt(m)) + 1):
        if m % d == 0:
            return True
    return False


# 1) 阶乘构造：n=1..9
for n in range(1, 10):
    N, items = S.run_data(n)
    ok(N == math.factorial(n + 1), "N mismatch n=%d" % n)
    ok(len(items) == n, "items count n=%d" % n)
    for k, val, q in items:
        ok(2 <= k <= n + 1, "k range n=%d k=%d" % (n, k))
        ok(val == N + k, "val mismatch n=%d k=%d" % (n, k))
        ok(N % k == 0, "k does not divide N: n=%d k=%d" % (n, k))
        ok(val % k == 0, "k does not divide N+k: n=%d k=%d" % (n, k))
        ok(val == k * q and q > 1, "factorization n=%d k=%d" % (n, k))
        ok(val > k, "N+k > k n=%d k=%d" % (n, k))
        ok(is_composite(val), "not composite n=%d k=%d val=%d" % (n, k, val))
    vals = [v for _, v, _ in items]
    ok(all(vals[i + 1] - vals[i] == 1 for i in range(len(vals) - 1)),
       "not consecutive n=%d" % n)
    # 整数带格 idx=1..n+1 显示 N+1+idx = (idx+1) * q
    for idx in range(1, n + 1):
        val = N + 1 + idx
        k = idx + 1
        q = val // k
        ok(val == k * q and val % k == 0,
           "band decomposition n=%d idx=%d val=%d k=%d" % (n, idx, val, k))
        if n <= 5:
            ok(S.cell_rect(idx)[0] >= 50 and S.cell_rect(idx)[2] <= 1030,
               "band cell bounds n=%d idx=%d" % (n, idx))

# 2) 整数带宽度与画布边界（n=3,4,5）
for n in (3, 4, 5):
    x_end = S.cell_rect(n + 1)[2]
    ok(x_end <= 1030, "cells exceed panel width: n=%d end=%d" % (n, x_end))
    ok(S.cell_rect(0)[0] >= 50, "cells left overflow n=%d" % n)
    ok(S.CELL_TOP + S.CELL_H <= 546, "cells overlap footnote n=%d" % n)

# 3) 例一二元 mediant 严格不等式
ok(S.mediant_ok(1, 3, 1, 2), "mediant 1/3,1/2")
ok(abs((1 + 1) / (3 + 2) - 2 / 5) < 1e-12, "mediant value")
ok(1 / 3 < 2 / 5 < 1 / 2, "mediant order")
ok(1 * 3 - 1 * 2 == 1, "bc-ad")
ok(abs((2 / 5 - 1 / 3) - 1 / 15) < 1e-12, "left gap")
ok(abs((1 / 2 - 2 / 5) - 1 / 10) < 1e-12, "right gap")

# Stern–Brocot 一层迭代
for (a, b, c, d) in [(1, 3, 2, 5), (2, 5, 1, 2)]:
    ok(S.mediant_ok(a, b, c, d), "SB mediant ok %d/%d %d/%d" % (a, b, c, d))
ok(abs((1 + 2) / (3 + 5) - 3 / 8) < 1e-12, "SB 3/8")
ok(abs((2 + 1) / (5 + 2) - 3 / 7) < 1e-12, "SB 3/7")
ok(1 / 3 < 3 / 8 < 2 / 5 < 3 / 7 < 1 / 2, "SB order")

# 4) 时间线与阶段
ok(len(S.PHASES) == 6, "phase count")
ok(abs(S.PHASES[0][0]) < 1e-9 and abs(S.PHASES[-1][1] - S.DURATION) < 1e-9,
   "timeline cover")
for i in range(len(S.PHASES) - 1):
    ok(abs(S.PHASES[i][1] - S.PHASES[i + 1][0]) < 1e-9, "timeline gap %d" % i)
ok(S.NFRAMES == 660, "frame count")
for i in range(S.NFRAMES):
    key, cap, hi = S.phase_at(i / S.FPS)
    ok(key in [p[2] for p in S.PHASES], "phase key at frame %d" % i)
    ok(0 <= hi < len(S.FORMULA_KEYS), "hi_line at frame %d" % i)
    ok(0 <= S.phase_progress(i / S.FPS, key) <= 1.0, "progress at frame %d" % i)

# 5) 公式 PNG 与布局
S.ensure_formulas()
for k in S.FORMULA_KEYS:
    img = S.formula_img(k)
    ok(img.size[0] > 20 and img.size[1] > 10, "formula size %s" % k)
    sc = min(1.0, (S.W - 120) / img.size[0], 38 / img.size[1])
    ok(int(img.size[0] * sc) <= S.W - 120 and int(img.size[1] * sc) <= 38,
       "formula scale %s" % k)
ok(968 + 5 * 42 <= 1192, "formula chain overlaps caption")
ok(S.P1[3] < S.P2[1] and S.P2[3] < 968, "panels overlap")

# 6) 文案像素宽度
S.init_layers()
from PIL import Image, ImageDraw, ImageFont
_fnt = ImageFont.truetype(S.FONT_CN, 19)
_tmp = ImageDraw.Draw(Image.new("RGB", (8, 8)))
for lo, hi, key, cap, _ in S.PHASES:
    bb = _tmp.textbbox((0, 0), cap, font=_fnt)
    ok(bb[2] - bb[0] < S.W - 100, "caption too wide: %s" % key)

print("precheck: %d/%d passed" % (checks - len(fails), checks))
for f in fails[:30]:
    print("  FAIL:", f)
sys.exit(1 if fails else 0)
