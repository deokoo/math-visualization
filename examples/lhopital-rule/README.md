# 洛必达法则 / L'Hôpital's Rule

0/0 型极限不是「算不出来」，而是「换一种看法」：在交点处放大，曲线变成切线，极限就是两条切线斜率之比。

## 固定公式链

$$f(x)=\sqrt{x}-1,\quad g(x)=x-1,\quad a=1,\quad f(1)=g(1)=0$$

$$\lim_{x\to 1}\frac{f(x)}{g(x)}=\frac{0}{0}$$

$$f'(x)=\frac{1}{2\sqrt{x}},\qquad g'(x)=1$$

$$\lim_{x\to 1}\frac{f(x)}{g(x)}=\lim_{x\to 1}\frac{f'(x)}{g'(x)}$$

$$\lim_{x\to 1}\frac{1}{2\sqrt{x}}=\frac{1}{2}$$

$$\frac{\sqrt{x}-1}{x-1}=\frac{1}{\sqrt{x}+1}\quad(x\neq 1)$$

## 分镜（21.26 秒）

| 时间 | 阶段 | 画面 |
|------|------|------|
| 0.0–1.8s | intro | 双语标题淡入；青 f、红 g 两条曲线都过 (1,0)，橙色竖线标出 0/0 发生处 |
| 1.8–6.4s | approach | 游标 x 从 2.60 逼近 1.03；f/g 读数 0.383 → 0.498 |
| 6.4–10.6s | zoom | 坐标尺度 230 → 620 px/unit，镜头推进到 (1,0)，两条虚线切线浮现 |
| 10.6–14.6s | tangent | 斜率三角形标出 run/rise：f'(1)=0.500、g'(1)=1.000，读数同锁 0.500 |
| 14.6–18.8s | equation | 镜头拉回，洛必达等式高亮；f/g 与 f'/g' 两条读数并行收敛 |
| 18.8–21.26s | final | 结果 1/2 定格，末行有理化恒等式交叉验证 |

## 技术要点

- 1080×1350 竖屏 / 30fps / H.264 yuv420p + AAC；暗底 #101113。
- 无 LaTeX：公式用 matplotlib mathtext 预渲染透明 PNG（`formulas/lh_*.png`），全程固定，只动参数与图形。
- 曲线与网格在 `LhopitalPlane` 内用 numpy + PIL 逐帧重绘为单张 RGBA bitmap，避免上千个图元。
- 游标 x、f/g、f'/g' 三处数字用 `PixelNumber` 原地替换像素，属于纯内存动态数字。
- 中文标题/讲述行用微软雅黑 `C:/Windows/Fonts/msyh.ttc` 预渲染；英文与公式用 DejaVu。
- 局部放大采用统一 x/y 像素比例，保证斜率读数与画面倾角一致；红曲线 g=x−1 本身就是直线，故额外画橙色斜率三角形让两条斜率都可见。
- 配乐 `MORSEBRASS-EbDorian`：Eb 多利亚 + 弓弦 pad + 低音铜管 + 水滴打击 + Thue-Morse 序列 / 71/8 分组，seed 1201，不循环。vs 库内 26 部旧片最大 |cos| = 0.0271，自身自相关峰 0.356。

## 运行

```bash
python precheck.py
manim -pql preview_scene.py Lhopital
python check_frames.py
manim -pqh lhopital_scene.py Lhopital
python add_bgm.py
```

成片：`lhopital_final.mp4`（工作区根目录）；发布文稿：`lhopital_publish_copy.md`（一句话版）。
