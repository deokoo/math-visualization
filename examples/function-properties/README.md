# 函数性质 / Properties of Functions

**系列定位**：组合数学与离散数学（软件工程同等学力考研方向）第 58 篇 · **风格 C 多面板仪表盘**（3+3+2 八面板）。
**画幅**：1080×1350 / 30fps / 70.00s / H.264 yuv420p + AAC。

## 核心数学内容

八格以同一主题「映射 f:A→B」贯穿，每个面板独立演进：

| 分镜 | 面板标题 | 内容 |
|------|----------|------|
| 01 | 函数定义 | A={1,2,3,4} 到 B={u,v,w} 的箭头图，每个 A 元素恰发一条箭头，唯一确定像 |
| 02 | 单射 | y=x² 的水平线检验：全体实数交 2 点非单射，限制 x≥0 后交 1 点成为单射 |
| 03 | 满射 | 逐点检查 B 中 u/v/w 的原像，值域 f(A)=B，命中进度条补满 3/3 |
| 04 | 双射 | 3 个元素的 3!=6 种置换依次展示，一一对应且可逆 |
| 05 | 反函数 | y=2x+1 与 y=(x−1)/2 关于 y=x 镜像，动点 (x,y)↔(y,x) 往返抵消 |
| 06 | 复合函数 | f(x)=x+1、g(x)=x² 两条流水线：g(f(x))=(x+1)² 与 f(g(x))=x²+1 不相等 |
| 07 | 有限集判据 | \|A\|=\|B\|=n 时单射等价于满射等价于双射；n^n 个映射中恰有 n! 个双射（n=2,3,4） |
| 08 | 0-1 矩阵判据 | M[b,a]=1 当且仅当 f(a)=b；列和恒为 1，行和全 1 双射、出现 2 非单射、出现 0 非满射 |

## 公式链（matplotlib mathtext 预渲染，无 LaTeX）

- `f:A→B, ∀a∈A, ∃! b∈B`
- `f(x₁)=f(x₂) ⇒ x₁=x₂` / `∀b∈B, ∃a∈A: f(a)=b`
- `inj ∧ surj ⟺ bij` / `|A|=|B|=n: inj ⟺ surj ⟺ bij`
- `f⁻¹(f(x))=x, f(f⁻¹(y))=y` / `(g∘f)(x)=g(f(x)) ≠ f(g(x))`
- `M_{b,a}=1 ⟺ f(a)=b`

## 配乐

**PERM-FHarmMartenot**：F 和声小调（F G A♭ B♭ C D♭ E，含特征增二度 D♭→E）/ 主旋律 F4=349.23（库内首次用 F 和声小调）+ 马特诺琴 Ondes Martenot 歌唱连奏（正弦主音 + 柔和泛音 + 5.0Hz 相位积分颤音 + diffuseur 金属弱共振）+ 噪声激励三共振峰「呜」元音暖垫（分块 FFT 带通，连续演进、无触发点）+ 极轻拨弦低音；置换的循环分解长度序列（呼应「双射=置换」）驱动时值加花，417/8 分组重音，seed 41707。vs 库内 64 部旧片最大 |cos| 0.0830（秩-零化度），自身自相关峰 0.710（低通 4k + step 8），均通过。

## 运行

```bash
python precheck.py
python fn_scene.py --preview
python fn_scene.py
python add_bgm.py fn_silent.mp4 function_properties_final.mp4
```

全部公式 PNG 由 matplotlib mathtext 320dpi/26pt 纯白源图 LANCZOS 下采样生成，中文标签用微软雅黑 `C:/Windows/Fonts/msyh.ttc`；无 Manim、无 LaTeX 依赖。
