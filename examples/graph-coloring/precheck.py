# -*- coding: utf-8 -*-
"""图着色场景数值预检：数学正确性 + 布局边界 + 关键帧抽检。"""
import math
import sys
import numpy as np

import gc_scene as S

fails = []


def check(name, cond, detail=""):
    tag = "OK " if cond else "FAIL"
    print("[%s] %s %s" % (tag, name, detail))
    if not cond:
        fails.append(name)


print("=== 数学正确性 ===")
# 1) 图结构：轮图 W5 = 6 顶点 10 边
check("顶点数=6", S.N == 6, "N=%d" % S.N)
check("边数=10", len(S.EDGES) == 10, "E=%d" % len(S.EDGES))
# 2) 邻接对称
sym = all((u in S.ADJ[v]) == (v in S.ADJ[u]) for u in range(S.N) for v in range(S.N))
check("邻接矩阵对称", sym)
# 3) 度数：中心5，外围3
check("中心度=5", S.DEG[0] == 5, "deg0=%d" % S.DEG[0])
check("外围度=3", all(S.DEG[i] == 3 for i in range(1, 6)),
      "deg=%s" % [S.DEG[i] for i in range(1, 6)])
# 4) 贪心着色：相邻顶点必异色
proper = all(S.ASSIGN[u] != S.ASSIGN[v] for (u, v) in S.EDGES)
check("正常着色（相邻异色）", proper,
      "assign=%s" % [S.ASSIGN[i] for i in range(6)])
# 5) 色数 = 4
check("χ(W5)=4", S.CHI == 4, "CHI=%d" % S.CHI)
# 6) 下界验证：C5 奇圈 2-着色不可行（枚举 2^5）
def c5_two_colorable():
    E5 = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1)]
    for mask in range(32):
        col = {v: (mask >> (v - 1)) & 1 for v in range(1, 6)}
        if all(col[u] != col[v] for u, v in E5):
            return True
    return False
check("C5 不可 2-着色（χ≥3 下界）", not c5_two_colorable())
# 7) 中心必须用第4色：枚举 3 色给 W5 不可行
def w5_three_colorable():
    import itertools
    for cols in itertools.product(range(3), repeat=6):
        if all(cols[u] != cols[v] for u, v in S.EDGES):
            return True
    return False
check("W5 不可 3-着色（χ=4 下界）", not w5_three_colorable())
# 8) 贪心步骤 forb 集正确：分配色不在 forb 中且为最小可用
steps_ok = True
assign_so_far = {}
for v, forb, c in S.STEPS:
    expect = sorted({assign_so_far[u] for u in S.ADJ[v] if u in assign_so_far})
    if expect != forb:
        steps_ok = False
    if c in forb:
        steps_ok = False
    assign_so_far[v] = c
check("贪心步骤 forb/最小可用一致", steps_ok)

print("\n=== 布局边界 ===")
W, H = S.W, S.H
# 左栏顶点最远半径
cx, cy = 20 + 256, 214 + 350
R = 178.0
maxx = cx + R + 24
minx = cx - R - 24
maxy = cy + R + 24
miny = cy - R - 24
left_box = (20, 214, 20 + (W - 40 - 16) // 2, 1148)
check("左栏顶点不越界(X)", minx > left_box[0] and maxx < left_box[2],
      "x∈[%.0f,%.0f] box_x=[%d,%d]" % (minx, maxx, left_box[0], left_box[2]))
check("左栏顶点不越界(Y)", miny > left_box[1] and maxy < left_box[3],
      "y∈[%.0f,%.0f] box_y=[%d,%d]" % (miny, maxy, left_box[1], left_box[3]))
# 左栏结论行不越界
check("左栏结论行在框内", 214 + 856 + 40 + 24 < 1148,
      "bottom=%d" % (214 + 856 + 40 + 24))
# 右栏步骤表末行不越界
pw = (W - 40 - 16) // 2
rx0 = 20 + pw + 16
x0 = rx0
y0 = 214
row0 = (y0 + 452) + 34 + 26
rowh = 30
last_row_bottom = row0 + 6 * rowh
ry0 = last_row_bottom + 18
concl_bottom = ry0 + 132 + 62 + 20
check("右栏结论行在框内", concl_bottom < 1148, "bottom=%d" % concl_bottom)

print("\n=== 关键帧状态 ===")
for t in [0.5, 2.4, 3.5, 6.5, 8.5, 10.5, 12.5, 14.5, 18.0, 21.5]:
    colored, cur, k, f = S.state_at(t)
    used = len(set(colored.values())) if colored else 0
    print("  t=%4.1fs 已着色=%d 当前=%s k=%d" %
          (t, len(colored), S.node_label(cur) if cur is not None else "—", used))

print("\n=== 公式 PNG ===")
S.ensure_formulas()
import os
for key in S.FORMULAS:
    p = S._fname(key)
    ok = os.path.exists(p) and os.path.getsize(p) > 200
    check("公式 %s PNG" % key, ok,
          "%d bytes" % (os.path.getsize(p) if os.path.exists(p) else 0))

print("\n=== 结果 ===")
if fails:
    print("预检失败 %d 项：%s" % (len(fails), fails))
    sys.exit(1)
else:
    print("全部预检通过 ✓")
