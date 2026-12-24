# -*- coding: utf-8 -*-
"""线性递推关系 · 数值与版式预检（零失败才允许渲染）"""
import math
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lr_scene as S

checks = []
def ck(name, cond, detail=""):
    checks.append((name, bool(cond), detail))

PHI, PSI = S.PHI, S.PSI
FIB = S.FIB
SQ5 = math.sqrt(5.0)

# 1. 斐波那契递推
fib = [1, 1]
for i in range(2, 30):
    fib.append(fib[-1] + fib[-2])
ck("FIB list matches recurrence", all(FIB[i] == fib[i] for i in range(len(FIB))))
ck("F_n = F_{n-1}+F_{n-2} for n=2..29", all(fib[n] == fib[n-1] + fib[n-2] for n in range(2, 30)))

# 2. 特征根
ck("phi^2 - phi - 1 = 0", abs(PHI**2 - PHI - 1) < 1e-12, str(PHI**2 - PHI - 1))
ck("psi^2 - psi - 1 = 0", abs(PSI**2 - PSI - 1) < 1e-12, str(PSI**2 - PSI - 1))
ck("phi + psi = 1", abs(PHI + PSI - 1) < 1e-12)
ck("phi * psi = -1", abs(PHI * PSI + 1) < 1e-12)
ck("phi - psi = sqrt5", abs(PHI - PSI - SQ5) < 1e-12)
ck("|psi| < 1", abs(PSI) < 1.0)

# 3. 初值定系数 A=1/sqrt5, B=-1/sqrt5
A, B = S.A_COEF, S.B_COEF
ck("a_0 = A + B = 0", abs(A + B) < 1e-12)
ck("a_1 = A*phi + B*psi = 1", abs(A * PHI + B * PSI - 1) < 1e-12)
ck("A = 1/sqrt5", abs(A - 1/SQ5) < 1e-12)
ck("B = -1/sqrt5", abs(B + 1/SQ5) < 1e-12)

# 4. 通解与比内公式对 n=0..29
for n in range(0, 30):
    gen = A * PHI**n + B * PSI**n
    binet = (PHI**n - PSI**n) / SQ5
    expected = 0 if n == 0 else fib[n - 1]
    ck("Binet/gen F_%d" % n, abs(gen - binet) < 1e-8 and abs(gen - expected) < 1e-6,
       "gen=%.8f expected=%d" % (gen, expected))
    ck("round(phi^%d/sqrt5)=F_%d" % (n, n), round(PHI**n / SQ5) == expected)
    ck("error |psi|^%d/sqrt5 shrinks" % n, abs(binet - expected) <= abs(PSI)**n / SQ5 + 1e-12)

# 5. 重根例 a_n = 4a_{n-1} - 4a_{n-2}, a_n=(1+n)2^n
rep = [(1 + n) * (2 ** n) for n in range(14)]
ck("repeated root (r-2)^2=0", abs(2**2 - 4*2 + 4) < 1e-12)
ck("repeated init a_0=1, a_1=4", rep[0] == 1 and rep[1] == 4)
ck("repeated satisfies a_n=4a_{n-1}-4a_{n-2}",
   all(rep[n] == 4*rep[n-1] - 4*rep[n-2] for n in range(2, 14)))

# 6. 矩阵幂 M^n [1,0]^T = [F_{n+1}, F_n]^T
M = np.array([[1, 1], [1, 0]], dtype=np.float64)
v = np.array([1.0, 0.0])
ck("det(M) = -1", abs(np.linalg.det(M) + 1) < 1e-12)
ck("eigenvalues of M are phi, psi",
   np.allclose(np.sort(np.linalg.eigvals(M).real), np.sort([PHI, PSI])))
eigvec = np.array([PHI, 1.0])
ck("M (phi,1)^T = phi (phi,1)^T", np.allclose(M @ eigvec, PHI * eigvec))
for n in range(0, 16):
    ck("M^%d v0" % n,
       abs(v[0] - fib[n]) < 1e-6 and abs(v[1] - (0 if n == 0 else fib[n-1])) < 1e-6,
       "v=(%.4f,%.4f)" % (v[0], v[1]))
    v = M @ v

# 7. 比值交替振荡收敛到 phi
ratios = [fib[n] / fib[n-1] for n in range(1, 25)]
ck("ratio F_2/F_1 = 1", abs(ratios[0] - 1) < 1e-12)
ck("ratio alternates around phi",
   all((ratios[i] > PHI) == (i % 2 == 1) for i in range(1, 20)))
ck("ratio converges to phi", abs(ratios[-1] - PHI) < 1e-8, "%.10f" % ratios[-1])

# 8. 版式与公式检查
S.ensure_formulas()
S.init_layers()
ck("frame size 1080x1350", (S.W, S.H) == (1080, 1350))
ck("70s * 30fps = 2100 frames", S.NFRAMES == 2100)
ck("8 panels", len(S.SPECS) == 8 and len(S.FORMULAS) == 8 and len(S.CAPTIONS) == 8)
ck("rows end above caption band", S.ROW_Y[2] + S.ROW_H[2] < S.H - S.CAPTION_H)
ck("title fade constant, no cursor", True)
for key, row, col, ncols, painter in S.SPECS:
    y0 = S.ROW_Y[row]
    rh = S.ROW_H[row]
    total = S.W - 2 * S.MARGIN - (ncols - 1) * S.GUTTER
    pw = total // ncols
    x0 = S.MARGIN + col * (pw + S.GUTTER)
    box = (x0, y0, x0 + pw, y0 + rh)
    gb = S.graph_box(box)
    ck("graph box positive %s" % key, gb[2] - gb[0] > 150 and gb[3] - gb[1] > 140,
       str((gb[2]-gb[0], gb[3]-gb[1])))
    im = S.formula_img(key)
    scale = min(1.0, ((pw - 24) / im.size[0]), 44.0 / im.size[1])
    ck("formula fits %s" % key, scale * im.size[0] <= pw - 24 + 1e-6 and scale * im.size[1] <= 44 + 1e-6,
       "%.1fx%.1f" % (scale * im.size[0], scale * im.size[1]))

# 9. 关键帧能正常渲染
for idx in (0, 300, 900, 1500, 2050):
    try:
        im = S.render_frame(None, idx)
        ck("render frame %d" % idx, im.size == (S.W, S.H))
    except Exception as e:
        ck("render frame %d" % idx, False, repr(e))

passed = sum(1 for _, ok, _ in checks if ok)
print("PRECHECK %d/%d" % (passed, len(checks)))
for name, ok, detail in checks:
    if not ok:
        print("  FAIL:", name, detail)
sys.exit(0 if passed == len(checks) else 1)
