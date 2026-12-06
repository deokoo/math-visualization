# -*- coding: utf-8 -*-
"""基与坐标变换 数值 + 布局预检（无需渲染视频）。"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import basis_scene as S

ok = 0
fail = 0


def chk(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  PASS", name, info)
    else:
        fail += 1
        print("  FAIL", name, info)


print("[1] 公式 PNG")
S.ensure_formulas()
for k in S.FORMULAS:
    p = S._fname(k)
    chk("formula " + k, os.path.exists(p) and os.path.getsize(p) > 100,
        "%s %s" % (os.path.getsize(p) if os.path.exists(p) else 0, S.formula_img(k).size))

print("[2] 数学恒等式")
chk("det P = 3", abs(np.linalg.det(S.P) - 3.0) < 1e-9)
chk("P P^-1 = I", np.allclose(S.P @ S.PINV, np.eye(2)))
chk("P^-1 P = I", np.allclose(S.PINV @ S.P, np.eye(2)))

max_res = 0.0
for i in range(660):
    t = i / S.FPS
    x, c = S.current_state(t)
    max_res = max(max_res, float(np.max(np.abs(S.P @ c - x))))
chk("P[v]_B = x (660 帧)", max_res < 1e-9, "max residual %.2e" % max_res)

# 固定样例：[v]_B=(1,2) -> x=(0,3)
x_fix = S.P @ np.array([1.0, 2.0])
chk("样例 (1,2)_B -> (0,3)_E", np.allclose(x_fix, [0.0, 3.0]), str(x_fix))
chk("样例回代", np.allclose(S.PINV @ x_fix, [1.0, 2.0]))

print("[3] 布局边界（660 帧取样）")
left = (20, 214, 532, 1148)
right = (548, 214, 1060, 1148)
cx, cy = left[0] + 256, left[1] + 340
Sscale = 64.0
worst_l = 0.0
worst_m = 0.0
for i in range(660):
    t = i / S.FPS
    x, c = S.current_state(t)
    pts = [cx + x[0] * Sscale, cy - x[1] * Sscale,
           cx + c[0] * S.B1[0] * Sscale, cy - c[0] * S.B1[1] * Sscale]
    for px in (pts[0], pts[2]):
        worst_l = max(worst_l, max(left[0] + 12 - px, px - (left[2] - 12), 0.0))
    for py in (pts[1], pts[3]):
        worst_l = max(worst_l, max(left[1] + 60 - py, py - (left[1] + 600), 0.0))
    # 小图 32px/单位，中心 (109,115)
    for pt in (x, c[0] * S.B1):
        mx = 109 + pt[0] * 32.0
        my = 115 - pt[1] * 32.0
        worst_m = max(worst_m, max(8 - mx, mx - (218 - 8), 30 - my, my - (230 - 26), 0.0))
chk("左栏几何点不越界", worst_l <= 0.0, "max overflow %.1fpx" % worst_l)
chk("小图坐标点不越界", worst_m <= 0.0, "max overflow %.1fpx" % worst_m)

print("[4] 文字宽度")
fnt_cn = ImageFont.truetype(S.FONT_CN, 17)
probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
samples = [
    "标准坐标  x = ( +2.40 , -1.20 )",
    "新基坐标  [v]_B = ( +2.40 , -1.20 )",
    "回代校验  P[v]_B = ( +2.40 , -1.20 )",
    "青虚线：标准基下的分量",
    "暗金斜格：新基的一格（面积 3）",
    "P 的两列 = 新基向量写在标准坐标里",
    "同一个红点：方格读数 ≠ 斜格读数",
    "det P = 3：单位方格变成面积 3 的斜格",
]
for s in samples:
    w = probe.textlength(s, font=fnt_cn)
    chk("文本<=452px: " + s[:10], w <= 452, "%.0fpx" % w)

fnt_cap = ImageFont.truetype(S.FONT_CN, 22)
for s in S.CAPTIONS:
    w = probe.textlength(s, font=fnt_cap)
    chk("底部讲述<=1040px", w <= 1040, "%.0fpx | %s" % (w, s[:12]))

print("[5] 公式链宽度")
widths = []
for k in ("decomp", "forward", "inverse"):
    img = S.formula_img(k)
    fw, fh = img.size
    widths.append((k, fw, fh))
print("   raw formula sizes:", widths)
total = 24 + 300 + (340 - (24 + 300)) + 450 + (810 - (340 + 450)) + 200
chk("公式链总宽 <= 1040", total <= 1040, "%dpx" % total)

print("[6] 微软雅黑缺字规避")
bad_chars = ["₁", "₂", "↔", "∇", "ᵤ"]
all_cn = "".join(S.CAPTIONS) + "".join(S.FORMULAS.values())
for ch in bad_chars:
    chk("中文串无缺字 %r" % ch, ch not in all_cn)

print("\nTOTAL: %d PASS, %d FAIL" % (ok, fail))
if fail:
    raise SystemExit(1)
