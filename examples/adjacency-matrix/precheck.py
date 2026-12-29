#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""邻接矩阵 数值预检：无向图 G 与有向图 D 的全部数学断言 + 矩阵幂迹序列。"""
import numpy as np

V = ["1", "2", "3", "4", "5"]
N = 5
# 无向图：五边形外圈 + 弦 1-3（唯一三角形 1-2-3）
EDGES = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1), (1, 3)]
# 有向图：外圈顺时针 1->2->3->4->5->1 + 弦 3->1
DEDGES = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1), (3, 1)]

A = np.zeros((N, N), dtype=int)
for u, v in EDGES:
    A[u - 1, v - 1] = A[v - 1, u - 1] = 1
D = np.zeros((N, N), dtype=int)
for u, v in DEDGES:
    D[u - 1, v - 1] = 1

A2 = A @ A
A3 = A2 @ A
D2 = D @ D
D3 = D2 @ D

ok = 0
total = 0
def chk(name, cond):
    global ok, total
    total += 1
    if cond:
        ok += 1
    else:
        print("FAIL:", name)

chk("A symmetric", np.array_equal(A, A.T))
chk("diag(A)=0", np.all(np.diag(A) == 0))
chk("sum(A)=2|E|=12", A.sum() == 2 * len(EDGES) == 12)
chk("row sums = degrees [3,2,3,2,2]", list(A.sum(axis=1)) == [3, 2, 3, 2, 2])
chk("A2 symmetric", np.array_equal(A2, A2.T))
chk("diag(A2)=degrees", np.array_equal(np.diag(A2), A.sum(axis=1)))
chk("trace(A2)=2|E|", np.trace(A2) == 12)
chk("A2[1,4]=2", A2[0, 3] == 2)
chk("A2[1,5]=0", A2[0, 4] == 0)
chk("A2 row1 sum=7", A2[0].sum() == 7)
chk("trace(A3)=6", np.trace(A3) == 6)
chk("diag(A3)=[2,2,2,0,0]", list(np.diag(A3)) == [2, 2, 2, 0, 0])
chk("A+A2 offdiag > 0 (connected diam<=2)",
    np.all((A + A2)[~np.eye(N, dtype=bool)] > 0))
chk("D asymmetric", not np.array_equal(D, D.T))
chk("sum(D)=|E|=6", D.sum() == len(DEDGES) == 6)
chk("D row sums (out) [1,1,2,1,1]", list(D.sum(axis=1)) == [1, 1, 2, 1, 1])
chk("D col sums (in) [2,1,1,1,1]", list(D.sum(axis=0)) == [2, 1, 1, 1, 1])
chk("trace(D3)=3 (one directed 3-cycle)", np.trace(D3) == 3)

# 2-step walks enumeration cross-check
def walks2(u, v):
    return [k for k in range(1, N + 1) if A[u - 1, k - 1] and A[k - 1, v - 1]]

chk("walks2(1,4)=[3,5]", walks2(1, 4) == [3, 5])
chk("walks2(1,5)=[]", walks2(1, 5) == [])
for u in range(1, N + 1):
    for v in range(1, N + 1):
        chk("walks2 count (%d,%d)" % (u, v), len(walks2(u, v)) == A2[u - 1, v - 1])

# closed 3-walks enumeration
tri = [(i, j, k) for i in range(1, 6) for j in range(1, 6) for k in range(1, 6)
       if A[i - 1, j - 1] and A[j - 1, k - 1] and A[k - 1, i - 1]]
chk("closed 3-walks = 6", len(tri) == 6)
chk("triangle count = 1", sum(1 for i in range(1, 6) for j in range(i + 1, 6)
                             for k in range(j + 1, 6)
                             if A[i - 1, j - 1] and A[j - 1, k - 1] and A[k - 1, i - 1]) == 1)

print("A =\n", A)
print("A^2 =\n", A2)
print("A^3 =\n", A3)
print("D =\n", D)
traces = [int(np.trace(np.linalg.matrix_power(A, k))) for k in range(1, 13)]
print("trace(A^k), k=1..12:", traces)
print("PRECHECK: %d/%d passed" % (ok, total))
assert ok == total
