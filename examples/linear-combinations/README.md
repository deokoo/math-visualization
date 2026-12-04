# 向量与线性组合（Vectors and Linear Combinations）

线性代数入门系列第 1 篇 · 风格 A 经典单主题公式链 · 1080×1350 / 30fps / 22s。

## 数学内容

在平面上固定两个基向量 `u=(2, 0.8)`（青）、`w=(0.6, 1.8)`（紫），它们的线性组合

```
v = a·u + b·w = (2a + 0.6b, 0.8a + 1.8b)
```

把 `a·u` 与 `b·w` 首尾相接（虚线平行四边形），红色对角线就是合成向量 `v`。
当 `a,b` 取遍所有实数时，`v` 的全体落点构成张成空间：

```
span{u, w} = { a·u + b·w : a, b ∈ ℝ }
```

因为 `det[u w] = 2·1.8 − 0.8·0.6 = 3.12 ≠ 0`，两向量不共线，张成空间就是整个 `ℝ²` —— 平面上任意一点都能被唯一地表示出来。

## 分镜（五阶段）

| 时间 | 阶段 | 画面 | 固定公式高亮 |
|---|---|---|---|
| 0–3s | intro | 格点平面 + u、w 两根基向量淡入 | `v = a·u + b·w` |
| 3–8s | scale | a、b 正弦扫动，a·u / b·w 沿各自方向伸缩 | `v = a·u + b·w` |
| 8–15s | add | 虚线补出平行四边形，红色对角线 v 出现并转动 | 分量展开式 |
| 15–19s | span | 大量 (a,b) 取值点亮整个格点平面 | span 定义 |
| 19–22s | depend | 定格 a=1.6,b=−0.9，det 公式高亮 | det = 3.12 ≠ 0 |

顶部双语标题 + 右上 AIMaker-Lab 水印整体淡入后常亮；公式链四行全程不移动，只切换高亮行。所有系数、向量端点、数值读数均为内存实时计算，无预渲染路径。

## 文件

- `lc_scene.py` — 自包含场景源码（numpy + PIL + matplotlib mathtext，无 Manim / 无 LaTeX）
- `precheck.py` — 数值校验（线性组合坐标、平行四边形闭合、张成可达性、共线退化、行列式）
- `add_bgm.py` — 配乐合成与差异检验、混音
- `formulas/*.png` — mathtext 预渲染公式（不存在时自动生成）
- `publish_copy.md` — 视频号发布文稿（一句话）

## 配乐 · VDC-DbMajor

D♭ 大调 + 笙簧管（自由簧 + 呼吸噪声）+ 击弦古钢琴（切线键击弦）+ 颂钵（非谐波模态摩擦）
+ van der Corput 二进制反射序列 / 131/8 分组重音。全程演进不循环。
vs 库内旧片最大 |cos| 与自身自相关实测值见 `BGM_REGISTRY.md`。

## 运行

```bash
python lc_scene.py --preview   # 半分辨率预览帧
python lc_scene.py             # 1080×1350 高清静音片
python add_bgm.py lc_silent.mp4 linear_combination_final.mp4
```
