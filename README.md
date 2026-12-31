# Math Visualization

用 Python + Manim 生成的数学动画合集，每日一篇：1080×1350 竖屏、30fps、公式固定只动参数与动画、无 LaTeX、配乐每片不同、全程无需联网。

> Python/Manim math animations: one new visualization every day, rendered offline without LaTeX, each with its own non-looping synthesized score.

## 已收录作品（63 · 四风格轮换 + 技术动画）

主表只做索引，**每个案例的详细说明（公式链、分镜、技术要点、运行命令）都在各自的 `examples/<主题>/README.md` 里**，新增案例时只加一行，主 README 不会越写越长。

| # | 主题 | 一句话看点 | 详情 |
|---|------|-----------|------|
| 1 | 高斯积分 | `∫e^(−x²)dx=√π` 的极坐标证明完整复刻 | [README](examples/gaussian-integral/README.md) |
| 2 | 复指数映射 | `w=eᶻ` 的共形映射：直角网格弯成极坐标网格 | [README](examples/complex-exponential/README.md) |
| 3 | 傅里叶级数 | 旋转圆链合成方波与吉布斯现象 | [README](examples/fourier-series/README.md) |
| 4 | 泰勒展开 | `sin x` 的多项式逼近与余项收敛 | [README](examples/taylor-series/README.md) |
| 5 | 最速降线 | 变分法推出摆线：四轨竞速 1.39s 胜出 | [README](examples/brachistochrone/README.md) |
| 6 | 元胞自动机 | 局部规则涌现混沌、分形、图灵完备与滑翔机枪 | [README](examples/cellular-automata/README.md) |
| 7 | Dijkstra 最短路 | 逐节点松弛，五亿数据般的图一步步锁定答案 | [README](examples/dijkstra/README.md) |
| 8 | 微分方程相图 | 迹与行列式决定鞍点、结点、焦点、中心 | [README](examples/phase-portrait/README.md) |
| 9 | 二分查找 | 五亿条有序数据 29 步锁定目标：每步砍一半 | [README](examples/binary-search/README.md) |
| 10 | 格林公式 | 边界环流 = 区域旋度和：小环流两两抵消 | [README](examples/green-theorem/README.md) |
| 11 | 梯度与方向导数 | 沿等高线变化为零、沿梯度上升最快 | [README](examples/gradient/README.md) |
| 12 | 曲面积分 | 切向量叉出法向，通量化为参数域二重积分 | [README](examples/surface-integral/README.md) |
| 13 | 斯托克斯公式 | 闭合边界环流 = 任意张成曲面的旋度通量 | [README](examples/stokes-theorem/README.md) |
| 14 | 曲率与曲率圆 | `κ=|dα/ds|`、`R=1/κ`：二阶接触的贴合圆 | [README](examples/curvature-circle/README.md) |
| 15 | 拉普拉斯变换 | `f(t)e^(−st)` 的面积累积成 `F(s)` 与收敛域 | [README](examples/laplace-transform/README.md) |
| 16 | 高斯散度定理 | 六个面的通量之和 = 内部散度体积分 | [README](examples/divergence-theorem/README.md) |
| 17 | 雅可比行列式与换元 | 网格弯成极坐标，`J=r` 给出局部面积放大率 | [README](examples/jacobian-determinant/README.md) |
| 18 | 拉格朗日中值定理 | 平移割线至与曲线相切，`f'(ξ)=k` 给出平均变化率 | [README](examples/mean-value-theorem/README.md) |
| 19 | 七个偏微分方程 | 八面板仪表盘：热扩散、波动分裂、涡旋脱落、斑图自组织同时现场求解 | [README](examples/pde-dashboard/README.md) |
| 20 | 混沌与动力系统 | 八面板仪表盘：洛伦兹蝴蝶、倍周期分岔、极限环、双摆、曼德博分形同时演化 | [README](examples/chaos-dashboard/README.md) |
| 21 | 等离子体状态智能调节 | 离子束线设备 LSTM+EKF 融合八格：设备剖面、EKF估计、LSTM门控、加权融合、多步预测、闭环响应 | [README](examples/plasma-control/README.md) |
| 22 | 拉格朗日乘数法 | 等高线推到单位圆上首次相切，∇f=λ∇g 给出 x=±y 与四个对称极值 | [README](examples/lagrange-multiplier/README.md) |
| 23 | 拉普拉斯算子与三大方程 | 三格曲面对照 Laplace/heat/wave：零、一阶、二阶时间导数给出三种命运 | [README](examples/laplace-trio/README.md) |
| 24 | 二元函数极值与海森矩阵 | 极小碗/极大帽/鞍点三张实心曲面，镜头推进特写；判别式 D 的正负决定驻点命运 | [README](examples/hessian/README.md) |
| 25 | 洛必达法则 | 0/0 处把镜头推到交点：曲线变成切线，斜率 0.5 与 1 之比给出极限 1/2 | [README](examples/lhopital-rule/README.md) |
| 26 | 牛顿迭代法 | 曲线上作切线、交点当新猜测：2→1.5→1.41667→1.414216，误差每步平方逼近 √2 | [README](examples/newton-method/README.md) |
| 27 | 无穷级数收敛性图鉴 | **风格 C 仪表盘**：几何/p/调和/交错/比值/积分/柯西凝聚/傅里叶 Gibbs 八格并行，指数推过 1 部分和才躺平 | [README](examples/infinite-series/README.md) |
| 28 | 柯西中值定理 | **风格 D 双面板**：左参数弧割线 df/dg、右导数比游标，两斜率在 c=14/9 处相等 | [README](examples/cauchy-mvt/README.md) |
| 29 | 极小曲面（悬链面） | **风格 B 曲面复刻**：薄荷实心悬链面+琥珀等高线，κθ=−1 与 κz=+1 相加为零，H=0 不是没有弯曲而是互相抵消 | [README](examples/minimal-surface/README.md) |
| 30 | 黎曼和 | **风格 A 公式链**：n 个窄矩形左端点累加，红色斜纹标出被丢掉的误差，Sn 从 5.75 逼近 20/3 | [README](examples/riemann-sum/README.md) |
| 31 | 火箭发射动力学 | **风格 A 公式链**：恒定推力 F=7.60 MN，燃料每秒烧 2.50 t，液位下降 + 力图 F/mg/合力 + a-t 曲线游标，a 从 4.0 涨到 40.9 | [README](examples/rocket-ascent/README.md) |
| 32 | 莫比乌斯带 | **风格 B 曲面复刻**：半圈扭转粘合后 r(2π,v)=r(0,−v)，青橙质点走两圈才回原点，金色边界两圈才闭合，法线绕行反向 | [README](examples/mobius-strip/README.md) |
| 33 | 概率分布图鉴 | **风格 C 仪表盘**：正态/指数/均匀/二项/泊松/几何/t/CLT 八格并行，mu 定中心、lambda 控衰减、nu 决定尾厚，样本均值终归钟形 | [README](examples/probability-distributions/README.md) |
| 34 | 特征值与特征向量 | **风格 D 双面板教程**：左栏单位圆被 A 拉成椭圆，普通向量转向、(1,1)/(1,−1) 两射线方向不变；右栏 det(A−λI)=λ²−4λ+3 曲线游标扫出根 3 与 1 | [README](examples/eigenvectors/README.md) |
| 35 | 向量与线性组合 | **线性代数入门 · 风格 A 公式链**：格点平面上 u/w 两基向量，系数 a,b 伸缩后首尾相接得合成向量 v；a,b 扫遍实数铺满平面即张成空间，det[u w]=3.12≠0 保证可达任意点 | [README](examples/linear-combinations/README.md) |
| 36 | 秩-零化度定理 | **线性代数入门 · 风格 B 曲面复刻**：等值面 ‖Tx‖²=1 是以核为轴的椭圆柱，红点沿核滑动像不变、横截面椭圆撑出二维像，零化度 1 + 秩 2 = 3 | [README](examples/rank-nullity/README.md) |
| 37 | 行列式面积 | **线性代数入门 · 风格 C 仪表盘**：det[a,b] 就是两列向量撑出的有向面积，剪切旋转不变、伸缩相乘、反射翻号、共线归零，三维变成体积 | [README](examples/determinant-area/README.md) |
| 38 | 基与坐标变换 | **线性代数入门 · 风格 D 双面板教程**：同一个箭头 v，左栏青/金虚线给出两套基下的分解、暗金斜格是 B 的一格；右栏 P 的两列就是新基，x=P[v]_B 与 [v]_B=P⁻¹x 互为逆翻译，方格读数换成斜格读数 | [README](examples/basis-coordinates/README.md) |
| 39 | 奇异值分解入门 | **线性代数入门 · 风格 A 公式链**：单位圆经 V 转置、西格玛拉伸、U 再旋转变成椭圆，长短半轴就是 σ1=4.13 与 σ2=0.97，输入 v1 映到输出 u1，A 拆成两个秩一变换之和 | [README](examples/svd-intro/README.md) |
| 40 | 张成空间与线性相关 | **线性代数入门 · 风格 B 曲面复刻**：实心张成面 P=sa+tb 随 b 转向 a 逐渐收窄、塌成一条细线，det 从 1.399 归零，无关铺满平面(dim2)、相关退化直线(dim1) | [README](examples/span-linear-independence/README.md) |
| 41 | 对角化 | **线性代数入门 · 风格 C 仪表盘**：A 只沿两条特征线分别拉伸 5 倍与 2 倍，并排成 P、对角化成 D 得 A=PDP⁻¹，幂次 Aⁿ=PDⁿP⁻¹ 一眼算出，剪切矩阵凑不齐基无法对角化 | [README](examples/diagonalization/README.md) |
| 42 | 图着色 | **离散数学开篇 · 风格 D 双面板**：轮图 W₅ 外围奇圈至少 3 色、中心与五点全相邻再需第 4 色，按度降序贪心借邻接矩阵高亮逐点染色，χ(W₅)=4 恰是下界与上界相遇 | [README](examples/graph-coloring/README.md) |
| 43 | 有限状态自动机 | **风格 A 经典公式链**：3 个状态记住数值 mod 3 的余数，δ(q,b)=(2q+b) mod 3 逐位跳转，读完停在接受态 q0 即「能被 3 整除」，有限状态认出无限语言 | [README](examples/finite-automaton/README.md) |
| 44 | 鸽巢原理 | **离散图示主导（保留 B 暗底质感）**：5 只鸽子飞入 4 巢必有一巢 ≥2，琥珀临界线 m=4 标出「N 大于 k(m−1)」的保证下限，10 只进 3 巢最均匀也得 4,3,3 顶到 ceil(10/3)，存在性论证一眼看透 | [README](examples/pigeonhole/README.md) |
| 45 | 模运算与同余 | **风格 C 八面板仪表盘**：带余除法 a=qn+r 把整数按 n 分块，相差 n 倍数就落同一格即同余，Z_n 钟面走 b 步做模加法，乘法表藏规律、互素的 a 才有逆元，费马 a^(p−1) 幂次绕一圈回 1，欧几里得辗转相除得 gcd | [README](examples/modular-arithmetic/README.md) |
| 46 | 集合运算与文氏图 | **离散数学 · 风格 D 双面板教程**：全集被两圆切成 4 块原子区域，并集点亮"或"的三块、交集只亮正中(1,1)、差集只亮左月牙；左看文氏图高亮，右看成员表逐行打勾与 4 位掩码，集合代数与真值表原来是同一件事，德摩根律逐位成立 | [README](examples/venn-diagram/README.md) |
| 47 | 关系闭包 | **离散数学 · 风格 A 经典公式链**：R 的 1→2→3→1 环加汇点 4，自反闭包给每点补自环、对称闭包每边补反向、传递闭包沿路连边到 R⁺ 共 12 对；有向图与 4×4 布尔矩阵同步点亮、性质徽章逐一亮起，M∨M²∨M³∨… 即 Warshall 可达矩阵，汇点 4 无自环故 t(R) 只传递 | [README](examples/relation-closure/README.md) |
| 48 | 谓词逻辑与量词 | **离散数学 · 风格 B 离散豁免版**：论域 D={1,2,3,4,5} 上 P(x)="x 为偶数"，全称要每点真（反例 1 即假）、存在只需一个见证（2 即真）；否定穿过量词时 ∀↔∃ 互换（32 个谓词穷举验证），顺序陷阱 ∀x∃y(x+y=6) 真而 ∃y∀x 假——网格每行恰一点却无整列 | [README](examples/predicate-quantifiers/README.md) |
| 49 | 笛卡尔积与幂集 | **离散数学 · 风格 C 八面板仪表盘**：A×B 的有序对格点满足基数等于两边相乘且顺序不可换，幂集 P(A) 的 2ⁿ 个子集可由 n 位二进制掩码枚举；布尔格第 k 层恰 C(n,k) 个、求和回到 2ⁿ，每个子集又与特征向量 χ∈{0,1}^A 一一对应——两种「独立选择」其实是同一套计数 | [README](examples/cartesian-power-set/README.md) |
| 50 | 欧拉图与哈密顿图 | **离散数学 · 风格 D 双面板教程**：欧拉看边——蝴蝶图全偶度沿 C-A-B-C-D-E-C 一笔画回起点，轮图 W4 四个奇度点一笔画不成；哈密顿看点——W4 沿 O-1-2-3-4-O 走遍五点，而蝴蝶图割点 C 必重复无法每点恰好一次；左栏逐边逐点高亮、右栏度数表判定同步，三图对照矩阵证明两个概念互不蕴含 | [README](examples/euler-hamilton/README.md) |
| 51 | 等价关系与划分 | **离散数学 · 风格 A 经典公式链**：把 0–7 按除以 3 的余数分类，自反点亮矩阵主对角线、对称沿主对角线镜像、传递把关系压成三块对角；三个等价类 [0]={0,3,6}/[1]={1,4,7}/[2]={2,5} 两两不交又拼回全集——一个等价关系恰好给出一个划分，划分数即 Bell 数 | [README](examples/equivalence-partition/README.md) |
| 52 | 循环群 | **离散数学 · 风格 B 离散豁免版**：Z12 上放大轨道圆，g=1 沿圆周走遍 12 点、g=5 跳成星形仍全覆盖，而 g=4 沿 0→4→8→0 三步闭合只生成 3 阶子群；琥珀临界环与元素带标出 gcd(12,k)=1 的四个生成元 1,5,7,11 共 φ(12)=4，子群阶均整除 12 | [README](examples/cyclic-groups/README.md) |
| 53 | 线性递推关系 | **离散数学 · 风格 C 八面板仪表盘**：设 a_n=rⁿ 把二阶递推化为特征方程 r²-r-1=0，两根 φ 与 ψ 张成通解 Aφⁿ+Bψⁿ，初值 a_0=0、a_1=1 在 (A,B) 平面上由两条直线交点唯一确定系数并给出比内公式；重根补出 n·rⁿ、矩阵幂 Mⁿ 把状态向量推向特征方向，相邻项之比振荡收敛到黄金比例 | [README](examples/linear-recurrence/README.md) |
| 54 | 等价无穷小与重要极限 | **高等数学 · 风格 C 八面板仪表盘**：alpha~beta 即比值极限为 1，单位圆面积夹逼给出 sin x/x->1，(1+1/n)^n 单调逼近 e=2.71828；七大常用等价曲线在 x->0 汇向 1，log-log 斜率 1/2/3 标出阶数，乘除可换而加减相消须保留三阶 tan x-sin x ~ x^3/2，复合替换链算出极限 6 | [README](examples/equivalent-infinitesimals/README.md) |
| 55 | 平面图与欧拉公式 | **离散数学 · 风格 D 双面板教程**：立方体图 8 点 12 边 6 面（含外部面）满足 V-E+F=2，面心连出对偶八面体图 V*=F、F*=V、E* 不变；2E=Σlen(f)≥3F 推出 E≤3V-6，无三角形收紧为 E≤2V-4，一眼判出 K5 的 10>9 与 K3,3 的 9>8 必交叉 | [README](examples/planar-euler/README.md) |
| 56 | 树与生成树 | **离散数学 · 风格 A 经典公式链**：6 点 9 边连通图的生成树恰留 n-1=5 条边、任两点唯一路径、加任一非树边成唯一环；Kruskal 升序挑出总权重 12 的最小骨架，拉普拉斯矩阵删一行一列的余子式 det=55 正是生成树总数，Cayley 公式给出 K6 的 6^4=1296 棵 | [README](examples/spanning-trees/README.md) |
| 57 | 命题逻辑与真值表 | **离散数学 · 风格 B 离散豁免版**：布尔方格四顶点对应四行指派，五种联结词逐列生长；p→q 仅在 (T,F) 取假并逐行核验逆否等价，德摩根律逐行比对，由真行极小项写出主析取范式 Σm(1,3) ≡ q | [README](examples/propositional-logic/README.md) |
| 58 | 函数性质 | **离散数学 · 风格 C 八面板仪表盘**：箭头图给出 f:A→B 的唯一像，水平线检验单射（y=x² 限 x≥0 才单射），逐点检查 B 的原像给出满射，双射即一一对应与置换；f 与 f_inv 沿 y=x 镜像，复合 g∘f 与 f∘g 不交换；\|A\|=\|B\|=n 时三者等价且 n^n 个映射中恰有 n! 个双射，0-1 矩阵列和恒 1、行和全 1 即双射 | [README](examples/function-properties/README.md) |
| 59 | 容斥原理 | **离散数学 · 风格 D 双面板教程**：两圆交叠透镜直观「被数两遍」，元素卡片逐一落位验证 5+4−2=7；三圆 7 块原子区（8,4,2,4,2,1,1）净计数全为 1；1..30 的 2/3/5 倍数网格给出 15+10+6−(5+3+2)+1=22，补集 8 个互素数对应欧拉函数 φ(30)=8，推广到 n 集合由 Σ(−1)^{j+1}C(k,j)=1 保证不重不漏 | [README](examples/inclusion-exclusion/README.md) |
| 60 | 构造性证明 | **离散数学 · 风格 A 经典公式链**：存在性命题直接给出可计算见证 w 并验证；令 N=(n+1)!，N+2…N+n+1 被 2…n+1 逐项整除且大于因子，给出任意长连续合数块；有理数 1/3 与 1/2 的分子分母相加得 mediant 2/5 严格居中，反复插入生成 Stern–Brocot 树 | [README](examples/constructive-proof/README.md) |
| 61 | 邻接矩阵 | **离散数学 · 风格 B 离散豁免版**：五点六边图压成对称 0-1 方阵，行和 = 度数且全表之和 12=2\|E\|；A² 每格数出恰好两步的走法（1-3-4、1-5-4 共 2 条），A³ 的迹 tr(A³)=6 数出唯一三角形；换成有向图则矩阵不再对称，行和出度、列和入度、总和等于边数 | [README](examples/adjacency-matrix/README.md) |
| 62 | 排列与组合 | **离散数学 · 风格 C 八面板仪表盘**：从 {A,B,C} 取 2 的有序 6 个排列两两折叠成 3 个组合（差一个 2!），贯通 P(5,3)=60、杨辉三角递推、4!=24 字典序轮转、选 2 与留 3 对称配对、(a+b)^4 系数 1,4,6,4,1、AABC 多重集 12 与圆排列 24 / 隔板法 36 | [README](examples/permutations-combinations/README.md) |
| 63 | LDLS 激光驱动光源 | **半导体技术动画（非数学系列）**：五段式讲解 ~1 μm 连续激光聚焦密封氙灯室、高压点火后关断电极由激光维持无电极等离子体，70×145 μm 光斑输出 170–2100 nm 宽谱光，对比氙灯/氘灯/卤素灯谱线并落到晶圆缺陷检测光路 | [README](examples/ldls/README.md) |
| 64 | 二项式定理 | **离散数学 · 风格 D 双面板教程**：从 n 个括号的二选一路径树与杨辉三角递推出发，4 槽 16 种选法按 b 个数归组得 1,4,6,4,1，合并同类项得 (a+b)⁴ 并以 a=2,b=3 验算 625，最后用对称、行和 2ⁿ 与奇偶子集配对说明交错和归零 | [README](examples/binomial-theorem/README.md) |

后续会持续加入更多数学可视化主题（组合数学与离散数学系列、微分方程、线性代数入门等），每日一篇。

### 新增案例时这样做

1. 新建 `examples/<主题英文>/`，放入自包含场景源码、公式 PNG、BGM 脚本、`precheck.py`、分镜 README。
2. **只在上表追加一行**（主题 + 一句话看点 + 详情链接），不要在主 README 里新增「已收录作品：…」长段落。
3. 更新 [`BGM_REGISTRY.md`](BGM_REGISTRY.md) 的配乐签名与相似度实测值。

## 技术栈 / Toolchain

| 工具 | 用途 |
|------|------|
| **Manim Community 0.22** | 主力渲染引擎：3D 线框曲面、公式对象、逐帧时间轴动画 |
| **matplotlib mathtext** | 在**无 LaTeX** 环境下把公式渲染成 PNG（本机离线关键的避坑方案） |
| **Pillow (PIL)** | 逐帧图像绘制、公式贴图、纯内存动态数字渲染 |
| **numpy** | 数值计算、曲面采样、BGM 波形合成 |
| **ffmpeg**（imageio-ffmpeg 二进制） | H.264 视频编码、AAC 音轨合成 |

全程**无需安装 LaTeX**，适合离线 / 受限环境。

## 配乐差异化约定

系列铁律：**每部动画的配乐必须彼此不同**——调性 / 音色 / 节奏结构至少换两样，仅换随机种子不算。新片配乐与库中任意一片的波形余弦相似度须 < 0.1，且自身无循环。已用配乐签名与下一部选曲建议见 [`BGM_REGISTRY.md`](BGM_REGISTRY.md)。

## 安装

```bash
pip install -r requirements.txt
```

另需系统安装 `ffmpeg` 并加入 PATH（本仓库的渲染流程用 imageio-ffmpeg 自带的二进制即可）。

## 运行

通用流程见任一案例的 README；以最近的雅可比行列式为例：

```bash
cd examples/jacobian-determinant
python precheck.py
manim -pql preview_scene.py JacobianChange
python check_frames.py
manim -pqh jacobian_scene.py JacobianChange
python add_bgm.py
```

高斯积分的公式 PNG 缓存目录 `formulas/` **不需要手动准备**；场景脚本在图片不存在时会用 mathtext 自动生成，且全部使用相对路径，克隆到任意目录即可运行。

## 说明

成片是**基于数学推导的可视化重建**，数值与时序与公式严格一致，但字体与细微透视不做像素级还原；早期高斯案例另按原片逐帧分析做了对齐。
