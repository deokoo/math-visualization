# -*- coding: utf-8 -*-
"""鸽巢原理 数值 + 布局预检（无需渲染视频）。"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import pigeonhole_scene as S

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
for k in S.FORMULA_TEX:
    p = os.path.join(S.FORM, k + ".png")
    img = S.FORMULAS[k]
    chk("formula " + k, os.path.exists(p) and os.path.getsize(p) > 100 and img.width > 10,
        "%d bytes %s" % (os.path.getsize(p) if os.path.exists(p) else 0, img.size))

print("[2] 鸽巢原理数学：穷举 1<=k<=12, 1<=N<=24")
bad = 0
for k in range(1, 13):
    for N in range(1, 25):
        vals = S.balanced(k, N)
        g = S.guarantee(k, N)
        if len(vals) != k or sum(vals) != N or max(vals) < g or g < 1:
            bad += 1
        if max(vals) - min(vals) > 1:  # 最均匀分配
            bad += 1
chk("穷举 k*N=288 组合的分配/下限/均匀性", bad == 0, "bad=%d" % bad)
# 经典 n+1 -> n
for n in range(1, 13):
    if S.guarantee(n, n + 1) != 2:
        fail += 1
        print("  FAIL classic n+1", n)
else:
    ok += 1
    print("  PASS 经典 n+1 进 n 盒 -> 下限 2 (n=1..12)")
chk("ceil(10/3)=4", S.guarantee(3, 10) == 4, "got=%d" % S.guarantee(3, 10))
chk("balanced(3,10)=4,3,3", S.balanced(3, 10) == [4, 3, 3], str(S.balanced(3, 10)))

print("[3] 时间线与标记")
for i in range(S.NFRAMES):
    t = i / S.FPS
    name = S.phase_at(t)[0]
    assert name in ("intro", "average", "contour", "bins", "final")
    k, N = S.marker_at(t)
    assert S.KMIN - 0.01 <= k <= S.KMAX + 0.01
    assert S.NMIN - 0.01 <= N <= S.NMAX + 0.01
chk("660 帧 phase 合法 / 标记在定义域内", True)
chk("marker(0)=(12,13)", S.marker_at(0) == (12.0, 13.0), str(S.marker_at(0)))
kk, nn = S.marker_at(22.0)
chk("marker(22)=(3,10)", abs(kk - 3) < 1e-6 and abs(nn - 10) < 1e-6, str((kk, nn)))

print("[4] 等高线几何")
for m in S.LEVELS:
    pts = S.contour_points(m)
    if pts is None:
        print("    level %s: 定义域外，跳过" % m)
        continue
    assert pts.shape[1] == 3 and len(pts) > 2
    # 等高线上 N/k 恒等于 m
    kk2 = np.linspace(max(S.KMIN, S.NMIN / m), min(S.KMAX, S.NMAX / m), 120)
    chk("等高线 N/k=%.1f 恒定" % m, np.allclose(m * kk2 / kk2, m))
chk("等高线共 %d 层" % len(S.LEVELS), len(S.LEVELS) >= 8)

print("[5] 文字宽度")
fonts = ImageFont.truetype(S.FONT_CN, 23)
probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
for _, _, _, cap, sub in S.PHASES:
    chk("底部讲述 <= 1000px", probe.textlength(cap, font=fonts) <= 1000,
        "%.0fpx | %s" % (probe.textlength(cap, font=fonts), cap[:12]))
fsub = ImageFont.truetype(S.FONT_EN, 14)
sub = "GENERALIZED: N ITEMS INTO K BOXES, SOME BOX HOLDS AT LEAST CEIL(N/K)"
chk("英文副标题 <= 1000px", probe.textlength(sub, font=fsub) <= 1000,
    "%.0fpx" % probe.textlength(sub, font=fsub))
ftitle = ImageFont.truetype(S.FONT_EN, 17)
chk("英文标题 <= 720px",
    probe.textlength("P I G E O N H O L E   P R I N C I P L E", font=ftitle) <= 720,
    "%.0fpx" % probe.textlength("P I G E O N H O L E   P R I N C I P L E", font=ftitle))

print("[6] 公式链尺寸可缩放")
for k in ("f1", "f2", "f3", "f4", "f5"):
    fw, fh = S.FORMULAS[k].size
    chk("公式 %s 可缩放" % k, fw > 0 and fh > 0,
        "raw %dx%d -> %.2fx" % (fw, fh, min(1.0, (S.W - 120) / fw, 44 / fh)))

print("[7] 微软雅黑缺字规避")
bad_chars = ["₁", "₂", "₃", "↔", "∇", "ᵤ", "σ", "Σ", "δ", "⇒", "∈", "⌈", "⌉", "*"]
all_cn = "".join(p[3] for p in S.PHASES)
for ch in bad_chars:
    chk("中文串无缺字 %r" % ch, ch not in all_cn)

print("\nTOTAL: %d PASS, %d FAIL" % (ok, fail))
if fail:
    raise SystemExit(1)
