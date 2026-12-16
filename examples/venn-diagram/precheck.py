# -*- coding: utf-8 -*-
"""集合运算与文氏图 数值 precheck：数学不变量 + 公式PNG + 渲染冒烟。"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import venn_scene as V

checks = []


def ck(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(("PASS" if cond else "FAIL"), name, detail)


# --- 1. verify_math（元素落位 + 掩码↔集合 + 德摩根）---
ok, errs = V.verify_math()
ck("verify_math 全部不变量", ok, str(errs))

# --- 2. 穷举：掩码决定元素归属，与集合定义一致 ---
SET_A, SET_B, U = V.SET_A, V.SET_B, V.UNIV
def mask_set(mask):
    out = set()
    for i, bit in enumerate(mask):
        if bit:
            out |= {e for e, r in V.ELEM_REGION.items() if r == i}
    return frozenset(out)
exhaustive = {
    "A": SET_A, "B": SET_B,
    "union": SET_A | SET_B, "inter": SET_A & SET_B,
    "diff": SET_A - SET_B, "comp": U - SET_A,
    "symdiff": SET_A ^ SET_B, "outro": U - (SET_A | SET_B),
}
for k, exp in exhaustive.items():
    ck("穷举运算 %s" % k, mask_set(V.OPS[k]["mask"]) == exp,
       "got=%s exp=%s" % (sorted(mask_set(V.OPS[k]["mask"])), sorted(exp)))

# --- 3. 区域划分：四块互不相交且并为 U ---
seen = {}
for e, r in V.ELEM_REGION.items():
    seen.setdefault(r, []).append(e)
ck("4 块区域非空", all(len(seen.get(i, [])) >= 2 for i in range(4)), str(seen))
union_all = set()
overlap = False
for i in range(4):
    s = set(seen.get(i, []))
    if union_all & s:
        overlap = True
    union_all |= s
ck("区域互不相交", not overlap)
ck("区域并为全集 U", union_all == set(U), str(sorted(union_all)))

# --- 4. 特征向量与区域一一对应 ---
ck("特征向量 4 种互异", len(set(V.REGION_BITS)) == 4, str(V.REGION_BITS))

# --- 5. 阶段时序严格递增且全覆盖 ---
starts = [p[1] for p in V.PHASES]
ends = [p[2] for p in V.PHASES]
ck("阶段时序递增", all(ends[i] <= starts[i + 1] + 1e-9 for i in range(len(starts) - 1)))
ck("阶段覆盖 0..22s", abs(starts[0]) < 1e-9 and abs(ends[-1] - V.DURATION) < 1e-9)
# phase_at 边界：每阶段起点应返回自身（防 p[1]/p[2] 判定 bug）
for p in V.PHASES:
    key, s, e = p
    ck("phase_at(%s 起点+0.01)" % key, V.phase_at(s + 0.01) == key, V.phase_at(s + 0.01))
ck("phase_at(21.99)=outro", V.phase_at(21.99) == "outro", V.phase_at(21.99))

# --- 6. 公式 PNG 生成且非空 ---
V.ensure_formulas()
for key in V.FORMULAS:
    p = V._fname(key)
    ck("公式PNG %s 非空" % key, os.path.exists(p) and os.path.getsize(p) > 50,
       "%d bytes" % (os.path.getsize(p) if os.path.exists(p) else -1))

# --- 7. 渲染冒烟（3 帧）---
V.init_layers()
for idx in [0, 300, 640]:
    try:
        im = V.render_frame(None, idx)
        ck("渲染帧 %d 尺寸" % idx, im.size == (V.W, V.H), str(im.size))
    except Exception as ex:
        ck("渲染帧 %d 尺寸" % idx, False, repr(ex))

npass = sum(1 for _, okk, _ in checks if okk)
print("\nTOTAL %d/%d passed" % (npass, len(checks)))
if npass != len(checks):
    sys.exit(1)
