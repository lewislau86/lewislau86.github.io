---
title: "25.2 · 黎曼几何"
description: "从球面参数化推导度量张量，计算曲线长度，并解释同一个损失函数怎样随度量改变下降方向。"
pageClass: math-book
outline: 2
---

# 25.2 · 黎曼几何

[全书目录](./index.md) · [上一节](./manifolds.md) · [术语表](./glossary.md) · [下一节](./geodesics.md)

::: tip 本章学习目标
从球面参数化推导度量张量，计算曲线长度，并解释同一个损失函数怎样随度量改变下降方向。

**前置：** [25.1 流形](./manifolds.md)。

**实践方式：** [riemannian-geometry.ipynb](/math-for-llms/notebooks/riemannian-geometry)（打开实验室可逐格运行） · <a href="/math-for-llms/code/riemannian-geometry.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="9" />

沿赤道向东走 60°，再到北纬 60° 沿纬线向东走 60°。两次在经纬度表里都只改了一个数字。要是计步器也给出相同里程，就值得检查它是怎样计算距离的。

## 1. 给每个切空间配一把尺

在点 $p$ 处，黎曼度量 $g_p$ 给两个切向量分配一个内积。它对称、双线性、正定，并随点光滑变化。选定局部坐标后，用矩阵 $G(p)$ 表示这把尺：

$$
g_p(u,v)=u^\top G(p)v,\qquad \|v\|_p=\sqrt{v^\top G(p)v}.
$$

例如 $G=\operatorname{diag}(1,4)$ 时，第二个坐标变化一个单位的长度是 2。非对角元则记录两个坐标方向的内积。用同一把尺还可以通过内积除以两个长度，算出非零向量夹角的余弦。

## 2. 从坐标变化算出实际位移

纬度记作 $\phi$，经度记作 $\lambda$，都用弧度。单位球面的一块参数化为

$$
X(\phi,\lambda)=(\cos\phi\cos\lambda,\cos\phi\sin\lambda,\sin\phi).
$$

固定经度对纬度求导得 $X_\phi=(-\sin\phi\cos\lambda,-\sin\phi\sin\lambda,\cos\phi)$。固定纬度则得 $X_\lambda=(-\cos\phi\sin\lambda,\cos\phi\cos\lambda,0)$。两列正交，长度分别为 1 和 $\cos\phi$。将它们并排放入雅可比 $J$：

$$
G=J^\top J=\begin{pmatrix}1&0\\0&\cos^2\phi\end{pmatrix},
\qquad ds^2=d\phi^2+\cos^2\phi\,d\lambda^2.
$$

这里取的是三维欧氏内积诱导出的度量。在极点，所有经度表示同一点，第二列变成零。换用上一节的局部平面坐标，极点处仍有两个独立方向。

[![两段纬圈弧对应相同的经度差。北纬 60° 的纬圈半径减半，沿纬圈的路径长度也减半；这里测量的是指定路径。](/math-for-llms/figures/riemannian-geometry.svg)](/math-for-llms/figures/riemannian-geometry.svg)

两段纬圈弧对应相同的经度差。北纬 60° 的纬圈半径减半，沿纬圈的路径长度也减半；这里测量的是指定路径。

## 3. 把短位移累加成里程

给定曲线 $q(t)$，先算每一时刻的速度模长，再积分：

$$
L(q)=\int_a^b\sqrt{\dot q(t)^\top G(q(t))\dot q(t)}\,dt.
$$

沿固定纬度单调向东走时，纬度导数为零，长度就等于 $\cos\phi$ 乘经度增量。北纬 60° 的度量系数为四分之一，开方后，实际里程只有赤道的一半。

## 动手实验 · 同样的经度变化，在不同纬度走多远 {#lab}

对照第三列和第四列。把度量系数直接乘经度增量，会在哪些纬度低估里程？

<MathSteps lesson="riemannian-geometry" title="同样的经度变化，在不同纬度走多远">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/riemannian-geometry.md)。</MathSteps>

<<< @/public/math-for-llms/code/riemannian-geometry.py#model

下面是脚本的实际输出，前四列依次为纬度、纬圈半径、经度度量系数、纬圈弧长。

```text
0  1.00000  1.00000  1.04720
30  0.86603  0.75000  0.90690
45  0.70711  0.50000  0.74048
60  0.50000  0.25000  0.52360
75  0.25882  0.06699  0.27103
89  0.01745  0.00030  0.01828
北纬 60 度与赤道的长度比 0.5
```

实验指定了走哪条纬线。若只给两个端点，允许改道，最短距离还需要在所有连接它们的分段光滑曲线中取长度下确界。下一节会看到，除赤道以外，普通纬圈上的一段路通常可以抄近道。

## 4. 为什么梯度里会出现逆矩阵

微分 $df_p$ 接受方向 $v$，返回损失的一阶变化。梯度要用一个向量代表这个线性函数，对所有 $v$ 都满足

$$
g_p(\operatorname{grad}f,v)=df_p(v)=\nabla_q f^\top v.
$$

因此 $G\operatorname{grad}f=\nabla_q f$。从向量到线性函数需要乘 $G$，从线性函数回到向量需要解这个方程。实现时通常直接解线性系统。

设局部损失 $f=\phi+\lambda$。在北纬 60°，坐标偏导为 $(1,1)$，黎曼梯度为 $(1,4)$。拿 $v=(2,3)$ 复核，内积给出 $2+4\times3/4=5$，与直接求方向导数相符。比较最陡方向时，必须把候选方向按同一个度量归一化。

## 5. 从地理距离到模型分布

令伯努利模型的成功概率为 $p\in(0,1)$。观测成功与失败时，对数概率的导数分别为 $1/p$ 和 $-1/(1-p)$。按模型概率对导数的平方求平均，得到 Fisher 信息

$$
I(p)=p/p^2+(1-p)/(1-p)^2=1/[p(1-p)].
$$

在区间内部，邻近分布的 KL 散度二阶项为 $I(p)\,dp^2/2$。因此同样小的概率变化，在边界附近造成的局部分布变化更大。自然梯度使用 Fisher 度量，在这个坐标下把普通导数乘以 $p(1-p)$。多参数模型中，冗余参数可能使 Fisher 矩阵奇异，需要说明所用的近似或阻尼。

## 6. 沿曲面比较方向

不同点的速度属于不同切空间。对嵌入欧氏空间且使用诱导度量的球面，可把沿路向量场的普通导数投回当前切空间，得到协变导数。这是与度量相容且无挠的 Levi-Civita 联络在球面上的具体实现。

球面与圆柱面都能在三维空间里弯曲，但小块圆柱面可以沿母线剪开展平，长度保持不变。球面做不到。截面曲率度量二维切平面方向上的内在弯曲，单位球面为 1，平面为 0。双曲空间的负曲率让圆周长随半径增长更快，因而常用于表示分支繁多的层级结构。

::: warning 常见误区
坐标变化量依赖单位。把经度从弧度换成度，度量矩阵的经度项也要乘以弧度换算因子的平方。
:::

## 本章结论

度量决定长度、夹角和梯度。给定曲线后，长度由速度积分得到。给定损失后，梯度由度量和微分共同确定。

## 检查理解

<details><summary>1 · 把单位球半径扩大三倍，度量和长度各变多少？</summary>

雅可比扩大三倍，度量矩阵扩大九倍，长度扩大三倍。

</details>

<details><summary>2 · 北纬 60° 沿纬线走半圈有多长？</summary>

纬圈半径为二分之一，半圈长度为 π/2。

</details>

<details><summary>3 · 在度量对角元为 1 和 4 时，偏导 (2,8) 对应哪个梯度？</summary>

解线性系统得到 (2,2)。第二个分量除以 4。

</details>

<details><summary>4 · 伯努利参数从 0.5 换到 0.1，Fisher 信息如何变化？</summary>

从 4 增到 100/9。相同的无穷小概率增量在后者产生更大的局部分布变化。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/25-Differential-Geometry/02-Riemannian-Geometry/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/25-Differential-Geometry/02-Riemannian-Geometry/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/25-Differential-Geometry/02-Riemannian-Geometry/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/riemannian-geometry.md) · [打开静态图](/math-for-llms/figures/riemannian-geometry.svg)。

[下一节 · 25.3 测地线 →](./geodesics.md)
