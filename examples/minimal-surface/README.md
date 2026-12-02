# 极小曲面 / Minimal Surface —— 悬链面 Catenoid

两只圆环之间的肥皂膜会自己绷成一张「最省面积」的曲面：悬链面。它每一点的主曲率大小相等、符号相反，平均曲率 H=0——不是没有弯曲，而是弯曲彼此抵消。

## 固定公式链

$$H=\frac{1}{2}(\kappa_1+\kappa_2)=0$$

$$x=a\cosh\frac{z}{a}\cos\theta,\quad y=a\cosh\frac{z}{a}\sin\theta$$

$$\kappa_1=-\kappa_2=\frac{1}{a\cosh^2(z/a)}$$

$$S=2\pi a^2\int_{-z_0}^{z_0}\cosh^2(z/a)\,\frac{dz}{a}$$

数值预检（a=1，z∈[-1.5,1.5]）：最大 |H| ≈ 1.3e-8，最大 |κ₁+κ₂| ≈ 2.6e-8，κ 与解析式误差 ≈ 1.2e-8；S(z₀=1.5)=40.89686 与解析值一致。

## 分镜（22.00 秒）

| 时间 | 阶段 | 画面 |
|------|------|------|
| 0.0–4.0s | appear | 浅薄荷实心悬链面浮现并持续旋转，镜头从 370px 推进到 594px |
| 4.0–7.0s | rings | 上下两只边界圆环提亮出现 |
| 7.0–11.0s | curv | 腰部一点：纬线方向 κθ=-1（青、向内）、经线方向 κz=+1（橙、向外） |
| 11.0–15.0s | normal | 法线箭头 + 暗底 H=0 标注面板，引导线连到法线 |
| 15.0–19.0s | disk | 单只圆环的平面圆盘半透明覆盖，对比「面积更小却连不起两只环」 |
| 19.0–22.0s | final | 旋转缓停定格，全部标注保留 |

## 技术要点

- 1080×1350 竖屏 / 30fps / H.264 yuv420p + AAC；暗底 #131211；约 22.0s。
- 无 LaTeX：公式用 matplotlib mathtext 预渲染透明 PNG（`formulas/f_*.png`），全程固定，无底部公式链长条。
- 曲面用参数 (θ, z)，z∈[-1.5,1.5]，a=1；逐格朗伯着色（法线·光源 + 高度渐变 + 轻微高光）+ `ImageDraw.polygon` 填充；深度排序实现背面剔除，背面降亮 0.72。
- 极细网格 alpha 0.09–0.22 / 1px，双线性插值加密；暗琥珀等高线 10 层并提亮；浅薄荷半透明投影面下沉 base_gap=0.80（BASE_Z=-2.30），与曲面拉开可见间隙。
- 曲面持续绕竖轴旋转 0.11 rad/s = 6.3°/s，末段缓停；镜头推进而非淡入淡出。
- 中文标题「极小曲面」（微软雅黑预渲染，y≈4.68，高 0.30）+ 英文「M I N I M A L   S U R F A C E」+ 右上 AIMaker-Lab 水印，整体淡入常亮、无打字机竖线；底部 23px 单行讲述。
- 配乐 `CATENARY-BowlBbm`：Bb 自然小调 / Bb2=116.54 + 颂钵（非谐波金属分音 [1, 2.7, 4.2]、长衰减）+ 弓拉吉他（谐波持续音 + 泛音 + 弓噪声 + 6.3Hz 颤音）+ 低音鼓；Recamán 序列生成事件间隔与音级、83/8 分组重音，seed 1204，全程演进不循环。vs 库内 39 部旧片最大余弦绝对值 0.0969（hessian/bgm），自身自相关峰 0.359。

## 运行

```bash
python precheck.py
manim -pql preview_scene.py MinimalSurface
python check_frames.py
manim -pqh minimal_surface_scene.py MinimalSurface
python add_bgm.py
```

成片：`minimal_surface_final.mp4`（工作区根目录）；封面：`minimal_surface_cover.png`（t≈8s 关键帧）；发布文稿：`minimal_surface_publish_copy.md`（一句话版）。
