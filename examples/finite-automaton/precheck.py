# -*- coding: utf-8 -*-
"""有限状态自动机 数值 + 布局预检（无需渲染视频）。"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import fa_scene as S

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
for k in S.FORMULA_KEYS:
    p = S._fname(k)
    img = S.formula_img(k)
    chk("formula " + k, os.path.exists(p) and os.path.getsize(p) > 100,
        "%d bytes %s" % (os.path.getsize(p) if os.path.exists(p) else 0, img.size))

print("[2] DFA 数学：余数不变量 δ(q,b)=(2q+b) mod 3")
chk("δ(0,0)=0", S.delta(0, 0) == 0)
chk("δ(0,1)=1", S.delta(0, 1) == 1)
chk("δ(1,0)=2", S.delta(1, 0) == 2)
chk("δ(1,1)=0", S.delta(1, 1) == 0)
chk("δ(2,0)=1", S.delta(2, 0) == 1)
chk("δ(2,1)=2", S.delta(2, 1) == 2)
# 穷举所有长度 <= 10 的二进制串：状态 == 数值 mod 3，接受 <=> 能被 3 整除
bad = 0
for n in range(1, 11):
    for m in range(2 ** n):
        w = format(m, "0%db" % n)
        st = S.simulate(w)
        if st[-1] != S.value(w) % 3:
            bad += 1
        if (st[-1] == S.ACCEPT) != (S.value(w) % 3 == 0):
            bad += 1
chk("穷举 2+4+...+1024 串 余数不变量与接受性", bad == 0, "bad=%d" % bad)
for w, expect in S.SAMPLES:
    got = (S.simulate(w)[-1] == S.ACCEPT)
    chk("样例 %s -> %s" % (w, "接受" if expect else "拒绝"), got == expect,
        "value=%d mod3=%d state=q%d" % (S.value(w), S.value(w) % 3, S.simulate(w)[-1]))

print("[3] 时间线连续性")
for i in range(S.NFRAMES):
    t = i / S.FPS
    key, cap, hi = S.phase_at(t)
    assert key in ("intro", "rules", "accept", "reject")
    assert 0 <= hi < len(S.FORMULA_KEYS)
chk("660 帧 phase/hi_line 合法", True)
# 状态序列走查
chk("110 状态链 = 0,1,0,0", S.simulate("110") == [0, 1, 0, 0], str(S.simulate("110")))
chk("101 状态链 = 0,1,2,2", S.simulate("101") == [0, 1, 2, 2], str(S.simulate("101")))

print("[4] 状态图节点与自环在画幅内")
for q, (cx, cy) in S.NODES.items():
    chk("节点 q%d 圆在画幅内" % q,
        cx - S.R - 10 > 0 and cx + S.R + 10 < S.W and cy - S.R - 10 > 0 and cy + S.R + 60 < 900,
        "center=(%d,%d)" % (cx, cy))
# 自环控制点范围
for (sq, tq, bit, ang) in S.SELF:
    cx, cy = S.NODES[sq]
    pts, ctrl = S.self_loop_pts(S.NODES[sq], ang)
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    chk("自环 q%d 不越界" % sq,
        min(xs) > 10 and max(xs) < S.W - 10 and min(ys) > 100 and max(ys) < 900,
        "x[%.0f,%.0f] y[%.0f,%.0f]" % (min(xs), max(xs), min(ys), max(ys)))

print("[5] 文字宽度")
probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
fnt_cap = ImageFont.truetype(S.FONT_CN, 19)
for _, _, _, cap, _ in S.PHASES:
    w = probe.textlength(cap, font=fnt_cap)
    chk("底部讲述 <= 1000px", w <= 1000, "%.0fpx | %s" % (w, cap[:12]))
fnt_sub = ImageFont.truetype(S.FONT_EN, 15)
sub = "F I N I T E   S T A T E   A U T O M A T O N"
chk("英文标题 <= 720px", probe.textlength(sub, font=fnt_sub) <= 720,
    "%.0fpx" % probe.textlength(sub, font=fnt_sub))

print("[6] 公式链尺寸")
for k in S.FORMULA_KEYS:
    fw, fh = S.formula_img(k).size
    chk("公式 %s 可缩放" % k, fw > 0 and fh > 0,
        "raw %dx%d -> %.2fx" % (fw, fh, min(1.0, (S.W - 120) / fw, 44 / fh)))

print("[7] 微软雅黑缺字规避（中文串不得含特殊字形）")
bad_chars = ["₁", "₂", "₃", "↔", "∇", "ᵤ", "σ", "Σ", "δ", "⇒", "∈", "*"]
all_cn = "".join(p[3] for p in S.PHASES)
all_cn += "有限状态自动机余已读前缀前缀值接受终态在中拒绝不在"
for ch in bad_chars:
    chk("中文串无缺字 %r" % ch, ch not in all_cn)

print("\nTOTAL: %d PASS, %d FAIL" % (ok, fail))
if fail:
    raise SystemExit(1)
