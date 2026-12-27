---
title: "14.8 · 卷积与卷积神经网络"
description: "从一维窗口推导输出形状、参数量与感受野，再沿共享权重计算梯度。"
pageClass: math-book
outline: 2
---

# 14.8 · 卷积与卷积神经网络

[全书目录](./index.md) · [上一节](./generative-models.md) · [术语表](./glossary.md) · [下一节](./tokenization.md)

::: tip 本章学习目标
从一维窗口推导输出形状、参数量与感受野，再沿共享权重计算梯度。

**前置：** [2.2 矩阵运算](./matrix-operations.md) · [14.2 神经网络](./neural-networks.md)。

**实践方式：** [convolutional-networks.ipynb](/math-for-llms/notebooks/convolutional-networks)（打开实验室可逐格运行） · <a href="/math-for-llms/code/convolutional-networks.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="7" />

一行六个像素的亮度依次为 1、1、4、4、2、2。只看一个像素，无法分清自己站在平坦处还是边缘。给它左右各一个邻居，拿右边减去左边，能读出什么？

## 1. 把局部规则写成矩阵

取核 $w=(-1,0,1)$，不补边，步幅为一。深度学习库常用互相关约定，直接按原顺序把核与窗口相乘求和：

$$
y_i=\sum_{j=0}^2 w_jx_{i+j}=x_{i+2}-x_i.
$$

第一扇窗是 $(1,1,4)$，第二扇窗是 $(1,4,4)$。两次都跨过同一处台阶，端点相同，所以连续输出两个 3。若把核翻转再滑动，响应会反号。明确核的方向，才能正确解释上升和下降。

$$
\begin{bmatrix}
-1&0&1&0&0&0\\
0&-1&0&1&0&0\\
0&0&-1&0&1&0\\
0&0&0&-1&0&1
\end{bmatrix}
\begin{bmatrix}1\\1\\4\\4\\2\\2\end{bmatrix}
=
\begin{bmatrix}3\\3\\-2\\-2\end{bmatrix}.
$$

矩阵里绝大多数位置固定为零，非零带沿着行平移。学习时只要保存同一组三个核系数。若每个窗口都单独学三个系数，这四个位置就需要十二个权重。

[![每行向右移动一个窗口，但核的顺序始终是 −1、0、+1。将这一行高亮位置的输入乘权重相加，就得到最右侧的响应。](/math-for-llms/figures/convolutional-networks.svg)](/math-for-llms/figures/convolutional-networks.svg)

每行向右移动一个窗口，但核的顺序始终是 −1、0、+1。将这一行高亮位置的输入乘权重相加，就得到最右侧的响应。

## 动手实验 · 边缘检测器逐格滑动 {#lab}

逐步移动窗口，比较左右端点。最后把每个输入同时加十，脚本会检查响应是否变化。

<MathSteps lesson="convolutional-networks" title="边缘检测器逐格滑动">按步查看各列的变化。完整代码和复核条件见[实验室](./notebooks/convolutional-networks.md)。</MathSteps>

<<< @/public/math-for-llms/code/convolutional-networks.py#model

下面是脚本的实际输出，前四列依次为起点、左端、右端、响应。

```text
0  1  4  3
1  1  4  3
2  4  2  -2
3  4  2  -2
步幅为二 [3, -2]
```

## 2. 最后一个完整窗口从哪里开始

输入长度为 $L$，左右各补 $p$，核长 $k$，步幅 $s$，膨胀率 $d$。核相邻采样点相距 $d$，有效跨度为 $d(k-1)+1$。最后一个起点不能超过补齐后长度减去跨度。若至少能放下一扇窗，输出长度为

$$
L_{\rm out}=\left\lfloor\frac{L+2p-d(k-1)-1}{s}\right\rfloor+1.
$$

本例步幅改成二，合法起点只有 0、2，得到 3 和 −2。若先在右侧多补一个零，就能再放一扇窗，最后的响应也会依赖边界约定。二维图像在高和宽上分别应用公式。

## 3. 通道数和空间尺寸分别决定什么

一幅 $32\times32$ 的 RGB 图像，使用 16 个 $3\times3$ 滤波器，步幅一、四周各补一。每个滤波器看三个输入通道，每个输出通道另有一个偏置，参数量为 $16(3\times3\times3+1)=448$。输出有 $32\times32\times16$ 个标量，每个做 27 次乘加，共 442368 次乘加，不计偏置。若把一次乘和一次加各记作一次浮点操作，数值还要乘二。

最大池化保留窗内最大响应，平均池化保留均值。两者都可通过步幅降低空间分辨率。若细小目标的位置很重要，过早下采样可能让目标完全落在采样间隙里。

## 4. 两层之后一个位置能看到多远

令 $r$ 为感受野跨度，$j$ 为相邻输出中心在原输入上的间距。初值均为一。每加一层，先按旧间距扩张，再更新间距：

$$
r'=r+(k-1)dj,\qquad j'=js.
$$

第一层核长三、步幅二，得到 $r=3,j=2$。第二层核长三、步幅一，得到 $r=7,j=2$。跨度描述可能到达的范围，具体权重为零或激活被截断时，范围内某些点的实际影响仍可为零。

## 5. 梯度怎样回到共享的核

记 $g_i=\partial L/\partial y_i$。对本节无填充、单位步幅的互相关，每个位置都用到同一个 $w_j$，因此

$$
\frac{\partial L}{\partial w_j}=\sum_i g_ix_{i+j}.
$$

若损失取四个输出之和，所有 $g_i=1$，第一个核权重的梯度为 $1+1+4+4=10$。对输入求导则由上面的矩阵转置乘以输出梯度。转置卷积实现这种反向线性映射，降采样丢失的信息通常无法靠转置恢复。

在图像分类里，卷积块常接归一化、非线性和残差连接，最后做全局池化。分割任务要恢复像素位置，往往还要保留浅层的高分辨率特征。与 [14.5 的注意力](./transformer-architecture.md) 对照，卷积在不同位置复用固定的局部核，注意力的混合权重还依赖当前输入。

::: warning 常见误区
核系数和为零可以消去完整窗口里的常数偏移。若原图增亮而补边仍固定为零，边界响应可能改变。
:::

## 本章结论

局部连接限制每次读取的范围，共享权重让同一检测器在多个位置复用。输出尺寸由可放下的窗口数决定，感受野还要累积前面各层的步幅。

## 检查理解

<details><summary>1 · 为何常数区域的响应为零？</summary>

窗口内左右相等，核系数之和为零。

</details>

<details><summary>2 · 两层核长三、步幅都为一，感受野有多宽？</summary>

从一开始，每层增加两个位置，最后为五。

</details>

<details><summary>3 · 图像的高宽都翻倍，参数量和计算量各如何变？</summary>

通道、核和步幅不变且保持同尺寸输出时，参数量不变，乘加次数变为四倍。

</details>

## 参考资料

- RiazML《Math for LLMs》固定版本 · [英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/08-CNN-and-Convolution-Math/notes.md) · [理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/08-CNN-and-Convolution-Math/theory.ipynb) · [练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/14-Math-for-Specific-Models/08-CNN-and-Convolution-Math/exercises.ipynb)。
- 本站中文译编与自编实验 · [逐格运行与结果复核](./notebooks/convolutional-networks.md) · [打开静态图](/math-for-llms/figures/convolutional-networks.svg)。

[下一章 · 15.1 分词原理 →](./tokenization.md)
