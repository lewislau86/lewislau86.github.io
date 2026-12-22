---
title: "级数与数列（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/series-and-sequences) · <a href="/math-for-llms/notebooks/series-and-sequences.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/series-and-sequences.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 级数与数列

[返回中文讲义](/math-for-llms/series-and-sequences) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 项在变小，和就会停吗

每次把项数翻倍，观察调和级数新增加的一组，以及几何级数的尾巴。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, fsum, factorial, log, isclose

for n in (2, 4, 8, 16, 32):
    block = fsum(1 / k for k in range(n+1, 2*n+1))
    tail = 0.5**n / (1 - 0.5)
    print(f"n={n} 调和新增 {block:.6f} 几何尾和 {tail:.6g}")
```

```text
n=2 调和新增 0.583333 几何尾和 0.5
n=4 调和新增 0.634524 几何尾和 0.125
n=8 调和新增 0.662872 几何尾和 0.0078125
n=16 调和新增 0.677766 几何尾和 3.05176e-05
n=32 调和新增 0.685396 几何尾和 4.65661e-10
```

::: v-pre
## 2. 去掉零初始化带来的权重缺口

令每次梯度都为 2，先猜第一个滑动平均能否读出 2。
:::

<p class="nb-label">In [2]</p>

```python
beta, m = 0.9, 0.0
for t in range(1, 6):
    m = beta*m + (1-beta)*2
    mass = 1 - beta**t
    print(f"第 {t} 次 权重和 {mass:.5f} 原值 {m:.5f} 修正 {m/mass:.2f}")
    assert isclose(m / mass, 2)
```

```text
第 1 次 权重和 0.10000 原值 0.20000 修正 2.00
第 2 次 权重和 0.19000 原值 0.38000 修正 2.00
第 3 次 权重和 0.27100 原值 0.54200 修正 2.00
第 4 次 权重和 0.34390 原值 0.68780 修正 2.00
第 5 次 权重和 0.40951 原值 0.81902 修正 2.00
```

::: v-pre
## 3. 同一个幂级数的两个端点

把 x 分别设成 1 和 −1。比较部分和与对数的关系。
:::

<p class="nb-label">In [3]</p>

```python
def log_poly(x, n):
    return fsum((-1)**(k+1) * x**k / k for k in range(1, n+1))


for n in (10, 100, 1000):
    print(f"{n} 项 正端误差 {abs(log_poly(1, n)-log(2)):.6f} 负端和 {log_poly(-1, n):.6f}")
```

```text
10 项 正端误差 0.047512 负端和 -2.928968
100 项 正端误差 0.004975 负端和 -5.187378
1000 项 正端误差 0.000500 负端和 -7.485471
```

::: v-pre
## 4. 逐项逼近指数，再做归一化

两个得分为 0 和 −1。先求指数，再看指数误差怎样传给甲的概率。
:::

<p class="nb-label">In [4]</p>

```python
def polynomial(x, degree):
    term = total = 1.0
    for k in range(1, degree+1):
        term *= x / k
        total += term
    return total


gap = 1.0
truth = 1 / (1 + exp(-gap))
frames = []
for degree in range(9):
    r = polynomial(-gap, degree)
    bound = gap**(degree+1) / factorial(degree+1)
    approx = 1 / (1 + r)
    error = abs(approx - truth)
    assert r >= 0 and error <= bound
    print(f"{degree} 阶 概率 {approx:.7f} 误差 {error:.7f} 界 {bound:.7f}")
    frames.append(dict(cells=[["最高次数", str(degree)], ["甲的概率", f"{approx:.7f}"],
                              ["概率绝对误差", f"{error:.7f}"], ["误差上界", f"{bound:.7f}"]],
                       caption=f"保留 {degree+1} 项，乙的近似权重为 {r:.7f}，再与甲的权重 1 归一化。"))
```

```text
0 阶 概率 0.5000000 误差 0.2310586 界 1.0000000
1 阶 概率 1.0000000 误差 0.2689414 界 0.5000000
2 阶 概率 0.6666667 误差 0.0643919 界 0.1666667
3 阶 概率 0.7500000 误差 0.0189414 界 0.0416667
4 阶 概率 0.7272727 误差 0.0037859 界 0.0083333
5 阶 概率 0.7317073 误差 0.0006487 界 0.0013889
6 阶 概率 0.7309645 误差 0.0000941 界 0.0001984
7 阶 概率 0.7310705 误差 0.0000119 界 0.0000248
8 阶 概率 0.7310572 误差 0.0000013 界 0.0000028
```

::: v-pre
## 5. 在更远的位置使用同一个多项式

把分差扩大到 3，先检查权重是否非负，再考虑归一化。
:::

<p class="nb-label">In [5]</p>

```python
for x in (-1, -3):
    print("输入", x, "三阶", round(polynomial(x, 3), 6), "真实指数", round(exp(x), 6))
```

```text
输入 -1 三阶 0.333333 真实指数 0.367879
输入 -3 三阶 -2.0 真实指数 0.049787
```

[返回《级数与数列》](/math-for-llms/series-and-sequences) · [全书目录](/math-for-llms/)
