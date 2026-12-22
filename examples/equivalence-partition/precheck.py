# -*- coding: utf-8 -*-
"""等价关系与划分 数值 + 布局预检（无需渲染视频）。"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import equiv_scene as S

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

print("[2] 等价关系三性质（穷举）")
chk("自反性 ∀a a~a", S.check_reflexive())
chk("对称性 a~b => b~a", S.check_symmetric())
chk("传递性 a~b,b~c => a~c", S.check_transitive())
chk("划分：类两两不交且并为 A", S.check_partition())
chk("类 [0]=[0,3,6]", S.CLASSES[0] == [0, 3, 6], str(S.CLASSES[0]))
chk("类 [1]=[1,4,7]", S.CLASSES[1] == [1, 4, 7], str(S.CLASSES[1]))
chk("类 [2]=[2,5]", S.CLASSES[2] == [2, 5], str(S.CLASSES[2]))
chk("R 中有序对数=22 (3²+3²+2²)", S.equiv_count() == 22, str(S.equiv_count()))

print("[3] 关系矩阵结构")
M = np.array(S.M)
chk("矩阵 8×8", M.shape == (8, 8), str(M.shape))
chk("矩阵对称", np.array_equal(M, M.T))
chk("主对角线全 1", all(M[i][i] == 1 for i in range(8)))
# 块对角：不同类之间不相关
cross = 0
for i in S.A:
    for j in S.A:
        if S.cls(i) != S.cls(j) and M[i][j] == 1:
            cross += 1
chk("块对角：类间无交叉 1", cross == 0, "cross=%d" % cross)
_upper = sum(int(M[i][j]) for i in S.A for j in S.A if i < j)
chk("上三角相关对=7 (3+3+1)", _upper == 7, "上三角 1 的个数=%d" % _upper)
chk("对角8+上7+下7=22 自洽", 8 + 2 * _upper == S.equiv_count(),
    "8+2*%d=%d vs %d" % (_upper, 8 + 2 * _upper, S.equiv_count()))

print("[4] 时间线连续性")
for i in range(S.NFRAMES):
    t = i / S.FPS
    key, cap, hi = S.phase_at(t)
    assert key in ("intro", "reflexive", "symmetric", "transitive", "partition")
    assert 0 <= hi < len(S.FORMULA_KEYS)
    pp = S.phase_progress(t, key)
    assert 0.0 <= pp <= 1.0
chk("660 帧 phase/hi/progress 合法", True)
# 阶段边界无跳变
for lo, hi, key, _, _ in S.PHASES:
    _, cap_a, _ = S.phase_at(lo)
    _, cap_b, _ = S.phase_at(hi - 1e-6)
    chk("阶段 %s 文案一致" % key, cap_a == cap_b)

print("[5] 节点与矩阵在画幅内")
for i in S.A:
    cx, cy = S.node_pos(i)
    chk("节点 %d 在画幅内" % i,
        cx - S.NR - 5 > 0 and cx + S.NR + 5 < S.W and cy - S.NR - 40 > 0 and cy + S.NR + 30 < S.BOX_Y - 30,
        "center=(%d,%d)" % (cx, cy))
chk("矩阵右下角在画幅内",
    S.MAT_X0 + S.MAT_SIZE < S.W and S.MAT_Y0 + S.MAT_SIZE < 830,
    "br=(%d,%d)" % (S.MAT_X0 + S.MAT_SIZE, S.MAT_Y0 + S.MAT_SIZE))
for bi in range(3):
    x0 = S.BOX_X[bi]
    chk("等价类盒 %d 在画幅内" % bi, x0 > 0 and x0 + S.BOX_W < S.W and S.BOX_Y + S.BOX_H < 968,
        "x=[%d,%d]" % (x0, x0 + S.BOX_W))

print("[6] 文字宽度")
probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
fnt_cap = ImageFont.truetype(S.FONT_CN, 19)
for _, _, _, cap, _ in S.PHASES:
    w = probe.textlength(cap, font=fnt_cap)
    chk("底部讲述 <= 1020px", w <= 1020, "%.0fpx | %s" % (w, cap[:14]))
fnt_en = ImageFont.truetype(S.FONT_EN, 15)
sub = "E Q U I V A L E N C E   R E L A T I O N S   &   P A R T I T I O N S"
chk("英文标题 <= 800px", probe.textlength(sub, font=fnt_en) <= 800,
    "%.0fpx" % probe.textlength(sub, font=fnt_en))
fnt_legend = ImageFont.truetype(S.FONT_EN, 17)
leg = "A = {0, 1, 2, 3, 4, 5, 6, 7}   |   a ~ b <=> a = b (mod 3)"
chk("顶部图例 <= 1000px", probe.textlength(leg, font=fnt_legend) <= 1000,
    "%.0fpx" % probe.textlength(leg, font=fnt_legend))

print("[7] 公式链尺寸")
for k in S.FORMULA_KEYS:
    fw, fh = S.formula_img(k).size
    chk("公式 %s 可缩放" % k, fw > 0 and fh > 0,
        "raw %dx%d -> %.2fx" % (fw, fh, min(1.0, (S.W - 120) / fw, 38 / fh)))

print("[8] 微软雅黑缺字规避（中文串不得含特殊字形）")
bad_chars = ["₁", "₂", "₃", "↔", "∇", "ᵤ", "σ", "Σ", "δ", "⇒", "∈", "⊔", "⊕", "≈", "∅"]
all_cn = "".join(p[3] for p in S.PHASES)
all_cn += "等价关系与划分同余的元素属于同一类用同色标出把到按除以的余数分类余数相同就算有关系记作"
all_cn += "自反每个元素都与自己有关系矩阵主对角线全是对称就有关系矩阵关于主对角线传递三块对角"
all_cn += "等价类两两不交并为全集三个类拼回这就是一个划分"
for ch in bad_chars:
    chk("中文串无缺字 %r" % ch, ch not in all_cn)

print("\nTOTAL: %d PASS, %d FAIL" % (ok, fail))
if fail:
    raise SystemExit(1)
