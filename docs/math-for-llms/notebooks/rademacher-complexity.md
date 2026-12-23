---
title: "拉德马赫复杂度（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/rademacher-complexity) · <a href="/math-for-llms/notebooks/rademacher-complexity.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/rademacher-complexity.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 拉德马赫复杂度

[返回中文讲义](/math-for-llms/rademacher-complexity) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 同一批输入上列出四类预测

用正负一编码，阈值左负右正。相同输入只能得到相同预测。
:::

<p class="nb-label">In [1]</p>

```python
from itertools import product
from math import sqrt, log
from statistics import mean
from random import Random

xs = [1, 2, 3, 4]


def families(xs):
    grid = sorted(set(xs))
    ranks = [grid.index(x) for x in xs]
    m = len(grid)
    const = [(-1,)*len(xs), (1,)*len(xs)]
    threshold = [tuple(1 if j >= t else -1 for j in ranks) for t in range(m+1)]
    interval = sorted({tuple(1 if a <= j < b else -1 for j in ranks)
                       for a in range(m+1) for b in range(a, m+1)})
    free = [tuple(row[j] for j in ranks) for row in product((-1, 1), repeat=m)]
    return const, threshold, interval, free


classes = families(xs)
print("四类预测向量数", list(map(len, classes)))
```

```text
四类预测向量数 [2, 5, 11, 16]
```

::: v-pre
## 2. 固定一次随机符号，先让规则争取最高分

每对上一个位置得一分，相反扣一分，最后除以样本数。
:::

<p class="nb-label">In [2]</p>

```python
def score(h, signs):
    return sum(v*s for v, s in zip(h, signs))/len(signs)


def best(hypotheses, signs):
    return max(score(h, signs) for h in hypotheses)


example = (1, -1, 1, -1)
print("交替符号下五个阈值的得分", [score(h, example) for h in classes[1]])
print("各类最高分", [best(hs, example) for hs in classes])
```

```text
交替符号下五个阈值的得分 [0.0, -0.5, 0.0, -0.5, 0.0]
各类最高分 [0.0, 0.0, 0.5, 1.0]
```

::: v-pre
## 3. 精确平均所有符号排列

先对规则取最大，再平均符号。交换顺序时每个固定向量的期望都是零。
:::

<p class="nb-label">In [3]</p>

```python
def complexity(hypotheses):
    n = len(hypotheses[0])
    return mean(best(hypotheses, s) for s in product((-1, 1), repeat=n))


samples = [xs, [1, 1, 3, 3], [2, 2, 2, 2]]
table = [[complexity(hs) for hs in families(sample)] for sample in samples]
for sample, row in zip(samples, table):
    print("读数", sample, "复杂度", row)
```

```text
读数 [1, 2, 3, 4] 复杂度 [0.375, 0.59375, 0.84375, 1.0]
读数 [1, 1, 3, 3] 复杂度 [0.375, 0.4375, 0.5, 0.5]
读数 [2, 2, 2, 2] 复杂度 [0.375, 0.375, 0.375, 0.375]
```

::: v-pre
## 4. 重放全部十六种符号

逐帧改变符号，观察哪个阈值获胜。中间的累计均值依赖遍历顺序。
:::

<p class="nb-label">In [4]</p>

```python
frames, maxima = [], []
for signs in product((-1, 1), repeat=len(xs)):
    scores = [score(h, signs) for h in classes[1]]
    maxima.append(max(scores))
    label = "".join("+" if s == 1 else "−" for s in signs)
    frames.append(dict(cells=[["随机符号", label], ["最左获胜切点", str(scores.index(max(scores)))],
                              ["最高分", f"{max(scores):.2f}"], ["累计均值", f"{mean(maxima):.4f}"]],
                       caption=f"第 {len(maxima)} 组符号 {label}，每向右移一次切点，就多判一项为负。",
                       plot=dict(values=scores, low=-1, high=1, bars=True,
                                 left="全为正", right="全为负")))
assert mean(maxima) == table[0][1]
print("最高分频数", [(v, maxima.count(v)) for v in sorted(set(maxima))])
print("有限类上界", round(sqrt(2*log(len(classes[1]))/len(xs)), 5))
```

```text
最高分频数 [(0.0, 2), (0.5, 9), (1.0, 5)]
有限类上界 0.89706
```

::: v-pre
## 5. 与有限次随机估计对照

这里种子只控制随机符号。每轮用同一张符号表比较四类规则。
:::

<p class="nb-label">In [5]</p>

```python
def estimate(seed, trials):
    rng = Random(seed)
    draws = [tuple(rng.choice((-1, 1)) for _ in xs) for _ in range(trials)]
    return [mean(best(hs, s) for s in draws) for hs in classes]


trials = 512
runs = [estimate(seed, trials) for seed in (7, 17, 27)]
for name, values in zip(("常数", "阈值", "区间", "自由"), zip(*runs)):
    print(f"{name}  均值 {mean(values):.5f}  范围 {min(values):.5f} 至 {max(values):.5f}")
```

```text
常数  均值 0.37598  范围 0.35938 至 0.40137
阈值  均值 0.58203  范围 0.57129 至 0.59570
区间  均值 0.84017  范围 0.83496 至 0.84570
自由  均值 1.00000  范围 1.00000 至 1.00000
```

[返回《拉德马赫复杂度》](/math-for-llms/rademacher-complexity) · [全书目录](/math-for-llms/)
