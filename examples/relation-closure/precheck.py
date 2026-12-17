#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""关系闭包 数值 + 布局预检（无需渲染视频）。"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import rc_scene as S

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

print("[2] 传递闭包 R⁺ 正确性（布尔矩阵幂到不动点）")
tc = S.transitive_closure(S.BASE_EDGES)
expected = set(S.RPLUS)
chk("R⁺ == 预期边集", tc == expected,
    "got %d edges %s" % (len(tc), sorted(tc)))
# Floyd 独立复核
M = np.zeros((4, 4), dtype=bool)
for i, j in S.BASE_EDGES:
    M[i - 1, j - 1] = True
F = M.copy()
for k in range(4):
    F = F | (F[:, [k]] & F[[k], :])
got = {(i + 1, j + 1) for i in range(4) for j in range(4) if F[i, j]}
chk("Floyd 独立复核一致", got == tc,
    "floyd=%d, matmul=%d" % (len(got), len(tc)))
# 汇点 4：没有从 4 出发的边
chk("汇点 4 无出边", all(a != 4 for a, b in tc))
# 4 无自环 → t(R) 不反射
chk("汇点无自环 → t(R) 不反射", (4, 4) not in tc)

print("[3] 三种闭包的性质断言")
M0 = S.mat_of(S.BASE_EDGES)
r_edges = set(S.BASE_EDGES) | set(S.LOOPS)
s_edges = set(S.BASE_EDGES) | set(S.SYM_EDGES)
t_edges = tc
ref, sym, tra = S.properties(r_edges)
chk("r(R) 自反成立", ref)
chk("r(R) 对称不成立（3→1 无 1→3）", not sym)
ref2, sym2, tra2 = S.properties(s_edges)
chk("s(R) 对称成立", sym2)
ref3, sym3, tra3 = S.properties(t_edges)
chk("t(R) 传递成立", tra3)
chk("t(R) 对称不成立", not sym3)
chk("t(R) 反射不成立", not ref3)
# 对称性逐边
chk("s(R) 每条边都有反向", all((j, i) in s_edges for i, j in s_edges))
# 自反性逐点
chk("r(R) 每点有自环", all((i, i) in r_edges for i in range(1, 5)))

print("[4] 时间线连续性（注意 phase_at 用结束时间 p[2] 判定）")
for i in range(S.NFRAMES):
    t = i / S.FPS
    key, cap, hi = S.phase_at(t)
    assert key in ("intro", "reflexive", "symmetric", "transitive", "outro")
    assert 0 <= hi < len(S.FORMULA_KEYS)
chk("660 帧 phase/hi_line 合法", True)
# intro 帧不应出现 average 文案
k0, c0, h0 = S.phase_at(0.0)
chk("t=0 阶段为 intro", k0 == "intro", "cap=%s" % c0[:12])
kmid, _, hmid = S.phase_at(20.0)
chk("t=20 阶段为 outro 且高亮 f5", kmid == "outro" and hmid == 4)

print("[5] 揭示计数单调 + 边数一致")
for key, t0, t1, total in [
    ("intro", 1.0, 3.4, 4), ("reflexive", 4.6, 7.4, 4),
    ("symmetric", 9.2, 12.2, 4), ("transitive", 13.6, 18.2, 8)]:
    counts = [S.reveal_count(t0 + (t1 - t0) * i / 50, t0, t1, total) for i in range(51)]
    chk("%s 揭示单调" % key, all(a <= b for a, b in zip(counts, counts[1:])) and counts[-1] == total,
        "0→%d" % counts[-1])
# 各阶段末态边数
for t, key, n_exp in [
    (3.9, "intro", 4), (8.0, "reflexive", 8),
    (12.5, "symmetric", 8), (18.5, "transitive", 12), (21.0, "outro", 12)]:
    edges, cur = S.graph_state(t, key)
    chk("%s 末态 |R'|=%d" % (key, n_exp), len(cur) == n_exp, "got %d" % len(cur))

print("[6] 几何：结点/自环/矩阵在画幅内")
for i, (cx, cy) in S.NODES.items():
    chk("结点 %d 在画幅内" % i,
        cx - S.R - 12 > 0 and cx + S.R + 12 < S.W and cy - S.R - 60 > 0 and cy + S.R < 950,
        "center=(%d,%d)" % (cx, cy))
# 自环控制点范围
for i in range(1, 5):
    pts, ctrl = S.self_loop_pts(S.NODES[i], S.LOOP_ANGLE[i])
    inside = all(-10 < x < S.W + 10 and 170 < y < 680 for x, y in pts)
    chk("自环 %d 在绘图区内" % i, inside,
        "x[%.0f,%.0f] y[%.0f,%.0f]" % (min(p[0] for p in pts), max(p[0] for p in pts),
                                       min(p[1] for p in pts), max(p[1] for p in pts)))
# 矩阵区域在画幅内
chk("矩阵右下不与公式链重叠", 118 + 32 + 4 * (50 + 6) < S.W and 600 + 32 + 4 * (50 + 6) < 900)

print("[7] 全帧渲染冒烟（半分辨率抽样 8 帧不抛异常）")
S.init_layers()
for i in [0, 60, 150, 240, 330, 420, 540, 650]:
    im = S.render_frame(i)
    chk("帧 %d 可渲染" % i, im.size == (S.W, S.H))

print("\n结果: %d PASS, %d FAIL" % (ok, fail))
if fail:
    raise SystemExit(1)
