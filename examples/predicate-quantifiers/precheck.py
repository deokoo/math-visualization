#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""谓词逻辑与量词 —— 数学预检。
论域 D={1,2,3,4,5}，P(x)="x 为偶数"；德摩根对偶；量词顺序反例 R(x,y)="x<y"。
全部断言通过才允许渲染。
"""
import itertools
import sys

D = [1, 2, 3, 4, 5]
CHECKS = 0


def ok(cond, msg):
    global CHECKS
    CHECKS += 1
    if not cond:
        print("FAIL:", msg)
        sys.exit(1)


# ---- 谓词 P(x) = x 为偶数 ----
P = {x: (x % 2 == 0) for x in D}
ok(P == {1: False, 2: True, 3: False, 4: True, 5: False}, "P 真值表")
ok([x for x in D if P[x]] == [2, 4], "P 的见证集合={2,4}")
ok(not all(P[x] for x in D), "∀x P(x) 为假（1,3,5 是反例）")
ok(any(P[x] for x in D), "∃x P(x) 为真")
ok([x for x in D if not P[x]] == [1, 3, 5], "¬P 的反例集合={1,3,5}")

# ---- 德摩根对偶：穷举 D 上全部 2^5=32 个谓词 ----
for bits in itertools.product([False, True], repeat=5):
    Q = dict(zip(D, bits))
    ok((not all(Q[x] for x in D)) == any(not Q[x] for x in D),
       "¬∀Q ≡ ∃¬Q")
    ok((not any(Q[x] for x in D)) == all(not Q[x] for x in D),
       "¬∃Q ≡ ∀¬Q")
ok(True, "32 个谓词 × 2 条对偶律穷举完成")

# ---- 量词顺序反例：R(x,y) = x<y，D={1..5} ----
R = {(x, y) for x in D for y in D if x < y}
# ∀x∃y R(x,y)：对 5，没有 y>5 → 假
ok(not all(any((x, y) in R for y in D) for x in D), "∀x∃y(x<y) 为假（x=5 卡死）")
# ∃y∀x R(x,y)：对 y=5，没有 x<5 对所有 x（x=5 不满足）→ 假
ok(not any(all((x, y) in R for x in D) for y in D), "∃y∀x(x<y) 为假")
# 但论域 D={1,2,3,4} 时 ∀x∃y(x<y) 真（x=4 无 y）... 仍假。
# 用「≤」造 ∀∃ 真、∃∀ 真的对照；用 D={1..4}，S(x,y)=x≤y：
D4 = [1, 2, 3, 4]
S = {(x, y) for x in D4 for y in D4 if x <= y}
ok(all(any((x, y) in S for y in D4) for x in D4), "D4: ∀x∃y(x≤y) 真（取 y=x）")
ok(any(all((x, y) in S for x in D4) for y in D4), "D4: ∃y∀x(x≤y) 真（y=4）")

# 真正体现「顺序不可交换」的经典例：R(x,y)="y 是 x 的好友" 交换律成立;
# 用整数关系 T(x,y)="x+y=6" 在 D={1..5}: ∀∃ 真, ∃∀ 假
T = {(x, y) for x in D for y in D if x + y == 6}
ok(all(any((x, y) in T for y in D) for x in D), "T: ∀x∃y(x+y=6) 真（y=6−x 均在 D）")
ok(not any(all((x, y) in T for x in D) for y in D), "T: ∃y∀x(x+y=6) 假（无固定 y 适配所有 x）")
ok(all(any((y, x) in T for y in D) for x in D) and
   not any(all((y, x) in T for x in D) for y in D), "T 对称， reversed 同判")

# ---- 阶段时序：phase_at 必须按结束时间判定（隐藏 bug 警示）----
PHASES = [(0.0, 4.0), (4.0, 8.5), (8.5, 13.0), (13.0, 17.5), (17.5, 22.0)]
for lo, hi in PHASES:
    for tt in (lo, (lo + hi) / 2, hi - 0.001):
        matched = [i for i, (a, b) in enumerate(PHASES) if a <= tt < b]
        ok(len(matched) == 1, "phase_at 唯一命中 t=%.3f" % tt)
ok(all(PHASES[i][1] == PHASES[i + 1][0] for i in range(len(PHASES) - 1)),
   "阶段首尾相接无空隙")

print("PRECHECK ALL PASS  checks=%d" % CHECKS)
print("P:", P)
print("witness(P)={2,4}  counterexample(P)={1,3,5}")
print("T(x,y)=x+y=6 : ∀∃=True  ∃∀=False  (顺序不可交换)")
