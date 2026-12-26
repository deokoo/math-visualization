# 命题逻辑与真值表 / Propositional Logic & Truth Tables

**系列定位**：组合数学与离散数学（软件工程同等学力考研方向）第 57 篇 · **风格 B 离散豁免版**（暗底质感 + 青红边缘 + 琥珀临界线 + 极简排版 + 缓慢平滑运动，离散几何图示为主体，不套连续曲面）。
**画幅**：1080×1350 / 30fps / 22.00s / H.264 yuv420p + AAC。

## 核心数学内容

两个原子命题 p、q，共 2²=4 种真值指派：

| 分镜 | 时间 | 内容 |
|------|------|------|
| 01 BOOLEAN SQUARE | 0.0–4.2s | 布尔方格四顶点依次点亮，一一对应真值表四行 |
| 02 FIVE CONNECTIVES | 4.2–8.4s | ¬p、p∧q、p∨q、p→q、p↔q 五列逐列生长 |
| 03 IMPLICATION | 8.4–12.6s | 琥珀临界行标出 p→q 唯一假 (T,F)；逐行核验 p→q ≡ ¬p∨q ≡ ¬q→¬p（逆否） |
| 04 DE MORGAN LAWS | 12.6–17.2s | ¬(p∧q) ≡ ¬p∨¬q 与 ¬(p∨q) ≡ ¬p∧¬q 逐行连线比对 |
| 05 DNF & CLASSIFICATION | 17.2–22.0s | F=(p→q)∧(p∨q) 的真行 m₁=¬p∧q、m₃=p∧q 相加得主析取范式 Σm(1,3) ≡ q，判为可满足式 |

## 公式链

- `p,q∈{T,F} ⟹ 2²=4 assignments`
- `¬p  p∧q  p∨q  p→q  p↔q`
- `p→q ⟺ ¬p∨q ⟺ ¬q→¬p`
- `¬(p∧q) ⟺ ¬p∨¬q` / `¬(p∨q) ⟺ ¬p∧¬q`
- `F=(p→q)∧(p∨q) ⟺ Σm(1,3) ≡ q`

## 配乐

**TRUTHTABLE-CDorianHarp**：C 多利亚 / C4=261.63（库内首次用 C 多利亚）+ 竖琴指腹连奏旋律（Karplus-Strong 柔化延迟线 + 踏板延音）+ 三声部慢滑移三角波暖垫（不可公度速率、无触发点）+ 极轻拨弦低音；5 位真值表按真值个数分层排序的权重序列驱动时值与加花，401/8 分组重音，seed 40107。vs 库内 63 部旧片最大 |cos| 0.0313，自身自相关峰 0.169。

## 运行

```bash
python precheck.py
python pl_scene.py --preview
python pl_scene.py
python add_bgm.py pl_silent.mp4 propositional_logic_final.mp4
```

全部公式 PNG 由 matplotlib mathtext 320dpi/26pt 纯白源图 LANCZOS 下采样生成，中文标签用微软雅黑 `C:/Windows/Fonts/msyh.ttc` 预渲染；无 Manim、无 LaTeX 依赖。
