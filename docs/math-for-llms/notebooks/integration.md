---
title: "积分（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/integration) · <a href="/math-for-llms/notebooks/integration.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/integration.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 积分

[返回中文讲义](/math-for-llms/integration) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 先用两端损失算出总降幅

让权重从 0.5 走到 1.5。为方便画图，记录损失下降的速率，即导数的相反数。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, log1p, fsum, isclose, sqrt
from random import Random


def loss(w):
    return log1p(exp(1 - 2*w))


def rate(w):
    return 2 / (1 + exp(2*w - 1))


a, b = 0.5, 1.5
exact = loss(a) - loss(b)
print(f"起点 {loss(a):.6f} 终点 {loss(b):.6f} 降幅 {exact:.6f}")
```

```text
起点 0.693147 终点 0.126928 降幅 0.566219
```

::: v-pre
## 2. 让左右矩形夹住真值

先画四个矩形，再逐次加倍。为什么左右估计之差恰好减半？
:::

<p class="nb-label">In [2]</p>

```python
def rectangles(f, n):
    h = (b - a) / n
    heights = [f(a + i*h) for i in range(n+1)]
    return h*fsum(heights[:-1]), h*fsum(heights[1:])


frames = []
for n in (1, 2, 4, 8, 16, 32, 64):
    upper, lower = rectangles(rate, n)
    assert lower <= exact <= upper
    print(f"{n} 段 下界 {lower:.6f} 上界 {upper:.6f} 差 {upper-lower:.6f}")
    frames.append(dict(cells=[["等分数", str(n)], ["上下界差", f"{upper-lower:.6f}"],
                              ["右端和", f"{lower:.6f}"], ["左端和", f"{upper:.6f}"]],
                       caption=f"真值约为 {exact:.6f}，每个矩形的宽度为 {(b-a)/n:g}。"))
```

```text
1 段 下界 0.238406 上界 1.000000 差 0.761594
2 段 下界 0.388144 上界 0.768941 差 0.380797
4 段 下界 0.474055 上界 0.664454 差 0.190399
8 段 下界 0.519376 上界 0.614575 差 0.095199
16 段 下界 0.542608 上界 0.590208 差 0.047600
32 段 下界 0.554366 上界 0.578166 差 0.023800
64 段 下界 0.560281 上界 0.572181 差 0.011900
```

::: v-pre
## 3. 相同节点，两种权重

保持采样点不变，比较梯形法与辛普森法。后者要求偶数个小区间。
:::

<p class="nb-label">In [3]</p>

```python
def simpson(f, n):
    if n <= 0 or n % 2:
        raise ValueError("需要正偶数个区间")
    h = (b - a) / n
    middle = fsum((4 if i % 2 else 2) * f(a + i*h) for i in range(1, n))
    return h * (f(a) + middle + f(b)) / 3


for n in (4, 8, 16):
    trap = sum(rectangles(rate, n)) / 2
    print(f"{n} 段 梯形 {trap:.8f} 辛普森 {simpson(rate, n):.8f}")
assert isclose(simpson(lambda x: x**3, 4), (b**4-a**4)/4)
```

```text
4 段 梯形 0.56925454 辛普森 0.56615842
8 段 梯形 0.56697530 辛普森 0.56621556
16 段 梯形 0.56640804 辛普森 0.56621895
```

::: v-pre
## 4. 连续分布的平均损失

如果权重在区间上均匀分布，随机抽到的模型平均损失是多少？
:::

<p class="nb-label">In [4]</p>

```python
average = simpson(loss, 256) / (b - a)
print(f"平均损失 {average:.6f} 中点损失 {loss((a+b)/2):.6f}")
```

```text
平均损失 0.345727 中点损失 0.313262
```

::: v-pre
## 5. 同一批样本逐渐增加

用固定种子复现实验。样本数扩大四倍，观察标准误的量级和单次实际误差。
:::

<p class="nb-label">In [5]</p>

```python
rng = Random(42)
samples = [loss(a + (b-a)*rng.random()) for _ in range(4096)]
for n in (256, 1024, 4096):
    mean = fsum(samples[:n]) / n
    variance = fsum((x-mean)**2 for x in samples[:n]) / (n-1)
    print(f"{n} 次 均值 {mean:.6f} 估计标准误 {sqrt(variance/n):.6f}")
```

```text
256 次 均值 0.349605 估计标准误 0.010247
1024 次 均值 0.339372 估计标准误 0.005027
4096 次 均值 0.343592 估计标准误 0.002522
```

[返回《积分》](/math-for-llms/integration) · [全书目录](/math-for-llms/)
