---
title: "估计理论（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/estimation-theory) · <a href="/math-for-llms/notebooks/estimation-theory.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/estimation-theory.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 估计理论

[返回中文讲义](/math-for-llms/estimation-theory) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 二十次里出现十六次甲

只观察计数。把概率设成不同候选值，比较同一份数据的负对数似然，省略公共常数。
:::

<p class="nb-label">In [1]</p>

```python
from math import comb, log, log1p, sqrt, isclose
from statistics import NormalDist


n, k = 20, 16
estimate = k/n


def nll(p):
    return -k*log(p)-(n-k)*log1p(-p)


for p in [0.5, 0.6, 0.7, 0.8, 0.9]:
    print(f"候选 {p:.1f}  总损失 {nll(p):.6f}")
```

```text
候选 0.5  总损失 13.862944
候选 0.6  总损失 11.838373
候选 0.7  总损失 10.522690
候选 0.8  总损失 10.008048
候选 0.9  总损失 10.896109
```

::: v-pre
## 2. 枚举所有可能的计数

假装知道生成概率，重复整个实验。比较样本比例与加一平滑的偏差、方差和均方误差。
:::

<p class="nb-label">In [2]</p>

```python
def mass(j, p):
    return comb(n,j)*p**j*(1-p)**(n-j)


def risk(p, add):
    table = [((j+add)/(n+2*add), mass(j,p)) for j in range(n+1)]
    center = sum(t*prob for t, prob in table)
    var = sum((t-center)**2*prob for t, prob in table)
    mse = sum((t-p)**2*prob for t, prob in table)
    assert isclose(mse, (center-p)**2+var)
    return center-p, var, mse


frames, risks = [], []
for p in [0.5, 0.6, 0.7, 0.8, 0.9, 0.95]:
    raw = risk(p, 0)[2]
    bias, var, smooth = risk(p, 1)
    risks.append((p, raw, smooth))
    print(f"真值 {p:g}  原始 {raw:.6f}  平滑 {smooth:.6f}  平滑偏差 {bias:.6f}")
    frames.append(dict(cells=[["假设真值", f"{p:g}"], ["原始 MSE", f"{raw:.5f}"],
                              ["平滑 MSE", f"{smooth:.5f}"], ["平滑偏差", f"{bias:.5f}"]],
                       caption=f"若真值为 {p:g}，平滑后的均方误差变化 {smooth-raw:+.6f}。"))
```

```text
真值 0.5  原始 0.012500  平滑 0.010331  平滑偏差 0.000000
真值 0.6  原始 0.012000  平滑 0.010000  平滑偏差 -0.009091
真值 0.7  原始 0.010500  平滑 0.009008  平滑偏差 -0.018182
真值 0.8  原始 0.008000  平滑 0.007355  平滑偏差 -0.027273
真值 0.9  原始 0.004500  平滑 0.005041  平滑偏差 -0.036364
真值 0.95  原始 0.002375  平滑 0.003636  平滑偏差 -0.040909
```

::: v-pre
## 3. 用得分函数复核信息量

对每个计数算对数似然的斜率。比较斜率平方的期望与闭式信息量。
:::

<p class="nb-label">In [3]</p>

```python
p = 0.6
info = sum(mass(j,p)*((j-n*p)/(p*(1-p)))**2 for j in range(n+1))
print(f"信息量 {info:.6f}  倒数 {1/info:.6f}  比例方差 {risk(p,0)[1]:.6f}")
assert isclose(1/info, risk(p,0)[1])
```

```text
信息量 83.333333  倒数 0.012000  比例方差 0.012000
```

::: v-pre
## 4. 两种区间如何处理全胜

分别把观测计数和全胜计数代进去。注意区间宽度与边界。
:::

<p class="nb-label">In [4]</p>

```python
z = NormalDist().inv_cdf(0.975)


def interval(j, wilson):
    r = j/n
    if not wilson:
        half = z*sqrt(r*(1-r)/n)
        return r-half, r+half
    center = (j+z*z/2)/(n+z*z)
    half = z*sqrt(n*r*(1-r)+z*z/4)/(n+z*z)
    return center-half, center+half


for j in [k, n]:
    for method in [False, True]:
        lo, hi = interval(j, method)
        print(f"{j}/{n}  {'Wilson' if method else 'Wald'}  [{lo:.5f}, {hi:.5f}]")
```

```text
16/20  Wald  [0.62470, 0.97530]
16/20  Wilson  [0.58398, 0.91934]
20/20  Wald  [1.00000, 1.00000]
20/20  Wilson  [0.83887, 1.00000]
```

::: v-pre
## 5. 把真值固定，数区间覆盖了多少概率

将所有能覆盖真值的计数概率相加，检验标称 95% 的区间实际覆盖多少。
:::

<p class="nb-label">In [5]</p>

```python
def coverage(p, wilson):
    def covers(j):
        a, b = interval(j, wilson)
        return a-1e-14 <= p <= b+1e-14
    return sum(mass(j,p) for j in range(n+1) if covers(j))


for p in [0.6, 0.8, 0.95]:
    print(f"真值 {p:g}  Wald {coverage(p,False):.2%}  Wilson {coverage(p,True):.2%}")
```

```text
真值 0.6  Wald 92.80%  Wilson 96.30%
真值 0.8  Wald 92.08%  Wilson 95.63%
真值 0.95  Wald 63.89%  Wilson 92.45%
```

[返回《估计理论》](/math-for-llms/estimation-theory) · [全书目录](/math-for-llms/)
