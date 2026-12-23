---
title: "偏差与方差的权衡（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/bias-variance-tradeoff) · <a href="/math-for-llms/notebooks/bias-variance-tradeoff.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/bias-variance-tradeoff.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 偏差与方差的权衡

[返回中文讲义](/math-for-llms/bias-variance-tradeoff) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 两档亮度各测一次

每一档的噪声独立，以相同概率取正负一。训练与测试分别枚举。
:::

<p class="nb-label">In [1]</p>

```python
from itertools import product
from statistics import mean
from math import isclose

truth = (2, 4)
amplitude = 1


def records(scale):
    return [(truth[0]+a, truth[1]+b) for a, b in product((-scale, scale), repeat=2)]


train = records(amplitude)
test = records(amplitude)
print("四种等概率训练集", train)
```

```text
四种等概率训练集 [(1, 3), (1, 5), (3, 3), (3, 5)]
```

::: v-pre
## 2. 调节两档之间的差异保留多少

比例取零，两档都报同一个均值。比例取一，两档分别照抄自己的读数。
:::

<p class="nb-label">In [2]</p>

```python
def predict(pair, ratio):
    center = mean(pair)
    return tuple(center + ratio*(v-center) for v in pair)


for r in (0, 0.5, 1):
    print(f"保留 {r:g}  第一档预测", [predict(pair, r)[0] for pair in train])
```

```text
保留 0  第一档预测 [2, 3, 3, 4]
保留 0.5  第一档预测 [1.5, 2.0, 3.0, 3.5]
保留 1  第一档预测 [1, 1, 3, 3]
```

::: v-pre
## 3. 对每个亮度分解误差

用四种训练集的总体方差，分母是四。独立测试读数与每种训练集交叉配对。
:::

<p class="nb-label">In [3]</p>

```python
def decompose(ratio, index, training, testing):
    preds = [predict(pair, ratio)[index] for pair in training]
    average = mean(preds)
    bias2 = (average-truth[index])**2
    variance = mean((p-average)**2 for p in preds)
    noise = mean((y[index]-truth[index])**2 for y in testing)
    test_mse = mean((p-y[index])**2 for p in preds for y in testing)
    train_mse = mean((p-y[index])**2 for p, y in zip(preds, training))
    assert isclose(bias2+variance+noise, test_mse, abs_tol=1e-12)
    return bias2, variance, noise, test_mse, train_mse


for i in (0, 1):
    print(f"档位 {i+1}  偏差平方、方差、噪声、测试、训练", decompose(0.5, i, train, test))
```

```text
档位 1  偏差平方、方差、噪声、测试、训练 (0.25, 0.625, 1, 1.875, 0.375)
档位 2  偏差平方、方差、噪声、测试、训练 (0.25, 0.625, 1, 1.875, 0.375)
```

::: v-pre
## 4. 在同一批训练集上走过七种比例

三根柱子依次表示偏差平方、预测方差、噪声方差。两档等权。
:::

<p class="nb-label">In [4]</p>

```python
def report(ratio, scale):
    data = records(scale)
    parts = [decompose(ratio, i, data, data) for i in (0, 1)]
    return tuple(map(mean, zip(*parts)))


rows, frames = [], []
for j in range(7):
    r = j/6
    b, v, noise, risk, fit = report(r, amplitude)
    rows.append((r, b, v, noise, risk, fit))
    print(f"比例 {r:.3f}  训练 {fit:.4f}  新读数 {risk:.4f}")
    frames.append(dict(cells=[["保留比例", f"{r:.3f}"], ["偏差平方", f"{b:.4f}"],
                              ["预测方差", f"{v:.4f}"], ["新读数均方误差", f"{risk:.4f}"]],
                       caption=f"保留 {r:.1%} 的档位差异，训练误差为 {fit:.4f}，噪声方差为 {noise:g}。",
                       plot=dict(values=[b, v, noise], low=0, high=max(1, noise, (truth[1]-truth[0])**2/4),
                                 bars=True, left="偏差平方", right="噪声方差")))
```

```text
比例 0.000  训练 1.5000  新读数 2.5000
比例 0.167  训练 1.0417  新读数 2.2083
比例 0.333  训练 0.6667  新读数 2.0000
比例 0.500  训练 0.3750  新读数 1.8750
比例 0.667  训练 0.1667  新读数 1.8333
比例 0.833  训练 0.0417  新读数 1.8750
比例 1.000  训练 0.0000  新读数 2.0000
```

::: v-pre
## 5. 只变动测量噪声

按解析式求连续最优比例，再独立枚举它的测试误差。
:::

<p class="nb-label">In [5]</p>

```python
gap = (truth[1]-truth[0])/2
for scale in (0.5, 1, 2):
    best = gap**2/(gap**2+scale**2/2)
    print(f"噪声幅度 {scale:g}  最优比例 {best:.4f}  新读数 {report(best, scale)[3]:.4f}")
```

```text
噪声幅度 0.5  最优比例 0.8889  新读数 0.4861
噪声幅度 1  最优比例 0.6667  新读数 1.8333
噪声幅度 2  最优比例 0.3333  新读数 6.6667
```

[返回《偏差与方差的权衡》](/math-for-llms/bias-variance-tradeoff) · [全书目录](/math-for-llms/)
