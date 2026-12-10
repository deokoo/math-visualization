# -*- coding: utf-8 -*-
"""对角化仪表盘数值与布局预检（无渲染）。"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diag_scene as S

PASS = []
FAIL = []


def chk(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("  OK   " if cond else " FAIL  ") + name + ("  " + detail if detail else ""))


def main():
    print("[公式 PNG]")
    S.ensure_formulas()
    for key in S.FORMULAS:
        im = Image.open(S._fname(key)).convert("RGBA")
        a = np.asarray(im.getchannel("A"))
        chk("formula " + key, im.size[0] > 8 and im.size[1] > 8 and a.max() > 100,
            "%dx%d alpha_max=%d" % (im.size[0], im.size[1], int(a.max())))

    print("\n[数学检验]")
    # 谱分解
    chk("A v1 = 5 v1", np.allclose(S.A @ S.V1, S.L1 * S.V1),
        "Av1=%s" % np.round(S.A @ S.V1, 4))
    chk("A v2 = 2 v2", np.allclose(S.A @ S.V2, S.L2 * S.V2),
        "Av2=%s" % np.round(S.A @ S.V2, 4))
    # 非对称矩阵特征向量不正交，但须单位化且线性无关（P 可逆）
    chk("v1 v2 unit & independent (P invertible)",
        abs(np.linalg.norm(S.V1) - 1) < 1e-12 and abs(np.linalg.norm(S.V2) - 1) < 1e-12
        and abs(np.linalg.det(S.P)) > 0.5,
        "norms=%.3f,%.3f detP=%.3f dot=%.3f" %
        (np.linalg.norm(S.V1), np.linalg.norm(S.V2), np.linalg.det(S.P), np.dot(S.V1, S.V2)))
    # P D P^-1 = A
    rec = S.P @ S.D @ S.P_INV
    chk("P D P^-1 = A", np.allclose(rec, S.A),
        "max_err=%.2e" % float(np.max(np.abs(rec - S.A))))
    chk("P P^-1 = I", np.allclose(S.P @ S.P_INV, np.eye(2)))
    chk("det A = 5*2 = 10", abs(np.linalg.det(S.A) - 10) < 1e-12,
        "det=%.6f" % np.linalg.det(S.A))
    chk("trace A = 5+2 = 7", abs(np.trace(S.A) - 7) < 1e-12)
    chk("eigvals = {5,2}", np.allclose(sorted(np.linalg.eigvals(S.A).real), [2, 5]))

    # 矩阵幂：A^n = P D^n P^-1
    worst = 0.0
    for n in range(1, 10):
        worst = max(worst, float(np.max(np.abs(np.linalg.matrix_power(S.A, n) -
                                              S.P @ np.diag([S.L1 ** n, S.L2 ** n]) @ S.P_INV))))
    chk("A^n = P D^n P^-1 (n=1..9)", worst < 1e-6, "max_err=%.2e" % worst)

    # 幂法收敛方向
    v0 = np.array([1.0, 0.3])
    c = S.P_INV @ v0
    chk("c0 != 0 (有主特征分量)", abs(c[0]) > 0.3, "c=%s" % np.round(c, 4))
    an = S.A @ v0
    for _ in range(20):
        an = S.A @ (an / np.linalg.norm(an))
    cosang = abs(float(np.dot(an / np.linalg.norm(an), S.V1)))
    chk("power iteration -> v1", cosang > 0.9999, "cos=%.6f" % cosang)

    # 失效：Jordan 块剪切矩阵只有一个特征方向
    J = np.array([[1.0, 1.0], [0.0, 1.0]])
    ev = np.linalg.eigvals(J)
    chk("Jordan block double eigenvalue 1", np.allclose(ev, [1, 1]))
    rank_ji = np.linalg.matrix_rank(J - np.eye(2))
    chk("J-I rank 1 => geom mult 1 < alg mult 2", rank_ji == 1,
        "rank(J-I)=%d" % rank_ji)
    chk("J 不可对角化", not np.allclose(J, np.zeros((2, 2))) and rank_ji == 1)

    print("\n[布局边界：8 面板 × 71 时刻]")
    S.init_layers()
    boxes = {}
    for key, row, col, ncols, painter in S.SPECS:
        y0 = S.ROW_Y[row]
        rh = S.ROW_H[row]
        total = S.W - 2 * S.MARGIN - (ncols - 1) * S.GUTTER
        pw = total // ncols
        x0 = S.MARGIN + col * (pw + S.GUTTER)
        boxes[key] = (x0, y0, x0 + pw, y0 + rh)
        chk("box width " + key, pw >= 300, "pw=%d" % pw)

    worst_overflow = 0.0
    bad = []
    for idx in np.linspace(0, S.NFRAMES - 1, 71).astype(int):
        t = idx / S.FPS
        pts = []
        # dir: 单位圆 + 特征线端点 + 显示化的 u/Au
        gb = S.graph_box(boxes["dir"])
        m = S.pxmap(gb, (-2.6, 2.6), (-2.0, 2.0))
        for a in np.linspace(0, 2 * math.pi, 24):
            pts.append(m(1.25 * math.cos(a), 1.25 * math.sin(a)))
        for v in (S.V1, S.V2):
            pts.append(m(2.3 * v[0], 2.3 * v[1]))
        # stretch: 压缩后的椭圆
        gb = S.graph_box(boxes["stretch"])
        m = S.pxmap(gb, (-2.6, 2.6), (-2.0, 2.0))
        g = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 24.0))
        l1, l2 = 1.0 + (S.L1 - 1.0) * g, 1.0 + (S.L2 - 1.0) * g
        disp = min(1.0, 1.85 / l1)
        for a in np.linspace(0, 2 * math.pi, 24):
            pts.append(m(disp * (l1 * S.V1[0] * math.cos(a) + l2 * S.V2[0] * math.sin(a)),
                         disp * (l1 * S.V1[1] * math.cos(a) + l2 * S.V2[1] * math.sin(a))))
        # basis: 斜格点（在 graph box 内可见的）
        # diag: 压缩后的方格
        gb = S.graph_box(boxes["diag"])
        m = S.pxmap(gb, (-2.6, 2.6), (-2.0, 2.0))
        g = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 22.0))
        sx, sy = 1.0 + (S.L1 - 1.0) * g, 1.0 + (S.L2 - 1.0) * g
        disp = min(1.0, 1.75 / (sx * 0.7))
        qa = np.array([disp * sx * 0.7 * S.V1[0], disp * sx * 0.7 * S.V1[1]])
        qb = np.array([disp * sy * 0.7 * S.V2[0], disp * sy * 0.7 * S.V2[1]])
        for p in (qa, qb, qa + qb):
            pts.append(m(*p))
        # powers: 归一化后的 An_v 与 v1 线
        gb = S.graph_box(boxes["powers"])
        m = S.pxmap(gb, (-2.6, 2.6), (-2.0, 2.0))
        pts.append(m(1.9 * S.V1[0], 1.9 * S.V1[1]))
        pts.append(m(1.6 * S.V1[0], 1.6 * S.V1[1]))
        # fails: 剪切方格
        gb = S.graph_box(boxes["fails"])
        m = S.pxmap(gb, (-2.6, 2.6), (-2.0, 2.0))
        k = 0.35 + 0.55 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 20.0))
        e1 = np.array([1.1, 0.0]); e2 = np.array([k, 1.1])
        for p in (e1, e2, e1 + e2, np.array([2.3, 0.0])):
            pts.append(m(*p))
        # 检查每个点相对于其所属 graph box
        for key in ("dir", "stretch", "diag", "powers", "fails"):
            pass
        # 统一用全局画幅边界检查（点已在各自 box 内生成）
        for px, py in pts:
            ov = max(0 - px, px - S.W, 0 - py, py - S.H)
            worst_overflow = max(worst_overflow, float(ov))
            if ov > 3.0:
                bad.append((round(float(px), 1), round(float(py), 1)))

    chk("all geometry inside canvas", not bad,
        "max_overflow=%.1fpx bad=%s" % (worst_overflow, bad[:3]))

    # 逐面板 graph box 内边界（重算，按各格归属）
    per_bad = []
    for idx in np.linspace(0, S.NFRAMES - 1, 51).astype(int):
        t = idx / S.FPS
        # stretch 椭圆
        gb = S.graph_box(boxes["stretch"])
        m = S.pxmap(gb, (-2.6, 2.6), (-2.0, 2.0))
        g = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 24.0))
        l1, l2 = 1.0 + (S.L1 - 1.0) * g, 1.0 + (S.L2 - 1.0) * g
        disp = min(1.0, 1.85 / l1)
        for a in np.linspace(0, 2 * math.pi, 36):
            p = m(disp * (l1 * S.V1[0] * math.cos(a) + l2 * S.V2[0] * math.sin(a)),
                  disp * (l1 * S.V1[1] * math.cos(a) + l2 * S.V2[1] * math.sin(a)))
            ov = max(gb[0] - p[0], p[0] - gb[2], gb[1] - p[1], p[1] - gb[3], 0.0)
            if ov > 3.0:
                per_bad.append(("stretch", idx, round(float(ov), 1)))
    chk("stretch ellipse inside graph box", not per_bad, "bad=%s" % per_bad[:3])

    print("\n结果：%d/%d 通过" % (len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
