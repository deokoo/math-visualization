# -*- coding: utf-8 -*-
"""行列式面积仪表盘数值与布局预检（无渲染）。"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import det_scene as S

PASS = []
FAIL = []


def chk(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("  OK   " if cond else " FAIL  ") + name + ("  " + detail if detail else ""))


def det2(a, b):
    return float(a[0] * b[1] - a[1] * b[0])


def shoelace(poly):
    p = np.asarray(poly, dtype=float)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def main():
    print("[公式 PNG]")
    S.ensure_formulas()
    for key in S.FORMULAS:
        im = Image.open(S._fname(key)).convert("RGBA")
        a = np.asarray(im.getchannel("A"))
        chk("formula " + key, im.size[0] > 8 and im.size[1] > 8 and a.max() > 100,
            "%dx%d alpha_max=%d" % (im.size[0], im.size[1], int(a.max())))

    print("\n[数值检验]")
    # 1 signed area
    a, b = (1.45, 0.40), (-0.35, 1.10)
    poly = [np.zeros(2), np.array(a), np.array(a) + np.array(b), np.array(b)]
    chk("det = signed parallelogram area", abs(det2(a, b) - shoelace(poly)) < 1e-10,
        "det=%.6f area=%.6f" % (det2(a, b), shoelace(poly)))

    # shear / rotation / scale
    for k in np.linspace(-1.2, 1.2, 25):
        if abs(det2((1, 0), (k, 1)) - 1.0) > 1e-12:
            chk("shear det=1", False, "k=%s" % k)
            break
    else:
        chk("shear det=1 (25 samples)", True)

    for th in np.linspace(0, 2 * math.pi, 37):
        va = (math.cos(th), math.sin(th))
        vb = (-math.sin(th), math.cos(th))
        if abs(det2(va, vb) - 1.0) > 1e-12:
            chk("rotation det=1", False, "theta=%s" % th)
            break
    else:
        chk("rotation det=1 (37 samples)", True)

    chk("diag det = sx*sy", abs(det2((1.3, 0), (0, 0.9)) - 1.3 * 0.9) < 1e-12)

    for ph in np.linspace(-0.5, 0.5, 21):
        c, s = math.cos(2 * ph), math.sin(2 * ph)
        if abs(det2((c, s), (s, -c)) + 1.0) > 1e-12:
            chk("reflection det=-1", False, "phi=%s" % ph)
            break
    else:
        chk("reflection det=-1 (21 samples)", True)

    aa = np.array([0.98, 0.40])
    for delta in np.linspace(-0.6, 0.6, 25):
        bb = 1.25 * aa + delta * np.array([-aa[1], aa[0]])
        if abs(det2(aa, bb) - delta * np.dot(aa, aa)) > 1e-10:
            chk("collapse det = delta*|a|^2", False, "delta=%s" % delta)
            break
    else:
        chk("collapse det = delta*|a|^2 (25 samples)", True)

    worst = 0.0
    for k in np.linspace(-0.8, 0.8, 33):
        A = np.array([[1.20, 0.25], [0.0, 0.85]])
        B = np.array([[1.05, k], [0.0, 0.95]])
        worst = max(worst, abs(np.linalg.det(A @ B) - np.linalg.det(A) * np.linalg.det(B)))
    chk("det(AB) = detA*detB (33 samples)", worst < 1e-10, "max_err=%.2e" % worst)

    u = np.array([1.30, 0.10, 0.0])
    v = np.array([0.15, 1.10, 0.02])
    for wz in np.linspace(0.6, 1.2, 21):
        w = np.array([0.02, 0.08, wz])
        vol = abs(np.linalg.det(np.column_stack([u, v, w])))
        base = np.linalg.norm(np.cross(u, v))
        height = abs(np.dot(w, np.cross(u, v))) / base
        if abs(vol - base * height) > 1e-10:
            chk("3D volume = base*height", False, "wz=%s" % wz)
            break
    else:
        chk("3D volume = base*height (21 samples)", True)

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

    worst_overflow = 0.0
    bad = []
    for idx in np.linspace(0, S.NFRAMES - 1, 71).astype(int):
        t = idx / S.FPS
        for key, row, col, ncols, painter in S.SPECS:
            gb = S.graph_box(boxes[key])
            m = S.pxmap(gb, (-2.6, 2.6), (-2.0, 2.0))
            if key == "area":
                va = (1.45 + 0.18 * math.sin(2 * math.pi * t / 17.0),
                      0.40 + 0.18 * math.sin(2 * math.pi * t / 23.0 + 0.4))
                vb = (-0.35 + 0.20 * math.sin(2 * math.pi * t / 19.0 + 1.0),
                      1.10 + 0.15 * math.sin(2 * math.pi * t / 21.0))
                pts = [va, vb, (va[0] + vb[0], va[1] + vb[1])]
            elif key == "shear":
                k = 1.05 * math.sin(2 * math.pi * t / 18.0)
                pts = [(1, 0), (k, 1), (1 + k, 1)]
            elif key == "rot":
                th = 2 * math.pi * t / 25.0
                va, vb = (math.cos(th), math.sin(th)), (-math.sin(th), math.cos(th))
                pts = [va, vb, (va[0] + vb[0], va[1] + vb[1])]
            elif key == "scale":
                sx = 0.65 + 0.85 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 20.0))
                sy = 0.55 + 0.80 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 27.0 + 1.0))
                pts = [(sx, 0), (0, sy), (sx, sy)]
            elif key == "flip":
                ph = math.pi / 8.0 + 0.30 * math.sin(2 * math.pi * t / 22.0)
                c, s = math.cos(2 * ph), math.sin(2 * ph)
                pts = [(c, s), (s, -c), (c + s, s - c)]
            elif key == "collapse":
                aa = np.array([0.98, 0.40])
                delta = 0.50 * math.sin(2 * math.pi * t / 20.0)
                bb = 1.25 * aa + delta * np.array([-aa[1], aa[0]])
                pts = [aa, bb, aa + bb]
            elif key == "compose":
                k = 0.72 * math.sin(2 * math.pi * t / 19.0)
                A = np.array([[1.20, 0.25], [0.0, 0.85]])
                B = np.array([[1.05, k], [0.0, 0.95]])
                AB = A @ B
                pts = [AB[:, 0], AB[:, 1], AB[:, 0] + AB[:, 1], A[:, 0], A[:, 1]]
            else:
                continue
            for p in pts:
                px, py = m(float(p[0]), float(p[1]))
                ov = max(gb[0] - px, px - gb[2], gb[1] - py, py - gb[3], 0.0)
                worst_overflow = max(worst_overflow, float(ov))
                if ov > 3.0:
                    bad.append((key, idx, round(float(ov), 1)))
    chk("2D panels inside graph box", not bad, "max_overflow=%.1fpx bad=%s" % (worst_overflow, bad[:3]))

    # panel 8 projection bounds
    gb = S.graph_box(boxes["volume"])
    gx0, gy0, gx1, gy1 = gb
    sp = 58.0
    ox = gx0 + (gx1 - gx0) * 0.46
    oy = gy1 - 38
    worst3 = 0.0
    for wz in np.linspace(0.6, 1.2, 21):
        u = np.array([1.30, 0.10, 0.0])
        v = np.array([0.15, 1.10, 0.02])
        w = np.array([0.02, 0.08, wz])
        for p in [u, v, w, u + v, v + w, u + w, u + v + w]:
            x, y, z = p
            px = ox + sp * (x - 0.62 * y)
            py = oy - sp * (z + 0.45 * y)
            worst3 = max(worst3, gx0 - px, px - gx1, gy0 - py, py - gy1, 0.0)
    chk("3D panel inside graph box", worst3 <= 2.0, "max_overflow=%.1fpx" % worst3)

    print("\n结果：%d/%d 通过" % (len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
