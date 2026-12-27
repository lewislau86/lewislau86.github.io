---
title: "13.3 · 归一化方法"
description: "用三篇文档的四维表示定位归一化轴，比较训练和推理统计量，再用平移实验推导 RMSNorm 与残差路径的差别。"
pageClass: math-book
outline: 2
---

# 13.3 · 归一化方法

[全书目录](./index.md) · [上一节](./activation-functions.md) · [术语表](./glossary.md) · [下一节](./sampling-methods.md)

::: tip 本章学习目标
能写出每种归一化的统计范围，验证均值和均方根的变化，解释一条残差路径如何影响反向传播。

**前置：** [3.6 矩阵范数](./matrix-norms.md) · [6.4 期望与矩](./expectation-and-moments.md) · [13.2 激活函数](./activation-functions.md)。

**实践方式：** [normalization-techniques.ipynb](/math-for-llms/notebooks/normalization-techniques)（打开实验室可逐格运行） · <a href="/math-for-llms/code/normalization-techniques.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="7" />

甲文档的内容没改，模型参数也没动。只把同时送进模型的第三篇文档换掉，甲的第一个特征却从负数变成了正数。若要把甲的表示缓存起来供下次检索使用，这个变化就值得查清楚。

把三个候选在某一层的隐藏表示排成三行。每行四个特征，只有丙的第一个数 $c$ 可以改变。

$$
X=\begin{pmatrix}
1&2&3&6\\
3&4&5&8\\
c&6&7&10
\end{pmatrix}.
$$

想算清左上角的 1 会变成什么，先拿笔在矩阵里圈出参与计算的数。圈第一行与圈第一列会给出完全不同的答案。

## 1. 哪几个数共用一个分母？ {#axes}

设圈住的下标集合是 $S$，共 $m$ 项。先求均值，再求偏差平方的平均。这里把当前组看作参与变换的全部数，分母取 $m$。

$$
\mu_S=\frac1m\sum_{j\in S}x_j,\qquad
v_S=\frac1m\sum_{j\in S}(x_j-\mu_S)^2.
$$

把偏差除以带稳定项的标准差，再做一次可学习的仿射变换。

$$
\hat x_i=\frac{x_i-\mu_S}{\sqrt{v_S+\varepsilon}},
\qquad y_i=\gamma_i\hat x_i+\beta_i.
$$

先取增益 $\gamma=1$、偏置 $\beta=0$、$\varepsilon=10^{-5}$。甲这一行的均值是 3，偏差是 $(-2,-1,0,3)$，方差为 $14/4=3.5$。若沿这一行做 LayerNorm，首项始终是 $-2/\sqrt{3.5+\varepsilon}$。

若沿第一列做训练态 BatchNorm，就要用到 $1,3,c$。均值为 $(4+c)/3$，左上角的分子变成 $(-1-c)/3$。还没算方差，我们已经知道输出在哪里变号了。

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/normalization-techniques.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/normalization-techniques.py" download>下载完整脚本</a>后运行 `python normalization-techniques.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/normalization-techniques.py)。
:::

<<< @/public/math-for-llms/code/normalization-techniques.py#axes

```text
丙 -9  甲的 BN 0.50800  甲的 LN -1.06904
丙 -1  甲的 BN 0.00000  甲的 LN -1.06904
丙  5  甲的 BN -1.22474  甲的 LN -1.06904
丙 11  甲的 BN -0.92582  甲的 LN -1.06904
```

![丙的首项从负九增至十一时，甲的 BatchNorm 首项从正变负后回升，LayerNorm 首项保持不变。](/math-for-llms/figures/normalization-techniques.svg)

沿蓝线先找到 $c=-1$。第一列均值恰好等于甲的原值，分子为零。再走到 $c=3$，乙、丙相同，甲成了唯一偏小的数。继续增大 $c$，甲与均值越来越远，为什么蓝线反而回升？

<MathSteps lesson="normalization-techniques" title="固定甲和乙，逐格替换丙的第一项">先停在丙为 −1 的位置，再比较 3 和 11。注意橙线代表的甲的行内统计量一直没有变化。</MathSteps>

把第一列的方差展开，得到 $v=2(c^2-4c+7)/9$。所以蓝线等于

$$
\frac{-(1+c)}{\sqrt{2(c^2-4c+7)+9\varepsilon}}.
$$

当 $c$ 越来越大，分母也在增长，整个比值趋向 $-1/\sqrt2$。只跟踪均值会漏掉这次回升。

[![先定位左上角，再看参与它的统计量计算的全部同色格。修改丙的第一项 c 会进入 BatchNorm 的第一列，LayerNorm 则只读取甲的整行。](/math-for-llms/figures/normalization-techniques-intuition.svg)](/math-for-llms/figures/normalization-techniques-intuition.svg)

先定位左上角，再看参与它的统计量计算的全部同色格。修改丙的第一项 c 会进入 BatchNorm 的第一列，LayerNorm 则只读取甲的整行。

## 2. 同一层切到推理模式后读什么？ {#running}

假设用第一列 $(1,3,5)$ 做一次校准，记录均值 3 和总体方差 $8/3$。部署时固定这两个数。把丙换成 $-9$，同一个输入 1 会得到两种输出。

```text
冻结均值 3  方差 2.66667  甲的输出 -1.22474
换批重算 0.50800
```

第一行只用了甲的输入和事先保存的两个数。第二行重新读取了这一批的三个数。第一种方式允许在参数和其余输入都固定时单独预计算甲的表示。第二种方式还依赖同批文档，缓存键中缺少了决定输出的条件。

实际维护运行统计量时，可以把新批次所占的比例记为 $\alpha$，用

$$
\mu_{\rm run}\leftarrow(1-\alpha)\mu_{\rm run}+\alpha\mu_{\rm batch}.
$$

方差也要有自己的更新规则。要复现一个具体实现，需核对新旧权重、训练前向的方差分母、写入缓存时有无无偏修正，以及评估时是否启用了运行统计量。这里的单批校准只用于分离两种数据来源。

若一组里只剩一个值，组内偏差和方差都为零，手算的标准化结果为零。增大 $\varepsilon$ 无法补出第二条观测。某些训练实现会直接拒绝这样的输入。卷积模型里还要数空间位置，批大小为 1 时不一定只有一个观测。

## 3. 平移十个单位，谁还能看出来？ {#rms}

回到甲这一行。希望四个坐标的整体大小稳定，又希望保留它们共同的偏移量，可以直接除以均方根。先省略可学习的增益。

$$
r(x)=\sqrt{\frac1d\sum_{i=1}^d x_i^2+\varepsilon},
\qquad \operatorname{RMSNorm}(x)=\frac{x}{r(x)}.
$$

展开 $x_i=(x_i-\mu)+\mu$ 的平方再平均，交叉项为零，得到 $r^2=v+\mu^2+\varepsilon$。甲原来的均方为 $3.5+9=12.5$。全体加 10 后，方差不变，均方变为 $3.5+169=172.5$。

<<< @/public/math-for-llms/code/normalization-techniques.py#rms

```text
平移  0  LN  首项 -1.0690  均值 0.0000  均方根 0.999999
平移  0  RMS  首项 0.2828  均值 0.8485  均方根 1.000000
平移 10  LN  首项 -1.0690  均值 0.0000  均方根 0.999999
平移 10  RMS  首项 0.8375  均值 0.9898  均方根 1.000000
分组后 -0.99998 0.99998 -1.00000 1.00000
```

读前四行时先看均值列。LayerNorm 的均值仍为零，RMSNorm 的均值从约 0.85 升至约 0.99。再看首项，RMSNorm 连方向都保留了，因为每个坐标都除以同一个正数。最后一行是把四个坐标按相邻两项分成两组后的结果。

平移不变与缩放不变要分开检查。对 $k>0$，把 $kx$ 送入 RMSNorm 相当于在原式里把稳定项换成 $\varepsilon/k^2$。因此当均方远大于稳定项时，正比例缩放几乎不影响输出。输入很小时这个近似就会失效。LayerNorm 对正比例缩放也有同样的限制。

## 4. 写下张量形状，再选择轴 {#shape}

把文档恢复成词元序列，隐藏张量的形状是 $B\times T\times D$，分别代表批、位置和特征。若采用每个词元独立的 LayerNorm，就在最后一维求均值，保留形状 $B\times T\times1$ 以便广播。增益和偏置常写成长度 $D$ 的向量，所有位置共享。

假设一次恰巧 $T=D$，把增益写成 $T\times1$ 也能广播成功，但每个位置用的是同一个标量。把测试形状换成 $2\times3\times5$，再给每个特征不同的增益，更容易发现轴写反的问题。

| 方法 | 固定哪些下标 | 在哪里计算统计量 |
| --- | --- | --- |
| 序列 LayerNorm | 样本、位置 | 该位置的特征 |
| 序列 RMSNorm | 样本、位置 | 同一组特征的均方，保留偏移 |
| 图像 BatchNorm（训练态） | 通道 | 批和空间位置 |
| 图像 InstanceNorm | 样本、通道 | 空间位置 |
| 图像 GroupNorm | 样本、通道组 | 组内通道及空间位置 |

把序列位置也并入训练态 BatchNorm 的统计范围时，靠前的词元可能用到后面的信息。即使注意力矩阵已经做了因果遮罩，仍要单独审查这条路径。填充位置如果进入统计量，也会改变其他词元的结果。

另两种方法直接操作权重。WeightNorm 把一条非零权重向量写成 $w=g v/\lVert v\rVert_2$，允许单独学习长度。SpectralNorm 用矩阵最大奇异值缩放权重，控制线性映射对输入差异的最大放大倍数。幂迭代只给近似值，卷积核展平后的矩阵范数也要与整个卷积算子区分。

## 5. 为什么小方差的通道看起来被压扁了？ {#epsilon}

把带稳定项的标准化坐标再平方平均，得到

$$
\frac1m\sum_i\hat x_i^2=\frac{v}{v+\varepsilon}.
$$

四个读数取 $0.999,0.999,1.001,1.001$，方差恰好是 $10^{-6}$。设稳定项与方差相等，输出能保留几成单位方差？

```text
稳定项 1e-08  输出方差 0.990099
稳定项 1e-06  输出方差 0.500000
稳定项 0.0001  输出方差 0.009901
```

稳定项防止除零，也会限制小信号的增益。接上不同的 $\gamma_i,\beta_i$ 后，最后一层输出的均值和方差还会继续改变。检查实现时，应分别记录仿射变换前后的统计值。

在低精度中，先算 $\mathbb E[x^2]-(\mathbb E[x])^2$ 可能让两个接近的大数相减。可以先减均值再平方，或用稳定的在线更新，并提高归约的累加精度。核对融合算子时还要检查稳定项放在根号内还是根号外。

## 6. 先归一化还是先相加？ {#residual}

令 $N$ 为上面的 LayerNorm，$F$ 为残差分支。沿用列向量记法，两种放置位置对应的雅可比为

$$
\begin{aligned}
y_{\rm pre}&=x+F(N(x)),& J_{\rm pre}&=I+J_FJ_N,\\
y_{\rm post}&=N(x+F(x)),& J_{\rm post}&=J_N(I+J_F).
\end{aligned}
$$

每个雅可比都在对应函数实际收到的输入处求值。前置结构有一项恒等映射直接绕过归一化。用 $F(x)=2x$ 做个方向检查，令所有坐标同时增加 $h$。

<<< @/public/math-for-llms/code/normalization-techniques.py#residual

```text
前置 输出和沿平移方向的导数 4.00000
后置 输出和沿平移方向的导数 0.00000
```

前置时 $N(x+h\mathbf1)=N(x)$，四个输出各加 $h$，和的方向导数就是 4。后置时，进入 $N$ 的四个坐标都加了 $3h$，这部分共同变化恰好被消去。这里只测了一个方向、一个线性分支，后置结构仍能传递其他方向上的变化。

**动手检查。** 在第五格把观测量从所有坐标之和换成第一个坐标，连同断言改为检查 1 和 0。再把整体平移改成只改第一个坐标，观察原来的结论在哪一步失效。

::: warning 常见误区
- 检查归一化时要同时写出统计轴和参数共享轴，二者可能不同。
- 用运行统计量推理仍会受到历史校准数据的影响。
- RMSNorm 保留共同偏移的影响，输出均值通常不为零。
:::

## 本章结论

遇到表示漂移，先固定目标样本，只换同批伙伴。再平移整行、缩小方差，最后检查残差相加的位置。这四次操作分别检验了批依赖、中心化、稳定项和梯度路径。

## 检查理解

<details><summary>1 · 丙的首项是多少时，甲的训练态 BN 首项恰好为零？</summary>

令 $(4+c)/3=1$，得到 $c=-1$。稳定项不改变分子。

</details>

<details><summary>2 · 甲的 LN 首项为什么小于 −1？</summary>

它离均值 2 个单位，标准差约为 1.87，标准化后约为 $-1.069$。标准差没有给单个坐标设上界。

</details>

<details><summary>3 · 把甲四个数都变成 3，两种行归一化有什么区别？</summary>

不加仿射参数时，LayerNorm 得到全零，RMSNorm 各项为 $3/\sqrt{9+\varepsilon}$。

</details>

<details><summary>4 · 运行均值为 3，新批均值为 −1，新批占四分之一，更新后是多少？</summary>

$0.75\times3+0.25\times(-1)=2$。应先确认接口里动量参数对应哪一项。

</details>

<details><summary>5 · 为什么第三格分组后第一对约为正负一？</summary>

第一对均值 1.5，两个偏差分别为 $-0.5,0.5$，除以 $\sqrt{0.25+\varepsilon}$ 后绝对值略小于一。

</details>

<details><summary>6 · 方差是稳定项的九倍，标准化后方差是多少？</summary>

在仿射变换前为 $9/(9+1)=0.9$。

</details>

<details><summary>7 · 给每个坐标都用同一个增益 2 和偏置 3，LN 后的均值是多少？</summary>

中心化结果的均值为零，统一放缩后再加 3，均值为 3。逐坐标增益不同时需要重新计算。

</details>

<details><summary>8 · 把后置分支换成一般矩阵，平移方向一定消失吗？</summary>

只有进入归一化的变化仍是共同平移时才能直接用这个论证。一般矩阵可能把全一方向转到其他方向。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/13-ML-Specific-Math/03-Normalization-Techniques/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/13-ML-Specific-Math/03-Normalization-Techniques/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/13-ML-Specific-Math/03-Normalization-Techniques/exercises.ipynb)。
- [Zhang 与 Sennrich · RMSNorm](https://arxiv.org/abs/1910.07467) · [TinyLLM · 归一化](/tinyllm/normalization)。

下一节：[13.4 采样方法](./sampling-methods.md)。
