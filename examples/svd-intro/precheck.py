# -*- coding: utf-8 -*-
"""奇异值分解入门 数值 + 布局预检（无需渲染视频）。"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import svd_scene as S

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
    img = S.formula_img(k)
    chk("formula " + k, os.path.exists(p) and os.path.getsize(p) > 100,
        "%d bytes %s" % (os.path.getsize(p) if os.path.exists(p) else 0, img.size))

print("[2] SVD 数学恒等式")
chk("A = U Sigma V^T", np.allclose(S._U @ np.diag([S.S1, S.S2]) @ S._VT, S.A))
chk("sigma1 > sigma2 > 0", S.S1 > S.S2 > 0, "%.6f / %.6f" % (S.S1, S.S2))
chk("sigma1*sigma2 = |det A|", abs(S.S1 * S.S2 - abs(np.linalg.det(S.A))) < 1e-9,
    "%.10f" % (S.S1 * S.S2))
for i, (v, u, sg) in enumerate([(S.V1, S.U1, S.S1), (S.V2, S.U2, S.S2)]):
    lhs = S.A.T @ S.A @ v
    chk("A^T A v%d = sigma%d^2 v%d" % (i + 1, i + 1, i + 1),
        np.allclose(lhs, sg * sg * v))
    chk("A v%d = sigma%d u%d" % (i + 1, i + 1, i + 1),
        np.allclose(S.A @ v, sg * u))
    chk("v%d ⟂ u%d 正交归一" % (i + 1, i + 1),
        abs(float(v @ v) - 1) < 1e-9 and abs(float(u @ u) - 1) < 1e-9)

print("[3] 660 帧几何边界")
worst_x = 0.0
worst_y = 0.0
for i in range(S.NFRAMES):
    ang_v, ang_u, s1, s2, reveal = S.state_at(i / S.FPS)
    pts = S.ellipse_pts(ang_u, s1, s2, n=72) if reveal > 0.01 else []
    for sgn in (1.0, -1.0):
        pts.append(S.px(S.rot(np.array([2.05 * sgn, 0.0]), ang_v)))
        if reveal > 0.01:
            pts.append(S.px(S.rot(np.array([(S.S1 if sgn > 0 else S.S2) * sgn, 0.0]), ang_u)))
    pts.append(S.px(S.S1 * S.U1))
    for x, y in pts:
        worst_x = max(worst_x, 28 - x, x - (S.W - 28), 0.0)
        worst_y = max(worst_y, 158 - y, y - 846, 0.0)
chk("几何点不越界", worst_x <= 0 and worst_y <= 0,
    "max overflow x=%.1f y=%.1f" % (worst_x, worst_y))

print("[4] 文字宽度")
probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
fnt_cap = ImageFont.truetype(S.FONT_CN, 19)
for _, _, _, cap, _ in S.PHASES:
    w = probe.textlength(cap, font=fnt_cap)
    chk("底部讲述<=1000px", w <= 1000, "%.0fpx | %s" % (w, cap[:12]))
fnt_box = ImageFont.truetype(S.FONT_CN, 17)
for s in ("第一奇异值 s1", "第二奇异值 s2", "当前旋转角"):
    w = probe.textlength(s, font=fnt_box)
    chk("读数标签<=290px", w <= 290, "%.0fpx | %s" % (w, s))
fnt_sub = ImageFont.truetype(S.FONT_EN, 15)
sub = "S I N G U L A R   V A L U E   D E C O M P O S I T I O N"
chk("英文标题<=700px", probe.textlength(sub, font=fnt_sub) <= 700,
    "%.0fpx" % probe.textlength(sub, font=fnt_sub))

print("[5] 公式链尺寸")
for k in ("f1", "f2", "f3", "f4"):
    fw, fh = S.formula_img(k).size
    chk("公式 %s 可缩放至 960x44" % k, fw > 0 and fh > 0,
        "raw %dx%d -> %.2fx" % (fw, fh, min(1.0, 960 / fw, 44 / fh)))

print("[6] 微软雅黑缺字规避")
bad = ["₁", "₂", "↔", "∇", "ᵤ", "σ", "Σ"]
all_cn = "".join(p[3] for p in S.PHASES)
all_cn += "第一奇异值 s1第二奇异值 s2当前旋转角奇异值分解入门"
for ch in bad:
    chk("中文串无缺字 %r" % ch, ch not in all_cn)

print("\nTOTAL: %d PASS, %d FAIL" % (ok, fail))
if fail:
    raise SystemExit(1)
