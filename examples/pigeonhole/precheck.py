# -*- coding: utf-8 -*-
"""鸽巢原理 数值 + 布局预检（离散图示主导版，无需渲染视频）。"""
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
for n in range(1, 13):
    if S.guarantee(n, n + 1) != 2:
        fail += 1
        print("  FAIL classic n+1", n)
else:
    ok += 1
    print("  PASS 经典 n+1 进 n 盒 -> 下限 2 (n=1..12)")
chk("ceil(10/3)=4", S.guarantee(3, 10) == 4, "got=%d" % S.guarantee(3, 10))
chk("balanced(3,10)=4,3,3", S.balanced(3, 10) == [4, 3, 3], str(S.balanced(3, 10)))

print("[3] 时间线与阶段场景一致性")
for i in range(S.NFRAMES):
    t = i / S.FPS
    name = S.phase_at(t)[0]
    assert name in ("intro", "average", "contour", "bins", "final")
    k, dist = S.PHASE_STATE[name]
    assert len(dist) == k and min(dist) >= 0
chk("660 帧 phase 合法且场景分布自洽", True)
for name, (k, dist) in S.PHASE_STATE.items():
    g = S.guarantee(k, sum(dist))
    chk("阶段 %s: max(dist)=%d >= ceil(%d/%d)=%d" % (name, max(dist), sum(dist), k, g),
        max(dist) >= g, "dist=%s" % dist)
chk("intro: 5 只进 4 巢，最满 >= 2",
    max(S.PHASE_STATE["intro"][1]) >= 2, str(S.PHASE_STATE["intro"][1]))
chk("bins: 4,3,3 且最满=4",
    S.PHASE_STATE["bins"][1] == [4, 3, 3] and max(S.PHASE_STATE["bins"][1]) == 4)

print("[4] 离散场景几何")
for name, (k, dist) in S.PHASE_STATE.items():
    cages = S.cage_geometry(k)
    chk("阶段 %s: %d 个鸽巢几何在画幅内" % (name, k),
        len(cages) == k and cages[0][0] > 0 and cages[-1][1] < S.W
        and cages[0][2] > 260 and cages[0][3] < 930,
        "x=[%.0f,%.0f] y=[%.0f,%.0f]" % (cages[0][0], cages[-1][1], cages[0][2], cages[0][3]))
    doves = S.build_dove_order(dist)
    chk("阶段 %s: 飞入鸽子数 = 物品数" % name,
        len(doves) == sum(dist), "%d doves" % len(doves))
    # 每只鸽子飞完后终点落在其盒中心（取足够晚的时刻，全部 p=1）
    t_local = 6.0
    ok_end = True
    for box_i, layer, order in doves:
        x0, x1, top, bottom = cages[box_i]
        x, y, p = S.fly_position(t_local, order, (x0 + x1) / 2.0, bottom, layer, len(doves))
        if p < 0.999 or abs(x - (x0 + x1) / 2.0) > 1e-6:
            ok_end = False
    chk("阶段 %s: 全部飞入后终点对齐盒中心" % name, ok_end)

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

print("[6] 公式链尺寸可缩放（目标行高 40px / 最大宽 620px）")
for k in ("f1", "f2", "f3", "f4", "f5"):
    fw, fh = S.FORMULAS[k].size
    # 与 paste_formula 相同的缩放逻辑
    scale = 40.0 / fh
    rw, rh = fw * scale, fh * scale
    if rw > 620:
        scale *= 620 / rw
        rw, rh = fw * scale, fh * scale
    chk("公式 %s 放大后字号足够且不变形" % k,
        rh >= 30 and rw <= 621 and abs(rw / rh - fw / fh) < 0.02,
        "raw %dx%d(%.1f:1) -> %.0fx%.0f(%.1f:1)" % (fw, fh, fw / fh, rw, rh, rw / rh))

print("[6b] 公式宽度不与左侧中文标签重叠（标签区 x<430，公式左缘应 > 430）")
for k in ("f1", "f2", "f3", "f4", "f5"):
    fw, fh = S.FORMULAS[k].size
    scale = min(40.0 / fh, 620.0 / fw)
    rw = fw * scale
    left = 700 - rw / 2.0
    chk("公式 %s 左缘不与标签重叠" % k, left > 425, "left=%.0fpx width=%.0f" % (left, rw))

print("[7] 微软雅黑缺字规避")
bad_chars = ["₁", "₂", "₃", "↔", "∇", "ᵤ", "σ", "Σ", "δ", "⇒", "∈", "⌈", "⌉", "*"]
all_cn = "".join(p[3] for p in S.PHASES)
for ch in bad_chars:
    chk("中文串无缺字 %r" % ch, ch not in all_cn)

print("\nTOTAL: %d PASS, %d FAIL" % (ok, fail))
if fail:
    raise SystemExit(1)
