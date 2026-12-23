---
title: "泛化界（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/generalization-bounds) · <a href="/math-for-llms/notebooks/generalization-bounds.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/generalization-bounds.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 泛化界

[返回中文讲义](/math-for-llms/generalization-bounds) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 固定一套只用来评估的记录

候选在读评估集之前就已确定。只关心错误率的上界，使用单侧概率。
:::

<p class="nb-label">In [1]</p>

```python
from math import log, sqrt, comb, fsum, log1p, expm1, ceil

n, errors, delta = 100, 5, 0.05
rate = errors/n

def radius(n, k, delta):
    return sqrt(log(k/delta)/(2*n))


def upper(n, errors, k, delta):
    return min(1, errors/n + radius(n, k, delta))


print(f"预先固定  经验风险 {rate:.1%}  上限 {upper(n, errors, 1, delta):.2%}")
print(f"百选一    经验风险 {rate:.1%}  上限 {upper(n, errors, 100, delta):.2%}")
```

```text
预先固定  经验风险 5.0%  上限 17.24%
百选一    经验风险 5.0%  上限 24.49%
```

::: v-pre
## 2. 只增加允许挑选的候选数

把观察到的最低错误率固定为 5%，单独看证明中为选择付出的代价。
:::

<p class="nb-label">In [2]</p>

```python
sizes = [1, 2, 5, 10, 20, 50, 100]
frames = []
for k in sizes:
    r = radius(n, k, delta)
    u = upper(n, errors, k, delta)
    print(f"候选 {k:3d}  每个分到 {delta/k:.4f}  上限 {u:.2%}")
    frames.append(dict(cells=[["候选数", str(k)], ["每项失败预算", f"{delta/k:.4f}"],
                              ["单侧半径", f"{r:.2%}"], ["风险上限", f"{u:.2%}"]],
                       caption=f"在 {k} 个预先列好的规则里选择，保持报告中的最低错误率不变。",
                       plot=dict(values=[rate, r, u], low=0, high=1, bars=True,
                                 left="经验风险", right="风险上限")))
```

```text
候选   1  每个分到 0.0500  上限 17.24%
候选   2  每个分到 0.0250  上限 18.58%
候选   5  每个分到 0.0100  上限 20.17%
候选  10  每个分到 0.0050  上限 21.28%
候选  20  每个分到 0.0025  上限 22.31%
候选  50  每个分到 0.0010  上限 23.58%
候选 100  每个分到 0.0005  上限 24.49%
```

::: v-pre
## 3. 如果所有候选都同样好，会有多少次看起来特别好

以下是单独的合成概率模型。每一项错误相互独立，真实错误率都为 10%。
:::

<p class="nb-label">In [3]</p>

```python
def binom_left(n, p, e):
    return fsum(comb(n, j)*p**j*(1-p)**(n-j) for j in range(e+1))


def any_low(prob, k):
    return -expm1(k*log1p(-prob)) if prob < 1 else 1.0


p = 0.1
one = binom_left(n, p, errors)
for k in (1, 10, 100):
    print(f"候选 {k:3d}  至少一个错不超过 {errors} 次 {any_low(one, k):.4%}")
```

```text
候选   1  至少一个错不超过 5 次 5.7577%
候选  10  至少一个错不超过 5 次 44.7338%
候选 100  至少一个错不超过 5 次 99.7342%
```

::: v-pre
## 4. 比较独立乘法与并集界

完全相同的候选只有一次机会。即使不知道相关结构，仍可以使用并集界。
:::

<p class="nb-label">In [4]</p>

```python
curve = [(k, any_low(one, k), min(1, k*one)) for k in range(1, 101)]
print(f"十个完全相同 {one:.4%}  十个独立 {curve[9][1]:.4%}  并集上界 {curve[9][2]:.4%}")
```

```text
十个完全相同 5.7577%  十个独立 44.7338%  并集上界 57.5769%
```

::: v-pre
## 5. 预先设计评估样本量

控制单侧偏差，不要求观察到特定的错误数。再比较零错误时的专用公式。
:::

<p class="nb-label">In [5]</p>

```python
width = 0.05
for k in (1, 100):
    need = ceil(log(k/delta)/(2*width**2))
    assert radius(need, k, delta) <= width < radius(need-1, k, delta)
    print(f"候选 {k:3d}  半径不超过 {width:.0%}  至少 {need} 条")
print(f"固定规则零错误  二项上限 {1-delta**(1/n):.2%}  Hoeffding 上限 {upper(n, 0, 1, delta):.2%}")
```

```text
候选   1  半径不超过 5%  至少 600 条
候选 100  半径不超过 5%  至少 1521 条
固定规则零错误  二项上限 2.95%  Hoeffding 上限 12.24%
```

[返回《泛化界》](/math-for-llms/generalization-bounds) · [全书目录](/math-for-llms/)
