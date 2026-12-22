---
title: "6.5 · 集中不等式"
description: "用精确二项右尾校准马尔可夫、切比雪夫、霍夫丁和切尔诺夫上界，再为多个前缀分配误差预算。"
pageClass: math-book
outline: 2
---

# 6.5 · 集中不等式

[全书目录](./index.md) · [上一节](./expectation-and-moments.md) · [术语表](./glossary.md) · [下一节](./stochastic-processes.md)

::: tip 本章学习目标
能区分精确尾概率与保守上界，按独立性、范围和方差信息选界，反推同时检查多个固定前缀的充分样本量。

**前置：** [6.2 常见分布](./common-distributions.md) · [6.4 期望与矩](./expectation-and-moments.md)。

**实践方式：** [concentration-inequalities.ipynb](/math-for-llms/notebooks/concentration-inequalities)（打开实验室可逐格运行） · <a href="/math-for-llms/code/concentration-inequalities.py" download>下载 Python 脚本</a>。Python 3.10 以上，只用标准库。
:::

<MathMap :active="4" />

给定同一个前缀，生成器每次都以 0.6 的概率选择甲。你把前缀重置并独立采样 100 次，记录里却有 75 次甲。这样的偏高结果有多罕见？

先把问题固定下来。假定生成概率确实为 0.6，统计量是 100 次试验中甲的个数 $K$，关心的事件是 $K\ge75$。我们会先算出精确答案，再逐步减少所用的分布信息，看看还能保证什么。

## 1. 先把右尾算准 {#tail}

记 $X_i$ 为第 $i$ 次是否出现甲，$\bar X=K/n$，$p=0.6$，$n=100$。事件也可以写成 $\bar X-p\ge0.15$。因为这次符合二项分布，把从 75 到 100 的所有格子相加即可。

$$
P(K\ge75)=\sum_{k=75}^{100}\binom{100}{k}
\left(\frac35\right)^k\left(\frac25\right)^{100-k}.
$$

::: info 动手核对
本节代码和输出来自本站的[中文实验](./notebooks/concentration-inequalities.md)。点击「打开实验室」再选「运行全部」，或<a href="/math-for-llms/code/concentration-inequalities.py" download>下载完整脚本</a>后运行 `python concentration-inequalities.py`。也可[在 GitHub 查看源码](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/math-for-llms/code/concentration-inequalities.py)。
:::

<<< @/public/math-for-llms/code/concentration-inequalities.py#exact

```text
至少 75 次 0.00118900  超过 75 次 0.00056154
```

脚本把共同的分母 $5^n$ 提到最后，先用整数加完分子。表中结果仅在显示时保留八位小数。若把“至少”误写成“超过”，就会漏掉概率最大的那一个尾部格子，答案相差一倍多。

这也说明，罕见程度是以模型和抽样假设为条件的。它回答假设成立时观察到这种结果的机会，无法直接解释成“模型参数为 0.6 的概率”。

## 2. 只知道均值，最多能说到哪一步？ {#markov}

对非负随机变量 $Y$ 和阈值 $a>0$，逐点都有 $Y\ge a\mathbf1_{\{Y\ge a\}}$。两边取期望并除以 $a$，得到马尔可夫不等式（Markov's inequality）。

$$
P(Y\ge a)\le \frac{E[Y]}a.
$$

取 $Y=\bar X$、$a=0.75$，上界是 0.8。虽然很松，但若一个随机变量以 0.8 的概率取 0.75，其余时候取零，均值也恰好是 0.6，且尾概率就等于这个界。单靠非负性和均值，无法统一给出更小的上界。

再加入方差。改用 $Y=(\bar X-p)^2$、$a=\varepsilon^2$，同一条不等式就变成切比雪夫不等式（Chebyshev's inequality）。

$$
P(\lvert\bar X-p\rvert\ge\varepsilon)
\le\frac{\operatorname{Var}(\bar X)}{\varepsilon^2}
=\frac{p(1-p)}{n\varepsilon^2}.
$$

最后一步用了独立性来消去协方差。取 $\varepsilon=0.15$ 后，右尾包含在这个双侧事件中，因此也能用这个上界。

```text
马尔可夫 0.80000000  切比雪夫 0.10666667
```

若只知道方差有限，距离均值至少 $k$ 个标准差的概率最多为 $1/k^2$。这条保证并没有假定正态分布。

## 3. 指数函数为什么能把尾部压得更紧？ {#chernoff}

对任意 $t>0$，$K\ge nq$ 等价于 $e^{tK}\ge e^{tnq}$。再一次应用马尔可夫不等式，这次让指数把尾部放大。

$$
P(K\ge nq)\le e^{-tnq}E[e^{tK}]
=e^{-tnq}(1-p+pe^t)^n.
$$

最后的幂来自独立性，每一个伯努利变量的矩母函数都是 $1-p+pe^t$。每个正 $t$ 都给出上界，取最小的那个就是切尔诺夫方法（Chernoff method）的要点。对上界取对数再求导，当 $p<q<1$ 时解得

$$
t_*=\ln\frac{q(1-p)}{p(1-q)},\qquad
P(K\ge nq)\le e^{-nD(q\Vert p)}.
$$

这里 $D(q\Vert p)=q\ln(q/p)+(1-q)\ln((1-q)/(1-p))$，是两个伯努利分布之间的 KL 散度。观察方向放在前面，假设的概率放在后面。取 $q=0.75$，可算出 $t_*=\ln2$。

## 4. 不知道完整分布，还能得到指数界吗？ {#hoeffding}

若中心化变量 $Z$ 对一切实数 $t$ 满足 $E[e^{tZ}]\le e^{s^2t^2/2}$，称它具有方差代理为 $s^2$ 的次高斯界。把这个上界代入刚才的指数方法，最小化 $-tu+s^2t^2/2$，就得到 $P(Z\ge u)\le e^{-u^2/(2s^2)}$，其中 $u>0$。

为什么有界变量符合这个条件？设 $X\in[a,b]$，令 $\psi(t)=\ln E[e^{t(X-EX)}]$。零点的函数值和斜率都为零。求两次导数后，$\psi''(t)$ 恰好是在按 $e^{t(X-EX)}$ 重新加权的分布下计算的方差。重新加权后取值仍在 $[a,b]$。以区间中点为预测，均方误差至多 $(b-a)^2/4$，方差不会比它更大。将这一上界积分两次，得到

$$
\psi(t)\le t^2(b-a)^2/8.
$$

这是霍夫丁引理。对 $n$ 个独立且落在 $[0,1]$ 的变量，中心化和的对数矩母函数至多为 $nt^2/8$。将它代入指数方法，最优 $t=4\varepsilon$，得到单侧霍夫丁不等式（Hoeffding's inequality）。

$$
P(\bar X-E\bar X\ge\varepsilon)\le e^{-2n\varepsilon^2}.
$$

若还知道每项方差不超过 $\sigma^2$，且中心化后的绝对值不超过 1，可用伯恩斯坦不等式（Bernstein's inequality）把方差带进分母。下面将三个公式都用于同一个右尾。

<<< @/public/math-for-llms/code/concentration-inequalities.py#bounds

```text
霍夫丁 0.01110900  伯恩斯坦 0.02066507  切尔诺夫 0.00683516
```

本例 $\sigma^2=0.24$，伯恩斯坦分母 $2\sigma^2+2\varepsilon/3=0.58$，比霍夫丁对应的 0.5 大，界反而更松。当事件很稀少、方差很小时，代入实际方差才可能明显获益。

![独立样本增加时，精确右尾和两个指数界一起下降，两个上界都始终高于精确概率。](/math-for-llms/figures/concentration-inequalities.svg)

沿同一个横坐标比较三个点。纵轴按十倍刻度排列，越低表示概率越小。下方的精确值利用了完整二项分布，上方的界给出允许的最大值。

<MathSteps lesson="concentration-inequalities" title="保持 75% 阈值，增加独立抽样次数">比较 100 次和 200 次。读数使用科学记数法时，先看指数，再看前面的有效数字。</MathSteps>

```text
n=100  精确 0.00118900  霍夫丁 0.01110900
n=200  精确 0.00000590  霍夫丁 0.00012341
```

## 5. 一次检查许多前缀，预算怎么分？ {#budget}

换一个任务。对事先选定的 $m$ 个前缀，各自独立重采样 $n$ 次，要求每个频率偏离自身真实概率都不超过 0.05。允许至少一个前缀失败的总概率至多为 0.05。

先把偏高和偏低合并，单个前缀的双侧界为 $2e^{-2n\varepsilon^2}$。再用并集界（union bound），任一前缀失败的概率至多为各个失败概率之和。前缀之间无需独立，每个前缀内部仍要满足所用界的假设。

$$
2m e^{-2n\varepsilon^2}\le\delta
\quad\Longleftarrow\quad
n\ge\frac{\ln(2m/\delta)}{2\varepsilon^2}.
$$

```text
前缀数 1  每个前缀至少取 738 次可满足该界
前缀数 10  每个前缀至少取 1199 次可满足该界
前缀数 100  每个前缀至少取 1659 次可满足该界
```

这是从保守上界反推的充分样本量。若看完结果再挑出最极端的前缀，只按最后展示的一个前缀算，会漏掉选择过程。应预先界定候选集合，或者留出独立的复核数据。

### 若指标不是简单平均

设 $f(X_1,\ldots,X_n)$ 的输入独立，替换第 $i$ 项至多改变输出 $c_i$。麦克迪阿米德不等式（McDiarmid's inequality）给出单侧上界 $\exp(-2u^2/\sum_i c_i^2)$，控制 $f-Ef\ge u$。对样本平均，$c_i=1/n$，代回去正好恢复上面的霍夫丁界。下一节把输入逐个揭开，就能理解这些单步改动怎样累积。

::: warning 常见误区
- 指数界是保证值，不能当作事件实际发生的概率。多个可用上界可以取最小值，并截在 1 以内。
- 右尾和双侧偏差口径不同，比较前先检查事件、端点和系数。
- 长文本里相邻词元通常相关。把生成长度直接代入独立抽样公式，可能严重低估波动。
:::

## 本章结论

给定完整二项模型可以精确求和。若只知道抽样范围、均值或方差，可以用不同条件下的尾界给出保守保证。设计评估时还要明确同时检查多少个候选，以及独立抽样的单位到底是什么。

## 检查理解

<details><summary>1 · 恰好出现 75 次甲的概率怎样得到？</summary>

把至少 75 次的右尾减去至少 76 次的右尾，按显示值约为 0.00062746。

</details>

<details><summary>2 · 为什么马尔可夫不等式需要变量非负？</summary>

阈值以下的部分也要满足 $Y\ge0$，才可以用 $a\mathbf1_{\{Y\ge a\}}$ 作逐点下界。

</details>

<details><summary>3 · 切比雪夫界本身要求独立吗？</summary>

不要求。将样本均值的方差简化为单项方差除以样本数时用了不相关性。

</details>

<details><summary>4 · 为什么指数方法求右尾要取正参数？</summary>

指数变换随原变量递增，才能保留右尾方向。取负参数时不等号方向会反转。

</details>

<details><summary>5 · 本例切尔诺夫最优参数是多少？</summary>

代入 $q=0.75,p=0.6$，比值为 2，所以为 $\ln2$。

</details>

<details><summary>6 · 为什么这里伯恩斯坦界比霍夫丁界松？</summary>

分母 0.58 大于 0.5，负指数的绝对值更小，上界更高。

</details>

<details><summary>7 · 误差容许值减半，其他条件不变，充分样本量如何变化？</summary>

忽略向上取整，样本数与 $1/\varepsilon^2$ 成正比，所以要乘四。

</details>

<details><summary>8 · 将同一条生成序列复制一百份能缩小误差吗？</summary>

不能。复制没有引入新的独立观测，重复项之间完全相关。

</details>

## 参考资料

- RiazML：[英文讲义](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/05-Concentration-Inequalities/notes.md) · [原版理论 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/05-Concentration-Inequalities/theory.ipynb) · [原版练习 Notebook](https://github.com/RiazML/math-for-llms/blob/1fd3d13a099df97532bcfcb356535c1cc57afdba/06-Probability-Theory/05-Concentration-Inequalities/exercises.ipynb)。
- 回看 [二项分布](./common-distributions.md#binomial) · [矩母函数](./expectation-and-moments.md#moments) · [集合的并与交](./sets-and-logic.md)。

下一节把六次观察逐个揭开，看看边读边更新的预测何时能保持公平。[6.6 随机过程 →](./stochastic-processes.md)
