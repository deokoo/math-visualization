# 奇异值分解入门（Singular Value Decomposition, First Look）

线性代数入门系列第 6 篇 · 风格 A 经典单主题公式链 · 1080×1350 / 30fps / 22s。

## 数学内容

固定样例 `A = [[3, 1], [2, 2]]`，数值由 `numpy.linalg.svd` 现场算出：

```
sigma1 = 4.130649,  sigma2 = 0.968371   （sigma1 * sigma2 = |det A| = 4）
v1 方向 30.13 deg,  v2 方向 -59.87 deg
u1 方向 41.44 deg,  u2 方向 -48.56 deg
A = U Sigma V^T,   A^T A vi = sigma_i^2 vi,   A vi = sigma_i ui
A = sigma1 u1 v1^T + sigma2 u2 v2^T
```

几何直觉：**任意线性变换 = 旋转 Vᵀ + 沿两轴拉伸 Σ + 再旋转 U**。单位圆被压成椭圆，椭圆长、短半轴就是两个奇异值；输入方向 `v_i` 与输出方向 `u_i` 一一对应，因此矩阵也可写成两个秩一变换之和。

## 分镜（单主题公式链）

- 顶部：中文「奇异值分解入门」+ 英文 `SINGULAR VALUE DECOMPOSITION`，右上 `AIMaker-Lab` 水印；整体淡入后常亮，无打字机竖线。
- 固定公式链（四行全程不动，仅高亮行随时段切换）：`A=UΣVᵀ` ｜ `AᵀA v_i=σ_i² v_i` ｜ `A v_i=σ_i u_i` ｜ `A=σ₁u₁v₁ᵀ+σ₂u₂v₂ᵀ`。
- 0–4s 引入：格点平面 + 青色虚线单位圆 + 输入正交基 v1/v2。
- 4–8s V 转置：v1/v2 所在正交标架连续转到与坐标轴对齐，圆本身不变。
- 8–13s Σ 拉伸：沿两轴分别伸长到 σ1=4.13、σ2=0.97，圆变成轴对齐的红色椭圆。
- 13–18s U 旋转：椭圆连同输出基 u1/u2 转到 41.44°，落到 A 真正的像空间。
- 18–22s 秩一分解：保留椭圆与两组正交方向，画出 `A v1 = σ1 u1` 的映射虚线，高亮第四条公式。
- 三个读数框逐帧显示 σ1、σ2 与当前旋转角；底部中文讲述五段轮换，进度条同步推进。

## 技术要点

- 纯 `numpy + PIL` 逐帧绘制，直接管道进 ffmpeg；无 Manim、无 LaTeX。
- 公式 PNG 由 matplotlib mathtext 以 320dpi / 26pt 纯白源图生成，LANCZOS 下采样；1139px 长的第四条公式按高度压到 44px 仍清晰。
- 中文用 `C:/Windows/Fonts/msyh.ttc` 预渲染；该字体缺 `₁ ₂ ↔ ∇ ᵤ` 等字形，中文串一律用 `s1/s2/v1/u1` 与 ASCII 表述。
- 预检 34/34 通过：`A=UΣVᵀ` 重建、两组特征方程、`σ1σ2=|det A|`、660 帧几何边界溢出 0px、全部文字宽度、公式缩放、缺字字符扫描。
- 配乐 `HYSERES-CSharpDorian`：C♯ 多利亚 / C♯3=138.59（pad 提高一个八度至 C♯4）+ 磁滞簧片 pad（tanh 记忆非线性 + 时变滤波，drive 1.7→4.2 单调演进）+ 共鸣板拨奏 + 铁链抖动；Ulam 唯一两数和序列生成事件间隔与音级、173/8 分组重音。vs 库内 42 部旧片最大 |cos| 0.0817（相图），自相关峰 0.648，均通过。撞车坑：初版 pad 与 PDE 旧片同音区，4–5s 单段余弦高达 0.524，把 pad 提一个八度后降到约 0.0001。

## 运行

```bash
python precheck.py
python svd_scene.py --preview     # 21 帧半分辨率预览
python svd_scene.py               # 660 帧 1080×1350 无声成片
python add_bgm.py                 # 合成配乐、全库差异检验并混入
```

`formulas/` 缓存不存在时会自动生成；场景脚本不依赖外部资源（除系统中文字体 `C:/Windows/Fonts/msyh.ttc` 与 ffmpeg）。
