# 牛顿迭代法 / Newton's Method

求 √2 不需要「算开方」：随便猜一个起点，在曲线上作切线，让切线与 x 轴的交点当新猜测——1.5、1.41667、1.414216，三步就准到小数点后六位。迭代的真正威力是误差每一步平方级缩小。

## 固定公式链

$$f(x)=x^2-2,\qquad f(\sqrt{2})=0$$

$$x_{n+1}=x_n-\frac{f(x_n)}{f'(x_n)}$$

$$f'(x)=2x\ \Rightarrow\ x_{n+1}=\frac{1}{2}\left(x_n+\frac{2}{x_n}\right)$$

$$2\ \to\ 1.5\ \to\ 1.41667\ \to\ 1.414216$$

$$\sqrt{2}=1.41421356\ldots\qquad |e_{n+1}|\approx C|e_n|^2$$

## 分镜（21.33 秒）

| 时间 | 阶段 | 画面 |
|------|------|------|
| 0.0–2.2s | intro | 双语标题淡入；青色抛物线 f=x²−2 过 x 轴，橙色竖线标出根 √2 |
| 2.2–5.2s | guess | 起点 x₀=2 竖线投到曲线上的 (2,2)，读数 2.000 / 2.000 |
| 5.2–9.6s | tangent | 在 x₀ 作切线，斜率三角形标出 run 0.5 / rise 2、f'(2)=4；切线交轴于 x₁=1.5 |
| 9.6–14.4s | iterate | 切线逐步推进：x₁→x₂=1.41667→x₃=1.414216，三条切线依次浮现 |
| 14.4–18.6s | zoom | 尺度 300 → 12000 px/unit 推近根点：x₂ 还差 0.0025，x₃ 已准到六位小数 |
| 18.6–21.33s | final | 镜头拉回，误差 0.586→8.6e−2→2.5e−3→2.1e−6，二次收敛公式定格 |

## 技术要点

- 1080×1350 竖屏 / 30fps / H.264 yuv420p + AAC；暗底 #101113。
- 无 LaTeX：公式用 matplotlib mathtext 预渲染透明 PNG（`formulas/nt_*.png`），全程固定，只动切线、镜头与数字。
- 抛物线、切线与自适应网格在 `NewtonPlane` 内用 numpy + PIL 逐帧重绘为单张 RGBA bitmap；切线按 `f(x_i)+f'(x_i)(x−x_i)` 精确求解与 x 轴交点。
- 镜头推进用「根点像素锁定」：先插值尺度，再由目标像素反推 cx/cy，保证 √2 在 300→12000 倍缩放全程不越界。
- 当前 x、f(x)、下一位置三处数字用 `PixelNumber` 原地替换像素。
- 中文用微软雅黑 `C:/Windows/Fonts/msyh.ttc` 预渲染；英文与公式用 DejaVu。
- 配乐 `PELL-BMelVibe`：B 旋律小调 + 颤音琴 + 次中音萨克斯 + 拍手噪声 + √2 连分数渐近分数分母（Pell 数）/ 73/8 分组，seed 1202，不循环。vs 库内旧片最大 |cos| < 0.1，自身自相关峰 < 0.8（实测见 BGM_REGISTRY.md）。

## 运行

```bash
python precheck.py
manim -pql preview_scene.py Newton
python check_frames.py
manim -pqh newton_scene.py Newton
python add_bgm.py
```

成片：`newton_method_final.mp4`（工作区根目录）；发布文稿：`newton_method_publish_copy.md`（一句话版）。
