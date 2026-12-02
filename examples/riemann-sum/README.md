# 黎曼和 / Riemann Sum

曲边梯形的面积不必死算：把区间切成 n 个窄矩形，矩形越窄，面积和越接近定积分。

> 数学说明：为与固定公式链的终值 20/3 = 6.6667 一致，本篇取 f(x)=x²+2（∫₀² f = 20/3）。若取 f(x)=x²+1，终值应为 14/3。

## 固定公式链

$$\int_a^b f(x)\,dx=\lim_{n\to\infty}\sum_{i=1}^{n} f(x_i^*)\,\Delta x$$

$$\Delta x=\frac{b-a}{n}$$

$$S_n=\sum_{i=1}^{n} f(x_i^*)\,\Delta x$$

$$n=4:\ S_4=\ ?\qquad\to\qquad n\to\infty:\ S_n\to 20/3$$

左端点黎曼和（f(x)=x²+2, [0,2]）：

$$S_n=\frac{2}{n}\sum_{i=0}^{n-1}f\!\left(\frac{2i}{n}\right)=\frac{20}{3}-\frac{4}{n}+\frac{4}{3n^2}$$

| n | 4 | 8 | 16 | 32 | 64 | ∞ |
|---|---|---|---|---|---|---|
| Sₙ | 5.7500 | 6.1875 | 6.4219 | 6.5430 | 6.6045 | 6.6667 |
| 误差 | 0.9167 | 0.4792 | 0.2448 | 0.1237 | 0.0622 | 0 |

## 分镜（22.0 秒）

| 时间 | 阶段 | 画面 |
|------|------|------|
| 0.0–2.0s | intro | 双语标题淡入；亮红曲线 y=x²+2 与 [0,2] 区间出现 |
| 2.0–5.6s | bars4 | n=4 左端点矩形条逐条出现（半透明青填充 + 亮青顶边），红色斜纹标出误差 |
| 5.6–9.2s | bars8 | 交叉淡化为 n=8，宽度减半，矩形更贴曲线 |
| 9.2–13.2s | refine | n=8→16→32 快速细化，读数同步爬升 |
| 13.2–17.6s | zoom | 镜头推进到区间中段，看矩形顶端贴合曲线、斜纹收窄 |
| 17.6–22.0s | final | n=64，数值连续收敛并定格在 6.6667 = 20/3 |

## 技术要点

- 1080×1350 竖屏 / 30fps / H.264 yuv420p + AAC；暗底 #101113。
- 无 LaTeX：公式用 matplotlib mathtext 预渲染透明 PNG（`formulas/rs_*.png`），全程固定，只动矩形条、参数与数值。
- 曲线、网格、矩形与红色斜纹误差区在 `RiemannPlane` 内用 numpy + PIL 逐帧重绘为单张 RGBA bitmap；交叉淡化时每层单独合成，避免低透明度层覆盖高透明度层。
- n / Sₙ / 误差三处数字用 `PixelNumber` 原地替换像素，并随其他动态元素一起放进 Timeline 持有的 Group。
- 中文标题/讲述行用微软雅黑 `C:/Windows/Fonts/msyh.ttc` 预渲染；英文与公式用 DejaVu。标题整体淡入后常亮，无打字机竖线。
- 配乐 `VDC-MusicBox-FSharp`：F# 自然大调 + 八音盒（正弦 + 非谐波泛音 [1,2.76,5.4] + 快衰减）+ 弹拨低音吉他 + 手指响板；van der Corput 二进制反序低差异序列生成事件间隔与音级，79/8 分组重音，seed 1203，全程不循环。vs 库内 40 部旧片最大 |cos| = 0.0199，自身自相关峰 0.1000。

## 运行

```bash
python precheck.py
manim -pql --disable_caching preview_scene.py Riemann
python check_frames.py
manim -pqh --disable_caching riemann_scene.py Riemann
python add_bgm.py
```

成片：`riemann_sum_final.mp4`（工作区根目录）；封面：`riemann_sum_cover.png`（t≈8s）；发布文稿：`riemann_sum_publish_copy.md`（一句话版）。
