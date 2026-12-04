# 秩-零化度定理（Rank–Nullity Theorem）

线性代数入门系列第 2 篇 · 风格 B 实心曲面复刻 · 1080×1350 / 30fps / 22s。

## 数学内容

取 `T: R³ → R²`，`T(x,y,z) = (x+y, y+z)`，即

```
A = [ 1  1  0 ]
    [ 0  1  1 ]
```

- 核：`ker T = { t(−1, 1, −1) : t ∈ R }`，沿该方向滑动输入，`T` 的输出完全不变 → `nullity T = 1`。
- 像：取正交基 `e₁=(1,0,−1)/√2`、`e₂=(−1,−2,−1)/√6`、`e₃=(−1,1,−1)/√3`（核方向）。在 `e₁,e₂` 上 `T` 的奇异值是 `√3` 与 `1`，横截面被拉成椭圆 → `rank T = 2`。
- 等值曲面 `‖T x‖² = (x+y)² + (y+z)² = 1` 是一根以核为轴的椭圆柱。柱面上同一条平行于轴的纤维塌成同一个像点。

结论：

```
dim ker T + dim im T = 1 + 2 = 3 = dim R³
```

## 分镜（五阶段，6.3°/s 持续旋转）

| 时间 | 阶段 | 画面 | 高亮 |
|---|---|---|---|
| 0–4s | intro | 实心椭圆柱淡入，红轴贯穿；提问「哪些方向被压没了」 | `‖Tx‖²=1` |
| 4–8s | kernel | 红点沿核轴滑动，像始终不变 | `ker T = {t(−1,1,−1)}` |
| 8–12s | image | 青色横截面椭圆显现，像维数 2 | `‖Tx‖²=(x+y)²+(y+z)²=1` |
| 12–17s | fiber | 三条红色核纤维并列，展示塌缩到同一像点 | 同上 |
| 17–22s | final | 底部维数条 1+2=3 填满，定理收束 | `dim ker T + dim im T = 1+2=3` |

双语标题「秩–零化度定理 / RANK–NULLITY THEOREM」与右上 AIMaker-Lab 水印整体淡入后常亮，无打字机竖线。

## 技术要点

- 纯 `numpy + PIL` 逐帧，无 Manim、无 LaTeX；mathtext 公式 PNG 以 320dpi / 26pt 纯白源图 LANCZOS 下采样。
- 柱面逐格朗伯着色（法线·光源 + 高度渐变 + 轻微高光），画家算法排序；1px 极细网格 alpha 0.09–0.22；暗琥珀等高线 9 层沿轴分布；下沉投影面与曲面拉开间隙。
- 所有几何、公式、读数、投影均为内存实时计算；预检覆盖秩、核、正交基、奇异值、等值面、投影边界（15/15 通过）。

## 文件

- `rn_scene.py` — 自包含场景源码（预览 / 抽帧 / 高清渲染三种模式）
- `precheck.py` — 数值预检（15 项）
- `add_bgm.py` — 配乐合成、39 部旧片余弦差异检验、自相关检验与混音
- `formulas/*.png` — mathtext 预渲染公式（缺失时自动生成）
- `publish_copy.md` — 视频号一句话发布文稿

## 配乐 · BEATTY-EMajorPulse

E 大调（E3=164.81）+ 梳状滤波窄脉冲弦 pad + 三角波低音拨奏 + 硬木响棒
+ √3 Beatty 序列 `floor(k√3)` 生成事件间隔与音级，137/8 分组重音。全程演进不循环。
vs 库内 39 部旧片最大 |cos| 0.0476，自身自相关峰 0.628；实测值见 `BGM_REGISTRY.md`。

## 运行

```bash
python precheck.py
python rn_scene.py --preview      # 21 帧半分辨率预览
python rn_scene.py --frame 300    # 单帧检查
python rn_scene.py                # 1080×1350 / 30fps / 660 帧
python add_bgm.py rn_silent.mp4 rank_nullity_final.mp4
```
