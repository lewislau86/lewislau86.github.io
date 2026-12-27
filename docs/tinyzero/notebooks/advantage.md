---
title: "TinyZero 第 16 章 · 和棋也值得鼓励吗（Notebook 在线预览）"
pageClass: tinyzero-course
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/package-tinyzero.py 生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回正文](/tinyzero/advantage) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/advantage.ipynb) · <a href="/tinyzero/notebooks/advantage.ipynb" download>下载 .ipynb</a> · <a href="/tinyzero/standalone/advantage.py" download>下载独立 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/advantage.ipynb)

点「打开实验室」，先运行全部，再修改实验格，按 Shift + Enter 重跑。
:::

# TinyZero 第 16 章 · 和棋也值得鼓励吗

[返回正文](/tinyzero/advantage) · Python 3.10+，只需标准库。前面的项目源码格提供完整定义。首次从头运行，随后跳到编号实验格改动。

::: details 项目源码 · metrics.py

<p class="nb-label">In [1]</p>

```python
"""同一组初始种子，分别报告均值及最小最大值。"""

from statistics import mean

SEEDS = (7, 17, 27)


def span(values):
    values = list(map(float, values))
    return f"{mean(values):.3f} [{min(values):.3f}, {max(values):.3f}]"
```

:::

## 1. 同一盘和棋，两个预期

两位棋手都以为自己知道和棋值多少。先算差值再决定符号。

<p class="nb-label">In [2]</p>

```python
import torch

for estimate in (-0.6, 0.6):
    advantage = 0 - estimate
    print("和棋，估值 %+.1f，优势 %+.1f" % (estimate, advantage))
```

```text
和棋，估值 -0.6，优势 +0.6
和棋，估值 +0.6，优势 -0.6
```

## 2. 逐项算出梯度

策略以四分之一概率选胜点。只跟踪胜点分数的上升方向。

<p class="nb-label">In [3]</p>

```python
p = 0.25
prob = torch.tensor([p, 1-p])
reward = torch.tensor([1., -1.])
score = torch.tensor([1-p, -p])
value = float(prob @ reward)
baselines = (0., value, 0.5)
variances = []
for b in baselines:
    g = (reward - b) * score
    avg = prob @ g
    var = prob @ (g - avg).square()
    variances.append(float(var))
    print("基线 %+.1f 均值 %.5f 方差 %.5f" % (b, avg, var))
```

```text
基线 +0.0 均值 0.37500 方差 0.04688
基线 -0.5 均值 0.37500 方差 0.18750
基线 +0.5 均值 0.37500 方差 0.00000
```

## 3. 在同一串抽签上验证

这一格的种子只控制抽签。每个基线复用完全相同的动作。

<p class="nb-label">In [4]</p>

```python
draws = torch.multinomial(prob, 4096, replacement=True,
                          generator=torch.Generator().manual_seed(99))
for b in baselines:
    observed = ((reward - b) * score)[draws]
    print("抽样 %+.1f 均值 %.5f 方差 %.5f" %
          (b, observed.mean(), observed.var(unbiased=False)))
chart = ("两动作题 · 胜点分数的精确梯度方差", list(zip(["无基线", "状态价值", "常数 0.5"], variances)))
```

```text
抽样 +0.0 均值 0.37280 方差 0.04632
抽样 -0.5 均值 0.37061 方差 0.18528
抽样 +0.5 均值 0.37500 方差 0.00000
```

[返回正文](/tinyzero/advantage) · [全书目录](/tinyzero/)
