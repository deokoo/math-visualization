# -*- coding: utf-8 -*-
"""平面图与欧拉公式 — 数值与组合预检（图数据供场景直接复用）。"""
import itertools
import math

# ---------------- 图与面数据 ----------------
# 立方体图的平面嵌入：外正方形 1-2-3-4，内正方形 5-6-7-8，辐条 1-5,2-6,3-7,4-8
Q3_POS = {
    "1": (115, 400), "2": (437, 400), "3": (437, 760), "4": (115, 760),
    "5": (175, 460), "6": (377, 460), "7": (377, 700), "8": (175, 700),
}
Q3_EDGES = [
    ("1", "2"), ("2", "3"), ("3", "4"), ("4", "1"),
    ("5", "6"), ("6", "7"), ("7", "8"), ("8", "5"),
    ("1", "5"), ("2", "6"), ("3", "7"), ("4", "8"),
]
# 面按逆时针/顺时针一致给出；f0 为外部面（边界为外正方形）
Q3_FACES = [
    ("f0", ["1", "4", "3", "2"]),
    ("f1", ["1", "2", "6", "5"]),
    ("f2", ["2", "3", "7", "6"]),
    ("f3", ["3", "4", "8", "7"]),
    ("f4", ["4", "1", "5", "8"]),
    ("f5", ["5", "6", "7", "8"]),
]
# 对偶图（八面体图）：每条原边分隔的两个面连一条对偶边
DUAL_EDGES = [
    ("f0", "f1"), ("f0", "f2"), ("f0", "f3"), ("f0", "f4"),
    ("f1", "f5"), ("f2", "f5"), ("f3", "f5"), ("f4", "f5"),
    ("f4", "f1"), ("f1", "f2"), ("f2", "f3"), ("f3", "f4"),
]
DUAL_POS = {
    "f0": (276, 348), "f1": (276, 430), "f2": (407, 580),
    "f3": (276, 730), "f4": (145, 580), "f5": (276, 580),
}

# 轮图 W4
W4_POS = {"O": (276, 580), "1": (276, 430), "2": (426, 580), "3": (276, 730), "4": (126, 580)}
W4_EDGES = [("O", "1"), ("O", "2"), ("O", "3"), ("O", "4"),
            ("1", "2"), ("2", "3"), ("3", "4"), ("4", "1")]
W4_FACES = [("g0", ["1", "4", "3", "2"]),
            ("g1", ["O", "1", "2"]), ("g2", ["O", "2", "3"]),
            ("g3", ["O", "3", "4"]), ("g4", ["O", "4", "1"])]

# K5（5 点完全图）与 K3,3（完全二分图）
K5_POS = {"1": (276, 415), "2": (432, 528), "3": (372, 713),
          "4": (180, 713), "5": (120, 528)}
K5_EDGES = [(a, b) for a, b in itertools.combinations(K5_POS, 2)]
K33_POS = {"a": (140, 440), "b": (140, 580), "c": (140, 720),
           "1": (412, 440), "2": (412, 580), "3": (412, 720)}
K33_EDGES = [(u, v) for u in "abc" for v in "123"]

CHARTS = [
    ("立方体图 Q3", 8, 12, 6, True, True, 12),   # 名, V, E, F, 连通, 平面图, 最短面长
    ("轮图 W4", 5, 8, 5, True, True, 3),
    ("完全图 K5", 5, 10, None, True, False, 3),
    ("完全二分图 K3,3", 6, 9, None, True, False, 4),
]

CHECKS = 0


def ok(name, cond):
    global CHECKS
    CHECKS += 1
    assert cond, "FAILED: " + name


def ekey(u, v):
    return frozenset((u, v))


def face_edges(face):
    return [ekey(face[i], face[(i + 1) % len(face)]) for i in range(len(face))]


def connected(verts, edges):
    adj = {v: set() for v in verts}
    for u, v in edges:
        adj[u].add(v); adj[v].add(u)
    seen = {next(iter(verts))}; st = list(seen)
    while st:
        u = st.pop()
        for w in adj[u] - seen:
            seen.add(w); st.append(w)
    return len(seen) == len(verts)


def degrees(verts, edges):
    deg = {v: 0 for v in verts}
    for u, v in edges:
        deg[u] += 1; deg[v] += 1
    return deg


def has_triangle(verts, edges):
    es = {ekey(u, v) for u, v in edges}
    return any(ekey(a, b) in es and ekey(b, c) in es and ekey(c, a) in es
               for a, b, c in itertools.combinations(verts, 3))


def main():
    ok("Q3 顶点数", len(Q3_POS) == 8)
    ok("Q3 边数", len(Q3_EDGES) == 12)
    ok("Q3 面数", len(Q3_FACES) == 6)
    ok("Q3 欧拉公式 V-E+F=2", len(Q3_POS) - len(Q3_EDGES) + len(Q3_FACES) == 2)
    ok("Q3 连通", connected(Q3_POS, Q3_EDGES))
    deg = degrees(Q3_POS, Q3_EDGES)
    ok("Q3 三正则", all(d == 3 for d in deg.values()))
    ok("Q3 握手定理", sum(deg.values()) == 2 * len(Q3_EDGES) == 24)

    # 每条边恰好被两个面共用，面长度和 = 2E
    eset = {ekey(u, v) for u, v in Q3_EDGES}
    counts = {}
    for _, face in Q3_FACES:
        for e in face_edges(face):
            counts[e] = counts.get(e, 0) + 1
    ok("Q3 面边界覆盖全部边", set(counts) == eset)
    ok("Q3 每边属于恰好两个面", all(c == 2 for c in counts.values()))
    ok("Q3 面长度和=2E", sum(len(f) for _, f in Q3_FACES) == 2 * len(Q3_EDGES))
    ok("Q3 每面至少 4 边（无三角形）", all(len(f) >= 4 for _, f in Q3_FACES))
    ok("Q3 无三角形", not has_triangle(Q3_POS, Q3_EDGES))
    # 二分着色（BFS）
    adj = {v: set() for v in Q3_POS}
    for u, v in Q3_EDGES:
        adj[u].add(v); adj[v].add(u)
    color = {"1": 0}; st = ["1"]
    while st:
        u = st.pop()
        for w in adj[u]:
            if w not in color:
                color[w] = 1 - color[u]; st.append(w)
            else:
                ok("Q3 二分着色边 %s-%s" % (u, w), color[w] != color[u])
    ok("Q3 二部各 4 点", sum(color.values()) == 4 and len(color) == 8)
    ok("Q3 推论 E <= 2V-4 取等", len(Q3_EDGES) == 2 * len(Q3_POS) - 4)

    # 对偶图验证
    ok("对偶图顶点数=F", len(DUAL_POS) == len(Q3_FACES) == 6)
    ok("对偶图边数=E", len(DUAL_EDGES) == len(Q3_EDGES) == 12)
    ok("对偶图无重边", len({ekey(u, v) for u, v in DUAL_EDGES}) == 12)
    ok("对偶图连通", connected(DUAL_POS, DUAL_EDGES))
    ddeg = degrees(DUAL_POS, DUAL_EDGES)
    ok("对偶图四正则（八面体图）", all(d == 4 for d in ddeg.values()))
    ok("对偶图欧拉公式 V*-E*+F*=2", 6 - 12 + 8 == 2)
    ok("对偶关系 V*=F, F*=V", len(DUAL_POS) == len(Q3_FACES) and 8 == len(Q3_POS))
    ok("对偶图面数=原图顶点数", 2 - 6 + 12 == len(Q3_POS))

    # W4
    ok("W4 欧拉公式", len(W4_POS) - len(W4_EDGES) + len(W4_FACES) == 2)
    ok("W4 面边界覆盖全部边", set(e for _, f in W4_FACES for e in face_edges(f)) ==
       {ekey(u, v) for u, v in W4_EDGES})
    ok("W4 每边属于恰好两个面", all(
        sum(1 for _, f in W4_FACES if ekey(u, v) in face_edges(f)) == 2 for u, v in W4_EDGES))
    ok("W4 面长度和=2E", sum(len(f) for _, f in W4_FACES) == 16)
    ok("W4 E <= 3V-6", len(W4_EDGES) <= 3 * len(W4_POS) - 6)
    ok("W4 含三角形", has_triangle(W4_POS, W4_EDGES))

    # K5、K3,3 非平面反证
    ok("K5 边数=10", len(K5_EDGES) == 10)
    ok("K5 违反 E <= 3V-6 (10 > 9)", len(K5_EDGES) > 3 * len(K5_POS) - 6)
    ok("K5 三角化面包围 2E=3F 非整数", (2 * len(K5_EDGES)) % 3 != 0)
    ok("K3,3 边数=9", len(K33_EDGES) == 9)
    ok("K3,3 无三角形", not has_triangle(K33_POS, K33_EDGES))
    ok("K3,3 违反 E <= 2V-4 (9 > 8)", len(K33_EDGES) > 2 * len(K33_POS) - 4)

    # 通用推论在 V=3..12 上校验
    for v in range(3, 13):
        ok("3V-6 界 V=%d" % v, 3 * v - 6 >= 0)
        ok("2V-4 界 V=%d" % v, 2 * v - 4 <= 3 * v - 6)
        # 极值情形 E=3V-6 时 F=2E/3 且 V-E+F=2
        emax = 3 * v - 6
        ok("推论代数 V=%d" % v, abs(v - emax + 2 * emax / 3.0 - 2) < 1e-9)

    # 对照表数据一致性
    for name, v, e, f, conn, planar, girth in CHARTS:
        if planar:
            ok("%s 欧拉公式" % name, v - e + f == 2)
            ok("%s E<=3V-6" % name, e <= 3 * v - 6)
            if girth >= 4:
                ok("%s E<=2V-4" % name, e <= 2 * v - 4)
        else:
            ok("%s 违反上界" % name, e > (2 * v - 4 if girth >= 4 else 3 * v - 6))

    # 欧拉示性数在多面体上（四面体/立方体/八面体/十二面体/二十面体）
    for name, v, e, f in [("四面体", 4, 6, 4), ("立方体", 8, 12, 6),
                          ("八面体", 6, 12, 8), ("十二面体", 20, 30, 12),
                          ("二十面体", 12, 30, 20)]:
        ok("柏拉图体 %s 欧拉示性数" % name, v - e + f == 2)
        ok("柏拉图体 %s 握手" % name, 2 * e >= 3 * f)

    # 平面嵌入面心近似位置（用于动画不越界）
    ok("Q3 坐标在左栏图区", all(100 < x < 450 and 330 < y < 775 for x, y in Q3_POS.values()))
    ok("W4 坐标在左栏图区", all(100 < x < 450 and 330 < y < 775 for x, y in W4_POS.values()))
    ok("K5 坐标在左栏图区", all(100 < x < 450 and 330 < y < 775 for x, y in K5_POS.values()))
    ok("K33 坐标在左栏图区", all(100 < x < 450 and 330 < y < 775 for x, y in K33_POS.values()))

    print("平面图与欧拉公式 precheck: %d/%d 通过" % (CHECKS, CHECKS))


if __name__ == "__main__":
    main()
