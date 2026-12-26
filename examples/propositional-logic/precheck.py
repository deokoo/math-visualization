#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""命题逻辑与真值表 数值与布局预检"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pl_scene as S

N = 0
FAIL = []


def chk(cond, msg):
    global N
    N += 1
    if not cond:
        FAIL.append(msg)


def main():
    S.fonts()
    S.ensure_formulas()
    S.init_layers()

    # 1. 真值表定义与 2^2=4 指派
    chk(len(S.ASSIGN) == 4, "指派数应为 4")
    chk(len(set(S.ASSIGN)) == 4, "指派应互异")
    p0 = [r[0] for r in S.ROWS]
    q0 = [r[1] for r in S.ROWS]
    chk(p0 == [False, False, True, True], "p 列顺序错误")
    chk(q0 == [False, True, False, True], "q 列顺序错误")

    # 2. 五个联结词列逐行核对
    for i, (p, q, np_, pq, por, pimp, piff) in enumerate(S.ROWS):
        chk(np_ == (not p), "row%d ¬p" % i)
        chk(pq == (p and q), "row%d p∧q" % i)
        chk(por == (p or q), "row%d p∨q" % i)
        chk(pimp == ((not p) or q), "row%d p→q" % i)
        chk(piff == (p == q), "row%d p↔q" % i)
        # 逆否等价
        chk(pimp == (q or (not p)), "row%d 逆否不等价" % i)
        # 德摩根 I / II
        chk((not (p and q)) == ((not p) or (not q)), "row%d 德摩根 I" % i)
        chk((not (p or q)) == ((not p) and (not q)), "row%d 德摩根 II" % i)
        # 双条件等于两个条件合取
        chk(piff == (pimp and ((not q) or p)), "row%d 双条件展开" % i)

    # 3. 蕴含唯一假
    imp_false = [i for i, r in enumerate(S.ROWS) if not r[5]]
    chk(imp_false == [2], "p→q 唯一假应在第 3 行 (T,F)")
    chk(S.ROWS[2][0] is True and S.ROWS[2][1] is False, "第 3 行指派错误")
    chk(all(r[5] for r in S.ROWS if not r[0]), "前件假时条件应真空为真")

    # 4. F=(p→q)∧(p∨q) 与主析取范式
    fvals = [r[5] and r[4] for r in S.ROWS]
    chk(fvals == [False, True, False, True], "F 真值列应为 F,T,F,T")
    chk(fvals == [r[1] for r in S.ROWS], "F 应等价于 q")
    chk([i for i, v in enumerate(fvals) if v] == [1, 3], "F 的真行索引应为 1,3")
    for i, (p, q, *_rest) in enumerate(S.ROWS):
        m1 = (not p) and q
        m3 = p and q
        chk((m1 or m3) == fvals[i], "row%d DNF 不等价" % i)

    # 5. 分类：重言式 / 矛盾式 / 可满足式
    chk(all(r[5] or (not r[5]) for r in S.ROWS), "排中律")
    chk(any(r[5] for r in S.ROWS) and not all(r[5] for r in S.ROWS),
        "p→q 是可满足式而非重言式")
    chk(any(fvals) and not all(fvals), "F 是可满足式")
    chk(all(not (r[2] and (not r[2])) for r in S.ROWS), "矛盾式检验")

    # 6. 阶段时间线连续性（按结束时间判定）
    chk(len(S.PHASES) == 5, "应有 5 个阶段")
    chk(S.PHASES[0][0] == 0.0 and S.PHASES[-1][1] == S.DURATION, "阶段未覆盖全片")
    for a, b in zip(S.PHASES, S.PHASES[1:]):
        chk(abs(a[1] - b[0]) < 1e-9, "阶段衔接有缝隙")
    for t in np.linspace(0, S.DURATION - 0.01, 221):
        k, cap, fk = S.phase_at(float(t))
        chk(k in ["intro", "connectives", "implication", "demorgan", "dnf"], "未知阶段")
        chk(fk in S.FORMULAS, "公式键缺失 " + fk)
    chk(S.phase_at(0.0)[0] == "intro", "t=0 应为 intro")
    chk(S.phase_at(4.19)[0] == "intro", "t=4.19 应为 intro（按结束时间判定）")
    chk(S.phase_at(4.2)[0] == "connectives", "t=4.2 应为 connectives")
    chk(S.phase_at(12.6)[0] == "demorgan", "t=12.6 应为 demorgan")
    chk(S.phase_at(21.99)[0] == "dnf", "末帧应为 dnf")

    # 7. 公式 PNG 均已生成且非空
    for k in S.FORMULAS:
        path = os.path.join(S.FORM, k + ".png")
        chk(os.path.exists(path) and os.path.getsize(path) > 100, "公式 PNG 缺失: " + k)

    # 8. 字体与标题尺寸
    chk(S.TITLE.size[0] < 480 and S.TITLE.size[1] < 80, "中文标题尺寸异常 %s" % (S.TITLE.size,))
    chk(S.SUB.size[0] < 700, "英文标题过宽 %s" % (S.SUB.size,))
    chk(S.WATER.size[0] < 160, "水印过宽")
    chk(46 + S.TITLE.size[1] / 2 < 92 - S.SUB.size[1] / 2, "标题与副标题重叠")

    # 9. 关键帧渲染无异常
    for idx in [0, 60, 126, 200, 252, 320, 378, 440, 510, 570, 630, 659]:
        im = S.render_frame(idx)
        chk(im.size == (S.W, S.H), "帧尺寸错误 idx=%d" % idx)
        arr = np.asarray(im)
        chk(arr.std() > 8.0, "画面近乎纯色 idx=%d" % idx)

    print("precheck: %d / %d passed" % (N - len(FAIL), N))
    if FAIL:
        for m in FAIL[:20]:
            print("  FAIL:", m)
        sys.exit(1)


if __name__ == "__main__":
    main()
