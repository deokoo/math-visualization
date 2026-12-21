# -*- coding: utf-8 -*-
"""欧拉图与哈密顿图 数值 precheck：数学不变量 + 公式PNG + 渲染冒烟。"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import euler_scene as V

checks = []


def ck(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(("PASS" if cond else "FAIL"), name, detail)


# --- 1. verify_math 全部数学不变量 ---
ok, errs = V.verify_math()
ck("verify_math 全部不变量", ok, str(errs))

# --- 2. 三图度数与握手定理逐项 ---
for G in (V.G_A, V.G_B, V.G_C):
    calc = {v: 0 for v in G["pos"]}
    for u, v in G["edges"]:
        calc[u] += 1; calc[v] += 1
    ck("%s 度数表精确" % G["label"], calc == G["deg"], str(calc))
    ck("%s 握手定理" % G["label"], sum(G["deg"].values()) == 2 * len(G["edges"]))

# --- 3. 欧拉判定独立复核 ---
ck("蝴蝶图 A 全偶度", all(d % 2 == 0 for d in V.G_A["deg"].values()))
ck("蝴蝶图 A 连通", V._is_connected(V.G_A))
oddB = [v for v, d in V.G_B["deg"].items() if d % 2 == 1]
ck("轮图 W4 恰有 4 个奇度点", len(oddB) == 4, str(sorted(oddB)))
ck("五边形 C5 全偶度", all(d % 2 == 0 for d in V.G_C["deg"].values()))

# --- 4. 欧拉回路序列：每边恰好一次 + 闭合 ---
seq = V.G_A["euler_seq"]
used = [V._ekey(seq[i], seq[i + 1]) for i in range(len(seq) - 1)]
eset = {V._ekey(u, v) for u, v in V.G_A["edges"]}
ck("欧拉回路闭合", seq[0] == seq[-1])
ck("欧拉回路覆盖每边恰好一次", len(used) == len(eset) and set(used) == eset,
   "used=%d edges=%d" % (len(used), len(eset)))

# --- 5. 哈密顿回路序列：每点恰好一次 + 闭合 + 合法边 ---
hseq = V.G_B["ham_seq"]
inner = hseq[:-1]
ck("哈密顿回路闭合", hseq[0] == hseq[-1])
ck("哈密顿回路遍历每点恰好一次", len(set(inner)) == len(V.G_B["pos"]) and set(inner) == set(V.G_B["pos"]))
heset = {V._ekey(u, v) for u, v in V.G_B["edges"]}
ck("哈密顿回路所有边合法", all(V._ekey(hseq[i], hseq[i + 1]) in heset for i in range(len(hseq) - 1)))

# --- 6. 蝴蝶图割点 C ---
adj = {v: set() for v in V.G_A["pos"]}
for u, v in V.G_A["edges"]:
    adj[u].add(v); adj[v].add(u)
rest = [v for v in V.G_A["pos"] if v != "C"]
rseen = {rest[0]}; st = [rest[0]]
while st:
    u = st.pop()
    for w in adj[u] - {"C"}:
        if w not in rseen:
            rseen.add(w); st.append(w)
ck("蝴蝶图 C 是割点（去掉后不连通）", len(rseen) < len(rest), "reachable=%d/%d" % (len(rseen), len(rest)))

# --- 7. 阶段时序严格递增且全覆盖 ---
starts = [p[1] for p in V.PHASES]
ends = [p[2] for p in V.PHASES]
ck("阶段时序递增", all(ends[i] <= starts[i + 1] + 1e-9 for i in range(len(starts) - 1)))
ck("阶段覆盖 0..22s", abs(starts[0]) < 1e-9 and abs(ends[-1] - V.DURATION) < 1e-9)
for p in V.PHASES:
    key, s, e = p
    ck("phase_at(%s 起点+0.01)" % key, V.phase_at(s + 0.01) == key, V.phase_at(s + 0.01))
ck("phase_at(21.99)=contrast", V.phase_at(21.99) == "contrast", V.phase_at(21.99))

# --- 8. 公式 PNG 生成且非空 ---
V.ensure_formulas()
for key in V.FORMULAS:
    p = V._fname(key)
    ck("公式PNG %s 非空" % key, os.path.exists(p) and os.path.getsize(p) > 50,
       "%d bytes" % (os.path.getsize(p) if os.path.exists(p) else -1))

# --- 9. 渲染冒烟（各阶段代表帧）---
V.init_layers()
for idx in [0, 100, 240, 380, 500, 640]:
    try:
        im = V.render_frame(None, idx)
        ck("渲染帧 %d 尺寸" % idx, im.size == (V.W, V.H), str(im.size))
    except Exception as ex:
        ck("渲染帧 %d 尺寸" % idx, False, repr(ex))

npass = sum(1 for _, okk, _ in checks if okk)
print("\nTOTAL %d/%d passed" % (npass, len(checks)))
if npass != len(checks):
    sys.exit(1)
