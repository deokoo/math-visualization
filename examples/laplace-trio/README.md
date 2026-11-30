# 拉普拉斯算子与三大方程（Laplace Trio）

复刻参考视频的三方程对照：先并排展示 Laplace / heat / wave 三张青绿网格曲面与各自公式，再依次特写，最后回到三格。同一算子 `∇²` 只因时间导数阶数不同，就给出三种完全不同的演化。

> 标题双语，整体淡入后常亮，无打字机竖线 `|`；品牌水印统一 `AIMaker-Lab`。

## 固定公式链（底部三行，全程位置不变）

```
∇²u = 0            ← Laplace：稳态、无源，曲面像绷紧的膜
∇²u = ∂u/∂t        ← heat：一阶时间，峰值扩散抹平
∇²u = ∂²u/∂t²      ← wave：二阶时间，扰动往返传播
```

每张曲面的具体函数：

- `u = x² − y²`，离散拉普拉斯精确为 0，对应鞍形调和曲面；
- `u = exp(−r²/(0.35+0.55τ))/(1+0.9τ)`，热核峰值随 `τ` 单调下降；
- `u = 0.52 cos(4.6r − 2.8t) exp(−0.55r²)`，径向驻波环随时间起伏。

## 动画分镜（22.03 秒）

| 时间（成片） | 阶段 | 画面 | 中文讲述行 |
|------|------|------|-----------|
| 0–4.0s | trio | 三格并排：Laplace/heat/wave 标签、青绿曲面、橙/灰等高线底面、各自公式 | 同一个拉普拉斯算子写出三种命运：稳态、扩散与振动 |
| 4.0–9.0s | Laplace 特写 | 放大鞍形调和曲面，底面双曲线等高线，公式 `∇²u=0` 点亮 | u_xx+u_yy=0 没有时间项：曲面像绷紧的膜，处处曲率平衡 |
| 9.0–14.0s | heat 特写 | 放大热核曲面，峰值随时间降低，橙色同心圆等高线扩张 | u_t=u_xx+u_yy 只有一阶时间：热量从峰值向外抹平 |
| 14.0–19.0s | wave 特写 | 放大径向驻波环，灰白同心圆等高线与曲面同步起伏 | u_tt=u_xx+u_yy 带二阶时间：扰动往返传播，形成驻波环 |
| 19.0–22.0s | return | 淡回三格并排，三条公式链同时可见 | 三行方程只差时间导数的阶数，却决定完全不同的世界 |

> 阶段时间含片头约 1.0s 淡入偏移，比场景内 `PHASES` 表整体后移约 1 秒。

## 技术要点

- 全帧 `ImageMobject`：numpy+PIL 直接绘制 1080×1350 每一帧（网格曲面、等高线、标签、公式、讲述行），原位更新 `pixel_array`；注意 ImageMobject 默认按 100px/unit 解释，必须缩放到 8×10 画幅，否则画面被裁切。
- 3D 斜投影：`X=x·cosθ−y·sinθ`，`Y=x·sinθ+y·cosθ`，屏幕 `sx=cx+X·scale`、`sy=cy+Y·scale·0.46−z·h·0.36`；网格线按深度调整青绿透明度，并隔格填半透明面片增强质感。
- 三条公式用 matplotlib mathtext 预渲染为透明 PNG 后贴入帧（无 LaTeX）；中文用微软雅黑预渲染。中文讲述行改用 ASCII 下标写法（`u_xx+u_yy`），避开 `∇` / `∂` 字形缺失。
- 预检验证：离散 `∇²(x²−y²)=0`、热核峰值单调下降、波动值正负交替、时间轴连续、缩放权重 0→1→0、关键帧渲染尺寸正确。
- 配乐签名 **KOLAK-HarPsiPan**（seed 301130）：D 多利亚 + 羽管键琴 + 排箫气声 + 低频膜鼓 + Kolakoski 自描述序列 / 59/8 分组；不循环。实测 vs 库内全部 24 部旧片最大 `|cos| = 0.0374`，自相关峰 `0.289`。

## 运行

> 本机 `python` 为裸解释器、不含 manim；请用
> `C:/Users/admin/.workbuddy/binaries/python/envs/default/Scripts/python.exe` 执行 `.py` 脚本。

```bash
python precheck.py                                       # 数学与分镜预检
manim -pql --disable_caching preview_scene.py LaplaceTrio
python check_frames.py                                   # 抽关键帧拼图检查
manim -pqh --disable_caching laplace_trio_scene.py LaplaceTrio
python add_bgm.py                                        # 合成并混入 BGM
```
