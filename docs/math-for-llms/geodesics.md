---
title: "25.3 · 测地线"
description: "区分弦长、弧长和测地距离，推导球面线性插值，识别重合点与对跖点的计算边界。"
pageClass: math-book
outline: 2
---

# 25.3 · 测地线

[全书目录](./index.md) · [上一节](./riemannian-geometry.md) · [术语表](./glossary.md) · [下一节](./optimization-on-manifolds.md)

::: tip 本章学习目标
区分弦长、弧长和测地距离，推导球面线性插值，识别重合点与对跖点的计算边界。

**前置：** [25.2 黎曼几何](./riemannian-geometry.md) · [15.2 嵌入空间](./embedding-space.md)。

**实践方式：** [geodesics.ipynb](/math-for-llms/notebooks/geodesics)（打开实验室可逐格运行） · <a href="/math-for-llms/code/geodesics.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="9" />

给两条单位嵌入向量做一段过渡，起点和终点相差 120°。计划分六步走完，每一步应该转 20°。有人提议，直接把两条向量按比例相加，再把长度调回 1。这个方案在中点恰好转了 60°。第一步也准吗？

## 1. 最短路线与匀速运动

平面上沿直线匀速运动，加速度为零。在曲面上，把加速度留在切空间里的部分取出来。若这一部分处处为零，就得到按仿射参数行进的测地线：

$$
\nabla_{\dot\gamma}\dot\gamma=0.
$$

沿这样的曲线，速度平方的导数为 $2g(\nabla_{\dot\gamma}\dot\gamma,\dot\gamma)=0$。因此它自动保持速率。给同一条轨迹重新安排忽快忽慢的进度，长度不变，却可能不再满足这个方程。

写成坐标时，基向量本身也随位置变化。用克里斯托费尔符号表示这部分影响，方程为

$$
\ddot q^k+\sum_{i,j}\Gamma^k_{ij}\dot q^i\dot q^j=0,\qquad
\Gamma^k_{ij}=\tfrac12\sum_l G^{kl}(\partial_iG_{jl}+\partial_jG_{il}-\partial_lG_{ij}).
$$

这里 $G^{kl}$ 是逆度量矩阵的元素。代入上一节的纬度、经度度量，得到 $\Gamma^\phi_{\lambda\lambda}=\sin\phi\cos\phi$。在北纬 60° 沿纬圈匀速走，纬度加速度为零，这个修正项却不为零。要走测地线就得离开这条纬圈。

## 2. 在球面上直接构造解

取两个正交单位向量 $a,e$，令 $\gamma(s)=a\cos s+e\sin s$。它始终落在经过球心的二维平面与球面的交线上。求两次导数得 $\gamma''(s)=-\gamma(s)$，加速度完全指向球心，切向分量为零。这就验证了单位速率的大圆运动。

终点为单位向量 $b$ 时，设 $\theta=\arccos(a^\top b)$。任一路径从 $a$ 出发，它相对 $a$ 的夹角变化率的绝对值都不超过自身速率。要看清这一点，设路径为 $x(s)$，对 $\cos\alpha=a^\top x$ 求导，并利用 $x^\top x'=0$：

$$
|\sin\alpha\,\alpha'|=|(a-\cos\alpha\,x)^\top x'|\leq\sin\alpha\,\|x'\|.
$$

在两极以外约去正因子，积分并对端点取极限，得到路径长度至少为 $\theta$。短弧恰好达到这个下界。空间里的直线距离则是 $\sqrt{2-2\cos\theta}=2\sin(\theta/2)$。

## 3. 推出球面线性插值

当 $0<\theta<\pi$ 时，从 $b$ 中去掉平行于 $a$ 的部分，单位化得到 $e=(b-a\cos\theta)/\sin\theta$。把它代回大圆公式，令 $s=t\theta$，整理得球面线性插值（SLERP）：

$$
x(t)=\frac{\sin((1-t)\theta)}{\sin\theta}a+
\frac{\sin(t\theta)}{\sin\theta}b,\qquad 0\leq t\leq 1.
$$

与之对照，弦上插值 $y(t)=(1-t)a+tb$ 的模长平方为 $1-2t(1-t)(1-\cos\theta)$。当夹角为 120° 时，中点的模长只有 0.5。归一化恢复了长度，方向却不会因此改变。

[![橙点沿弦等距，蓝点把弦上点归一化，绿点沿圆弧等角度前进。先比较第一步的 10.893° 与 20°，再看相同的中点。](/math-for-llms/figures/geodesics.svg)](/math-for-llms/figures/geodesics.svg)

橙点沿弦等距，蓝点把弦上点归一化，绿点沿圆弧等角度前进。先比较第一步的 10.893° 与 20°，再看相同的中点。

<MathLens lesson="geodesics" figure="geodesics" />

## 动手实验 · 同一对端点的弦与大圆短弧 {#lab}

两种方法共用起点、终点与进度。先看中点，再比较相邻两行的角度增量。

<MathSteps lesson="geodesics" title="同一对端点的弦与大圆短弧">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/geodesics.md)。</MathSteps>

<<< @/public/math-for-llms/code/geodesics.py#model

下面是脚本的实际输出，前四列依次为进度、弦上模长、弦方向转角、短弧转角。

```text
0/6  1.00000  0.000  0.000
1/6  0.76376  10.893  20.000
2/6  0.57735  30.000  40.000
3/6  0.50000  60.000  60.000
4/6  0.57735  90.000  80.000
5/6  0.76376  109.107  100.000
6/6  1.00000  120.000  120.000
弦长与弧长 1.73205 2.0944
```

第一步弦方向只转了约 10.893°，从第二步到第三步却转了 30°。在非对跖的例子里，归一化弦插值与球面插值扫过同一段短弧，差别出在每一帧对应的位置。只测端点和中点会漏掉这个差别。

## 4. 哪些端点需要单独处理

- **重合点。** 两端相同就返回常值路径。夹角很小时，直接相除容易损失精度，可用归一化线性插值近似。计算反余弦前，应把浮点点积限制在 $[-1,1]$。
- **对跖点。** 若 $b=-a$，弦中点为零，无法归一化。在二维球面上，任选一个垂直于 $a$ 的单位向量都能构造一条最短半圆。需要额外指定经过哪一侧。
- **超过半圈。** 沿大圆走 240° 仍满足测地线方程，但反方向只需走 120°。测地线在足够短的区间内最短，全程要另行判断。

完备性回答另一个问题。连通且完备的有限维黎曼流形上，任意两点间存在实现距离的最短测地线。去掉原点的平面给出一个反例：连接 $(-1,0)$ 和 $(1,0)$ 的路径可以无限靠近长度 2，却无法取到 2。

## 5. 把一个方向带到终点

沿大圆 $\gamma(s)$，初始切向量可以分解成沿运动方向的分量和垂直于大圆所在平面的分量。前者保持系数，方向换成 $\gamma'(s)$，后者保持不动。所得向量场的导数只有法向分量，所以它就是沿这条路径的平行移动。

这给下一节的优化器留下一个问题：如果上一步的动量属于旧点的切空间，要怎样与新点的梯度相加？还要留意，嵌入空间里角速度均匀，并不能保证解码后的语义也均匀变化。后者需要用具体任务检验。

::: warning 常见误区
把余弦距离直接当作球面弧长，会弄错尺度。小角度下，1 减余弦约为角度平方的一半。
:::

## 本章结论

球面测地距离等于圆心角。球面线性插值控制每一步的角度，归一化弦插值只保证结果留在球面上。

## 检查理解

<details><summary>1 · 两条正交单位向量的弦长和球面距离分别是多少？</summary>

由勾股定理得到弦长为 √2，短弧对应四分之一圈，距离为 π/2。

</details>

<details><summary>2 · 为什么实验只用两个坐标？</summary>

两个非共线端点张成一个经过球心的二维平面，短弧完全包含在这个平面内。

</details>

<details><summary>3 · 在单位球面走完整个大圆回到起点，路程和距离各是多少？</summary>

路程为 2π，起终点相同，距离为零。

</details>

<details><summary>4 · 接近对跖时只裁剪点积够吗？</summary>

不够。裁剪能保证反余弦有定义，但不能消除除以很小的正弦带来的敏感性，还要处理路径方向的选择。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/25-Differential-Geometry/03-Geodesics/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/25-Differential-Geometry/03-Geodesics/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/25-Differential-Geometry/03-Geodesics/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/geodesics.md) · [打开静态图](/math-for-llms/figures/geodesics.svg)。

[下一节 · 25.4 流形上的优化 →](./optimization-on-manifolds.md)
