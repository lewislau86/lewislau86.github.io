---
title: "PAC 学习（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/pac-learning) · <a href="/math-for-llms/notebooks/pac-learning.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/pac-learning.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# PAC 学习

[返回中文讲义](/math-for-llms/pac-learning) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 八档光强上的九个候选阈值

改变训练记录，看看在样本上全对的规则有几个。
:::

<p class="nb-label">In [1]</p>

```python
from itertools import product
from math import ceil, exp, log

levels = range(1, 9)
cuts = range(1, 10)
target = 5
sample = [1, 2, 5, 8]
eps, delta = 1/8, 0.05

def risk(t, xs):
    return sum((x >= t) != (x >= target) for x in xs)/len(xs)


def fit(xs):
    return 1 + max((x for x in xs if x < target), default=0)


print("零训练错误的阈值", [t for t in cuts if risk(t, sample) == 0])
print("选中", fit(sample), "训练错误率", risk(fit(sample), sample),
      "总体错误率", risk(fit(sample), levels))
```

```text
零训练错误的阈值 [3, 4, 5]
选中 3 训练错误率 0.0 总体错误率 0.25
```

::: v-pre
## 2. 把每份短训练集都过一遍

有放回抽样，顺序不同也单独计数。比较严格大于与大于等于。
:::

<p class="nb-label">In [2]</p>

```python
def enumerate_failure(n):
    return sum(risk(fit(xs), levels) > eps
               for xs in product(levels, repeat=n)) / len(levels)**n


for n in range(1, 5):
    print(f"样本数 {n}  失败概率 {enumerate_failure(n):.6f}")
```

```text
样本数 1  失败概率 0.750000
样本数 2  失败概率 0.562500
样本数 3  失败概率 0.421875
样本数 4  失败概率 0.316406
```

::: v-pre
## 3. 用最大负例的分布代替穷举

选出的阈值不超过 t，等价于每次抽样都避开 t 到目标阈值之前的档位。
:::

<p class="nb-label">In [3]</p>

```python
def distribution(n):
    cdf = [0.0] + [(1-(target-t)/len(levels))**n for t in range(1, target+1)]
    return [b-a for a, b in zip(cdf, cdf[1:])]


def failure(n):
    return sum(p for t, p in enumerate(distribution(n), 1) if risk(t, levels) > eps)


assert all(abs(failure(n)-enumerate_failure(n)) < 1e-12 for n in range(1, 5))
print("四次抽样的阈值分布", [round(v, 5) for v in distribution(4)])
```

```text
四次抽样的阈值分布 [0.0625, 0.09009, 0.16382, 0.26978, 0.41382]
```

::: v-pre
## 4. 把本例精确值和两条充分条件并排

保持候选数不变，把允许的失败概率改为 0.01，再看所需样本量。
:::

<p class="nb-label">In [4]</p>

```python
exact_n = 1
while failure(exact_n) > delta:
    exact_n += 1
realizable_n = ceil(log(len(cuts)/delta)/eps)
agnostic_n = ceil(2*log(2*len(cuts)/delta)/eps**2)
print("本例最少", exact_n, "可实现充分量", realizable_n, "不可知充分量", agnostic_n)
for n in (exact_n-1, exact_n):
    print(f"n={n}  失败概率 {failure(n):.6f}")
```

```text
本例最少 11 可实现充分量 42 不可知充分量 754
n=10  失败概率 0.056314
n=11  失败概率 0.042235
```

::: v-pre
## 5. 观察阈值分布向真实边界集中

柱子按选中阈值从小到大排列。右侧两种选择的风险都在允许范围内。
:::

<p class="nb-label">In [5]</p>

```python
sizes = [1, 2, 4, 8, 10, 11, 16, 32]
frames = []
for n in sizes:
    probs = distribution(n)
    assert abs(sum(probs)-1) < 1e-12
    frames.append(dict(cells=[["样本数", str(n)], ["失败概率", f"{failure(n):.3%}"],
                              ["选中真实阈值", f"{probs[-1]:.2%}"], ["失败预算", f"{delta:.1%}"]],
                       caption=f"抽 {n} 次，各柱代表不同训练集让算法选到相应阈值的概率。",
                       plot=dict(values=probs, low=0, high=1, bars=True, left="阈值 1",
                                 right=f"阈值 {target}")))
bound_curve = [(n, failure(n), min(1, len(cuts)*exp(-n*eps))) for n in range(1, 49)]
print(f"抽 16 次仍未选中真实阈值的概率 {1-distribution(16)[-1]:.4%}")
```

```text
抽 16 次仍未选中真实阈值的概率 11.8067%
```

[返回《PAC 学习》](/math-for-llms/pac-learning) · [全书目录](/math-for-llms/)
