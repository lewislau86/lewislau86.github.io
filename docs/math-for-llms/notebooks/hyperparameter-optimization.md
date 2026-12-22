---
title: "超参数优化（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/hyperparameter-optimization) · <a href="/math-for-llms/notebooks/hyperparameter-optimization.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/hyperparameter-optimization.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 超参数优化

[返回中文讲义](/math-for-llms/hyperparameter-optimization) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 分离训练、验证和测试

三组固定的合成读数。训练只用第一组，直到候选锁定才打开测试组。
:::

<p class="nb-label">In [1]</p>

```python
from math import isclose, log10
from random import Random
from statistics import mean

train = (1, 3, 2, 2)
valid = (0.8, 1.2, 1.6)
test = (0.9, 1.4, 1.6)
grid = [0, 0.1, 0.25, 0.5, 1, 2, 4, 8]


def fit(lam):
    return mean(train)/(1+lam)


def score(x, data):
    return mean((x-a)**2/2 for a in data)


print(f"训练均值 {mean(train):.2f}  验证均值 {mean(valid):.2f}")
```

```text
训练均值 2.00  验证均值 1.20
```

::: v-pre
## 2. 相同训练预算下的网格搜索

每个候选精确求解一次。记录当前配置和截止目前验证分数最低的配置。
:::

<p class="nb-label">In [2]</p>

```python
def search(candidates):
    trials = []
    for lam in candidates:
        x = fit(lam)
        trials.append((lam, x, score(x, train), score(x, valid)))
    return trials


rows = search(grid)
frames = []
for k, (lam, x, tr, va) in enumerate(rows, 1):
    leader = min(rows[:k], key=lambda r: r[3])
    print(f"系数 {lam:g}  参数 {x:.4f}  训练 {tr:.5f}  验证 {va:.5f}")
    frames.append(dict(cells=[["已试次数", str(k)], ["当前系数", f"{lam:g}"],
                              ["验证损失", f"{va:.5f}"], ["暂优系数", f"{leader[0]:g}"]],
                       caption=f"第 {k} 次试验后，目前最低验证损失为 {leader[3]:.5f}。"))
```

```text
系数 0  参数 2.0000  训练 0.25000  验证 0.37333
系数 0.1  参数 1.8182  训练 0.26653  验证 0.24441
系数 0.25  参数 1.6000  训练 0.33000  验证 0.13333
系数 0.5  参数 1.3333  训练 0.47222  验证 0.06222
系数 1  参数 1.0000  训练 0.75000  验证 0.07333
系数 2  参数 0.6667  训练 1.13889  验证 0.19556
系数 4  参数 0.4000  训练 1.53000  验证 0.37333
系数 8  参数 0.2222  训练 1.83025  验证 0.53136
```

::: v-pre
## 3. 对数均匀抽样

仅演示一种可重放的候选生成方式。此处单一搜索种子不用于算法排名。
:::

<p class="nb-label">In [3]</p>

```python
rng = Random(19)
samples = [10**rng.uniform(-3, 1) for _ in grid]
assert all(-3 <= log10(a) <= 1 for a in samples)
print("对数抽样", *(f"{a:.4f}" for a in samples))
```

```text
对数抽样 0.5111 1.3793 0.1207 0.1112 0.0375 9.7111 0.0144 0.0039
```

::: v-pre
## 4. 缩短训练后，候选名次会不会变化

每个配置都从零开始用相同步长优化带惩罚的目标，比较三步和收敛时的选择。
:::

<p class="nb-label">In [4]</p>

```python
def partial_fit(lam, steps):
    x = 0
    for _ in range(steps):
        x -= 0.15*((1+lam)*x-mean(train))
    return x


for steps in [3, 8, 100]:
    best = min(grid, key=lambda lam: score(partial_fit(lam, steps), valid))
    print(f"训练步数 {steps}  验证最优系数 {best:g}")
    if steps == 100:
        assert isclose(partial_fit(best, steps), fit(best), abs_tol=1e-7)
```

```text
训练步数 3  验证最优系数 0
训练步数 8  验证最优系数 0.5
训练步数 100  验证最优系数 0.5
```

::: v-pre
## 5. 锁定配置后一次测试

只对完整网格中按验证损失选出的配置计算测试损失，不再据此改网格。
:::

<p class="nb-label">In [5]</p>

```python
chosen = min(rows, key=lambda row: row[3])
print(f"锁定系数 {chosen[0]:g}  验证 {chosen[3]:.6f}  测试 {score(chosen[1],test):.6f}")
```

```text
锁定系数 0.5  验证 0.062222  测试 0.043889
```

[返回《超参数优化》](/math-for-llms/hyperparameter-optimization) · [全书目录](/math-for-llms/)
