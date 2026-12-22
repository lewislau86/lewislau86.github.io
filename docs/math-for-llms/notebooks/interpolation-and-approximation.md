---
title: "插值与逼近（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/interpolation-and-approximation) · <a href="/math-for-llms/notebooks/interpolation-and-approximation.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/interpolation-and-approximation.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 插值与逼近

[返回中文讲义](/math-for-llms/interpolation-and-approximation) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 三个采样点之间

把一条窄峰曲线当成查找表。先看离峰顶不远的一个中点。
:::

<p class="nb-label">In [1]</p>

```python
from math import cos, fsum, isclose, pi, prod
from bisect import bisect_right


def f(x):
    return 1/(1+25*x*x)


print(f"中点真值 {f(0.1):.6f}  线性插值 {(f(0)+f(0.2))/2:.6f}")
```

```text
中点真值 0.800000  线性插值 0.750000
```

::: v-pre
## 2. 重心形式与两种节点

每组节点只计算一次权重。精确命中节点时直接返回表中数值。
:::

<p class="nb-label">In [2]</p>

```python
def interpolant(xs, ys):
    weights = [1/prod(x-z for j, z in enumerate(xs) if j != i)
               for i, x in enumerate(xs)]

    def evaluate(t):
        if t in xs:
            return ys[xs.index(t)]
        coeff = [w/(t-x) for w, x in zip(weights, xs)]
        return fsum(c*y for c, y in zip(coeff, ys))/fsum(coeff)
    return evaluate


def nodes(n, kind):
    if kind == "等距":
        return [2*i/n-1 for i in range(n+1)]
    return [-cos((2*i+1)*pi/(2*n+2)) for i in range(n+1)]


for kind in ("等距", "切比雪夫"):
    xs = nodes(10, kind)
    poly = interpolant(xs, list(map(f, xs)))
    assert all(poly(x) == f(x) for x in xs)
    print(f"{kind}  最左节点 {xs[0]:.6f}  在 0.95 处 {poly(0.95):.6f}")
print(f"真值 {f(0.95):.6f}")
```

```text
等距  最左节点 -1.000000  在 0.95 处 1.923631
切比雪夫  最左节点 -0.989821  在 0.95 处 0.085535
真值 0.042440
```

::: v-pre
## 3. 固定同一张检查网格

两种方法使用同样多的节点，在同一批 2001 个点上取最大绝对误差。
:::

<p class="nb-label">In [3]</p>

```python
grid = [i/1000 for i in range(-1000, 1001)]
rows, frames = [], []
for n in range(4, 21, 2):
    errors = []
    for kind in ("等距", "切比雪夫"):
        xs = nodes(n, kind)
        poly = interpolant(xs, list(map(f, xs)))
        errors.append(max(abs(poly(t)-f(t)) for t in grid))
    a, b = errors
    rows.append((n, a, b))
    print(f"次数 {n:2}  等距 {a:.5f}  切比雪夫 {b:.5f}")
    frames.append(dict(cells=[["次数上限", str(n)], ["节点个数", str(n+1)],
                              ["等距误差", f"{a:.5f}"], ["切比雪夫误差", f"{b:.5f}"]],
                       caption=f"次数上限为 {n} 时，两个最大网格误差的比值为 {a/b:.2f}。"))
```

```text
次数  4  等距 0.43836  切比雪夫 0.40202
次数  6  等距 0.61695  切比雪夫 0.26423
次数  8  等距 1.04517  切比雪夫 0.17083
次数 10  等距 1.91564  切比雪夫 0.10915
次数 12  等距 3.66326  切比雪夫 0.06922
次数 14  等距 7.19488  切比雪夫 0.04660
次数 16  等距 14.39385  切比雪夫 0.03261
次数 18  等距 29.18565  切比雪夫 0.02249
次数 20  等距 59.82231  切比雪夫 0.01533
```

::: v-pre
## 4. 用自然三次样条接起等距节点

两端二阶导数取零。只对等距网格使用这套三对角消元。
:::

<p class="nb-label">In [4]</p>

```python
def spline(xs, ys):
    n = len(xs)-1
    h = (xs[-1]-xs[0])/n
    diag, rhs, M = [4.0]*(n+1), [0.0]*(n+1), [0.0]*(n+1)
    for i in range(1, n):
        rhs[i] = 6*(ys[i+1]-2*ys[i]+ys[i-1])/h**2
        if i > 1:
            diag[i] -= 1/diag[i-1]
            rhs[i] -= rhs[i-1]/diag[i-1]
    for i in range(n-1, 0, -1):
        M[i] = (rhs[i]-M[i+1])/diag[i]

    def evaluate(t):
        i = min(n-1, max(0, bisect_right(xs, t)-1))
        b = (t-xs[i])/h
        a = 1-b
        return (a*ys[i]+b*ys[i+1]
                +h*h*((a**3-a)*M[i]+(b**3-b)*M[i+1])/6)
    return evaluate


xs = nodes(10, "等距")
ys = list(map(f, xs))
curve = spline(xs, ys)
assert all(isclose(curve(x), f(x)) for x in xs)
print(f"自然样条  在 0.95 处 {curve(0.95):.6f}  网格误差 {max(abs(curve(t)-f(t)) for t in grid):.6f}")
```

```text
自然样条  在 0.95 处 0.042911  网格误差 0.021974
```

::: v-pre
## 5. 给峰顶加一个测量误差

在同一批十一条观测上比较精确插值与偶二次最小二乘。分别检查训练误差和对原曲线的误差。
:::

<p class="nb-label">In [5]</p>

```python
observed = [v+(0.1 if i == 5 else 0) for i, v in enumerate(ys)]
noisy = interpolant(xs, observed)
mean_y = fsum(observed)/len(xs)
mean_x2 = fsum(x*x for x in xs)/len(xs)
q = [x*x-mean_x2 for x in xs]
beta = fsum(a*b for a, b in zip(q, observed))/fsum(a*a for a in q)


def fit(t):
    return mean_y+beta*(t*t-mean_x2)


for name, model in (("插值", noisy), ("二次拟合", fit)):
    train = fsum((model(x)-v)**2 for x, v in zip(xs, observed))/len(xs)
    mse = fsum((model(x)-f(x))**2 for x in grid)/len(grid)
    print(f"{name}  观测均方误差 {train:.6f}  真值网格均方误差 {mse:.6f}")
```

```text
插值  观测均方误差 0.000000  真值网格均方误差 0.589729
二次拟合  观测均方误差 0.050622  真值网格均方误差 0.038804
```

[返回《插值与逼近》](/math-for-llms/interpolation-and-approximation) · [全书目录](/math-for-llms/)
