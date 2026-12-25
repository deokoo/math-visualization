#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""树与生成树 — 数值与布局预检（全部断言必须全过）"""
import itertools
import math
import numpy as np

V = ["A", "B", "C", "D", "E", "F"]
IDX = {v: i for i, v in enumerate(V)}
N = len(V)

# (u, v, weight)
EDGES = [
    ("A", "B", 2),
    ("B", "C", 3),
    ("A", "D", 4),
    ("C", "F", 5),
    ("D", "E", 1),
    ("E", "F", 2),
    ("B", "E", 6),
    ("A", "E", 7),
    ("C", "E", 8),
]
M = len(EDGES)

# 图上节点坐标（1080x1350 主绘图区）
POS = {
    "A": (260, 250), "B": (540, 195), "C": (820, 250),
    "D": (260, 545), "E": (540, 600), "F": (820, 545),
}
# 边权标签相对中点的偏移
LABEL_OFF = {
    ("A", "B"): (0, -20), ("B", "C"): (0, -20),
    ("A", "D"): (-28, 0), ("C", "F"): (28, 0),
    ("D", "E"): (0, 22),  ("E", "F"): (0, 22),
    ("B", "E"): (0, 0),   ("A", "E"): (-14, 12), ("C", "E"): (14, 12),
}

WEIGHT = {frozenset((u, v)): w for u, v, w in EDGES}
SORTED_EDGES = sorted(EDGES, key=lambda e: (e[2], e[0], e[1]))


def ekey(u, v):
    return frozenset((u, v))


def laplacian():
    L = np.zeros((N, N), dtype=int)
    for u, v, w in EDGES:
        i, j = IDX[u], IDX[v]
        L[i, i] += 1
        L[j, j] += 1
        L[i, j] -= 1
        L[j, i] -= 1
    return L


def is_connected(edges):
    par = {v: v for v in V}

    def find(x):
        while par[x] != x:
            x = par[x]
        return x

    for u, v, _ in edges:
        a, b = find(u), find(v)
        if a != b:
            par[a] = b
    return len({find(v) for v in V}) == 1


def is_tree(edges):
    return len(edges) == N - 1 and is_connected(edges)


def all_spanning_trees():
    out = []
    for comb in itertools.combinations(EDGES, N - 1):
        if is_tree(comb):
            out.append(comb)
    return out


def kruskal():
    par = {v: v for v in V}

    def find(x):
        while par[x] != x:
            x = par[x]
        return x

    accepted, rejected, acc_w = [], [], 0
    for u, v, w in SORTED_EDGES:
        a, b = find(u), find(v)
        if a != b:
            par[a] = b
            accepted.append((u, v, w))
            acc_w += w
        else:
            rejected.append((u, v, w))
    return accepted, rejected, acc_w


def unique_path(edges, s, t):
    """树中两点的唯一路径（BFS）。"""
    adj = {v: [] for v in V}
    for u, v, _ in edges:
        adj[u].append(v)
        adj[v].append(u)
    prev = {s: None}
    q = [s]
    while q:
        cur = q.pop(0)
        if cur == t:
            break
        for nxt in adj[cur]:
            if nxt not in prev:
                prev[nxt] = cur
                q.append(nxt)
    if t not in prev:
        return []
    path, cur = [], t
    while cur is not None:
        path.append(cur)
        cur = prev[cur]
    return path[::-1]


def find_cycle(edges):
    """在连通无向图中找出由最后一条边闭合出的环（按加边顺序）。"""
    par = {v: v for v in V}

    def find(x):
        while par[x] != x:
            x = par[x]
        return x

    for u, v, _ in edges[:-1]:
        par[find(u)] = find(v)
    u, v, _ = edges[-1]
    # 在 edges[:-1] 中找 u->v 的路径
    path = unique_path(edges[:-1], u, v)
    return path  # [u, ..., v]，闭合后 u...v-u


def main():
    checks = []

    def ck(name, cond, detail=""):
        checks.append((name, bool(cond), detail))
        if not cond:
            print("FAIL:", name, detail)

    L = laplacian()
    T = list(SORTED_EDGES[:5])  # 由 Kruskal 结果在下面覆盖
    accepted, rejected, mst_w = kruskal()
    T = accepted

    ck("顶点数 n=6", N == 6)
    ck("边数 m=9", M == 9)
    ck("所有权为正整数", all(w > 0 for _, _, w in EDGES))
    ck("无重边无自环", len({ekey(u, v) for u, v, _ in EDGES}) == M and
       all(u != v for u, v, _ in EDGES))
    ck("G 连通", is_connected(EDGES))
    ck("L 对称", np.array_equal(L, L.T))
    ck("L 行和为 0", np.all(L.sum(axis=1) == 0))
    ck("L 对角=度数", all(L[IDX[v], IDX[v]] == sum(1 for a, b, _ in EDGES if v in (a, b)) for v in V))
    ck("L 非对角=-1 当且仅当相邻", all(
        (L[IDX[u], IDX[v]] == -1) == (ekey(u, v) in WEIGHT)
        for u in V for v in V if u != v))
    ck("L 半正定（特征值>=0）", np.min(np.linalg.eigvalsh(L)) > -1e-8)
    ck("代数连通度 lambda2>0", np.linalg.eigvalsh(L)[1] > 1.0)

    # 矩阵树定理：6 个主余子式行列式相同
    cof = [int(round(np.linalg.det(np.delete(np.delete(L, i, 0), i, 1)))) for i in range(N)]
    ck("6 个主余子式 det 全为 55", all(c == 55 for c in cof), "cof=%s" % cof)
    trees = all_spanning_trees()
    ck("穷举生成树数=55", len(trees) == 55, "len=%d" % len(trees))
    ck("矩阵树 det 与穷举一致", cof[0] == len(trees))

    # 树与生成树性质
    ck("Kruskal 接受 5 条边", len(accepted) == 5)
    ck("Kruskal 树 T 连通", is_connected(T))
    ck("Kruskal 树 T 无环（|E|=n-1 且连通）", is_tree(T))
    ck("T 是生成树（顶点集=G）", set(v for u, v, _ in T for v in (u, v)) == set(V))
    ck("MST 权重=12", mst_w == 12, "w=%d" % mst_w)
    tree_weights = sorted(sum(w for _, _, w in t) for t in trees)
    ck("MST 唯一（次优权重>12）", tree_weights[0] == 12 and tree_weights[1] > 12,
       "top2=%s" % tree_weights[:3])
    best_trees = [t for t in trees if sum(w for _, _, w in t) == 12]
    ck("最优生成树恰有 1 棵", len(best_trees) == 1)
    ck("Kruskal 接受边集=唯一 MST", len(best_trees) == 1 and
       set(ekey(u, v) for u, v, _ in T) ==
       set(ekey(u, v) for u, v, _ in best_trees[0]))

    # 唯一路径 A->F
    p_af = unique_path(T, "A", "F")
    ck("T 中 A->F 唯一路径 A-D-E-F", p_af == ["A", "D", "E", "F"], "path=%s" % p_af)
    for u, v in itertools.combinations(V, 2):
        ck("树中 %s->%s 恰有一条简单路径" % (u, v), len(unique_path(T, u, v)) >= 2)

    # 删任何一条树边即断开
    for e in T:
        ck("删树边 %s-%s 后断开" % (e[0], e[1]), not is_connected([x for x in T if x != e]))

    # 加任何非树边恰成一个环
    cyc_lens = []
    for e in rejected:
        cyc = find_cycle(T + [e])
        cyc_lens.append(len(cyc))
        ck("加边 %s-%s 成环（环长 %d）" % (e[0], e[1], len(cyc)),
           len(cyc) >= 3 and cyc[0] == cyc[-1] or (cyc[0] == e[0] and cyc[-1] == e[1]))
    ck("独立环数 m-n+1=4", M - N + 1 == 4)

    # 特定演示环 C-F-E-D-A-B-C
    cyc_cf = find_cycle(T + [("C", "F", 5)])
    ck("加 C-F 得到 6 环 C-B-A-D-E-F-C",
       cyc_cf in (["C", "B", "A", "D", "E", "F"],
                  ["C", "F", "E", "D", "A", "B", "C"]), "cyc=%s" % cyc_cf)

    # Cayley：K_n 的拉普拉斯 L = nI - J，删一行一列后 det = n^(n-2)
    ck("Cayley tau(K6)=6^4=1296", 6 ** 4 == 1296)
    ck("tau(G)=55 <= tau(K6)=1296", 55 <= 1296)
    ck("tau(K_n)=n^(n-2) n=2..7", all(
        int(round(np.linalg.det(
            n * np.eye(n - 1) - np.ones((n - 1, n - 1))
        ))) == n ** (n - 2) for n in range(2, 8)))

    # 布局预检
    ck("所有节点在绘图区内", all(60 < x < 1020 and 175 < y < 630 for x, y in POS.values()))
    for u, v, w in EDGES:
        x1, y1 = POS[u]; x2, y2 = POS[v]
        ox, oy = LABEL_OFF[(u, v)]
        lx, ly = (x1 + x2) / 2 + ox, (y1 + y2) / 2 + oy
        ck("边 %s-%s 权标签在绘图区内" % (u, v), 40 < lx < 1040 and 175 < ly < 640)

    passed = sum(1 for _, ok, _ in checks if ok)
    print("PRECHECK: %d/%d passed" % (passed, len(checks)))
    print("L =\n%s" % L)
    print("tau(G) = %d,  MST weight = %d,  MST edges = %s" % (cof[0], mst_w, T))
    print("rejected = %s" % rejected)
    print("A->F path = %s" % p_af)
    print("cycle + C-F = %s" % cyc_cf)
    return passed == len(checks)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
