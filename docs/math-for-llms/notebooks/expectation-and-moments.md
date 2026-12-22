---
title: "期望与矩（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/expectation-and-moments) · <a href="/math-for-llms/notebooks/expectation-and-moments.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/expectation-and-moments.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 期望与矩

[返回中文讲义](/math-for-llms/expectation-and-moments) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 两个位置合计出现多少次甲

对每条路径直接计算计数和计数的平方，再用概率加权。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, isclose, log, sqrt

paths = {"甲甲": 0.48, "甲乙": 0.12, "乙甲": 0.12, "乙乙": 0.28}


def E(f):
    return sum(prob*f(s) for s, prob in paths.items())


def count(s):
    return s.count("甲")


mu = E(count)
second = E(lambda s: count(s)**2)
var = E(lambda s: (count(s)-mu)**2)
print(f"均值 {mu:.2f}  二阶原点矩 {second:.2f}  方差 {var:.2f}")
assert isclose(second-mu**2, var)
```

```text
均值 1.20  二阶原点矩 2.16  方差 0.72
```

::: v-pre
## 2. 让两个位置变得独立会怎样

试着先忽略相关性，再补上两倍协方差。
:::

<p class="nb-label">In [2]</p>

```python
p = E(lambda s: s[0] == "甲")
cov = paths["甲甲"]-p**2
independent = 2*p*(1-p)
print(f"独立时方差 {independent:.2f}  两倍协方差 {2*cov:.2f}  实际 {var:.2f}")
assert isclose(var, independent + 2*cov)
```

```text
独立时方差 0.48  两倍协方差 0.24  实际 0.72
```

::: v-pre
## 3. 逐组计算总方差

先揭开首位。已知首位后还会有多少波动？两组的中心又差多少？
:::

<p class="nb-label">In [3]</p>

```python
groups = []
for token in "甲乙":
    mass = E(lambda s: s[0] == token)
    m = E(lambda s: (s[0] == token)*count(s))/mass
    v = E(lambda s: (s[0] == token)*(count(s)-m)**2)/mass
    groups.append((token, mass, m, v))
    print(f"首位{token}  权重 {mass:.2f}  组均值 {m:.2f}  组方差 {v:.2f}")
within = sum(a*v for _, a, m, v in groups)
between = sum(a*(m-mu)**2 for _, a, m, v in groups)
print(f"组内 {within:.2f}  组间 {between:.2f}  总和 {within+between:.2f}")
assert isclose(within+between, var)
```

```text
首位甲  权重 0.60  组均值 1.80  组方差 0.16
首位乙  权重 0.40  组均值 0.30  组方差 0.21
组内 0.18  组间 0.54  总和 0.72
```

::: v-pre
## 4. 将预测从总体均值移向条件均值

混合系数从 0 改到 1。误差中哪一部分即使知道首位也无法消除？
:::

<p class="nb-label">In [4]</p>

```python
frames, risks = [], []
for t in [0, 0.25, 0.5, 0.75, 1]:
    guess = {k: mu+t*(m-mu) for k, a, m, v in groups}
    risk = E(lambda s: (count(s)-guess[s[0]])**2)
    assert isclose(risk, within+(1-t)**2*between)
    risks.append((t, risk))
    frames.append(dict(cells=[["混合系数", f"{t:g}"], ["首位甲预测", f"{guess['甲']:.3f}"],
                              ["首位乙预测", f"{guess['乙']:.3f}"], ["均方误差", f"{risk:.5f}"]],
                       caption=f"向两组的条件均值移动 {t:.0%}，超过组内方差的误差还剩 {risk-within:.5f}。"))
print("均方误差", *(f"{r:.5f}" for _, r in risks))
```

```text
均方误差 0.72000 0.48375 0.31500 0.21375 0.18000
```

::: v-pre
## 5. 用高阶矩和非线性函数读分布

用总体矩计算偏度和峰度。再比较对每条路径先取指数与最后才取指数。
:::

<p class="nb-label">In [5]</p>

```python
skew = E(lambda s: ((count(s)-mu)/sqrt(var))**3)
kurt = E(lambda s: ((count(s)-mu)/sqrt(var))**4)
mgf = E(lambda s: exp(count(s)))
print(f"偏度 {skew:.6f}  峰度 {kurt:.6f}")
print(f"先取指数再平均 {mgf:.6f}  先平均再取指数 {exp(mu):.6f}")
assert log(mgf) >= mu
```

```text
偏度 -0.392837  峰度 1.500000
先取指数再平均 4.479135  先平均再取指数 3.320117
```

[返回《期望与矩》](/math-for-llms/expectation-and-moments) · [全书目录](/math-for-llms/)
