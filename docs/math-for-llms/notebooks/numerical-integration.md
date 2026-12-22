---
title: "数值积分（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/numerical-integration) · <a href="/math-for-llms/notebooks/numerical-integration.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/numerical-integration.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 数值积分

[返回中文讲义](/math-for-llms/numerical-integration) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 从两个端点估计峰下面积

先用原函数得到参考值，再只看两端，看看会漏掉多少面积。
:::

<p class="nb-label">In [1]</p>

```python
from math import atan, fsum, isclose, sqrt
from random import Random
from statistics import mean


def f(x):
    return 1/(1+25*x*x)


exact = 2*atan(5)/5
print(f"参考面积 {exact:.10f}  单段梯形 {f(-1)+f(1):.10f}")
```

```text
参考面积 0.5493603068  单段梯形 0.0769230769
```

::: v-pre
## 2. 同一批节点，两种求积公式

从两个小区间开始加倍。比较实际误差，并用相邻两层梯形值重建辛普森结果。
:::

<p class="nb-label">In [2]</p>

```python
def rules(func, n):
    if n < 2 or n % 2:
        raise ValueError("需要正偶数个小区间")
    h = 2/n
    ys = [func(-1+i*h) for i in range(n+1)]
    ends = ys[0]+ys[-1]
    odd = fsum(ys[1:-1:2])
    even = fsum(ys[2:-1:2])
    return h*(ends/2+odd+even), h*(ends+4*odd+2*even)/3


rows, frames = [], []
previous = f(-1)+f(1)
for k in range(1, 11):
    n = 2**k
    trap, simp = rules(f, n)
    assert isclose(simp, (4*trap-previous)/3, abs_tol=1e-14)
    previous = trap
    a, b = abs(trap-exact), abs(simp-exact)
    rows.append((n, a, b))
    print(f"区间 {n:4}  梯形误差 {a:.5g}  辛普森误差 {b:.5g}")
    frames.append(dict(cells=[["小区间数", str(n)], ["不同节点", str(n+1)],
                              ["梯形误差", f"{a:.4g}"], ["辛普森误差", f"{b:.4g}"]],
                       caption=f"划为 {n} 段时，辛普森公式给出的面积为 {simp:.10f}。"))
```

```text
区间    2  梯形误差 0.4891  辛普森误差 0.80961
区间    4  梯形误差 0.1078  辛普森误差 0.019298
区间    8  梯形误差 0.0075376  辛普森误差 0.025884
区间   16  梯形误差 0.00013798  辛普森误差 0.0026965
区间   32  梯形误差 4.8118e-05  辛普森误差 1.8163e-05
区间   64  梯形误差 1.2036e-05  辛普森误差 9.0998e-09
区间  128  梯形误差 3.0095e-06  辛普森误差 5.2135e-10
区间  256  梯形误差 7.524e-07  辛普森误差 3.2602e-11
区间  512  梯形误差 1.881e-07  辛普森误差 2.038e-12
区间 1024  梯形误差 4.7025e-08  辛普森误差 1.2734e-13
```

::: v-pre
## 3. 两点高斯求积的能力与边界

检验从常数到四次单项式的积分，再看两个内部节点是否能捕捉中央窄峰。
:::

<p class="nb-label">In [3]</p>

```python
def gauss2(func):
    a = 1/sqrt(3)
    return func(-a)+func(a)


for degree in range(5):
    value = gauss2(lambda x: x**degree)
    truth = 0 if degree % 2 else 2/(degree+1)
    print(f"次数 {degree}  高斯 {value:.6f}  真值 {truth:.6f}")
    assert isclose(value, truth, abs_tol=1e-14) == (degree < 4)
print(f"两点高斯  窄峰面积 {gauss2(f):.8f}")
```

```text
次数 0  高斯 2.000000  真值 2.000000
次数 1  高斯 0.000000  真值 0.000000
次数 2  高斯 0.666667  真值 0.666667
次数 3  高斯 0.000000  真值 0.000000
次数 4  高斯 0.222222  真值 0.400000
两点高斯  窄峰面积 0.21428571
```

::: v-pre
## 4. 把节点留给弯曲得厉害的区间

用两层辛普森的差估计误差。复用三个已有读数，每次二分只增加两次求值。
:::

<p class="nb-label">In [4]</p>

```python
def adaptive(func, tol, depth=24):
    def split(a, b, left, mid, right, budget, level):
        m = (a+b)/2
        p, q = func((a+m)/2), func((m+b)/2)
        coarse = (b-a)*(left+4*mid+right)/6
        fine = (b-a)*(left+4*p+2*mid+4*q+right)/12
        correction = (fine-coarse)/15
        if abs(correction) <= budget:
            return fine+correction, 2
        if level == 0:
            raise ArithmeticError("达到最大深度，误差估计仍未达标")
        u, i = split(a, m, left, p, mid, budget/2, level-1)
        v, j = split(m, b, mid, q, right, budget/2, level-1)
        return u+v, 2+i+j

    value, calls = split(-1, 1, func(-1), func(0), func(1), tol, depth)
    return value, calls+3


for tol in (1e-3, 1e-5, 1e-7, 1e-9):
    value, calls = adaptive(f, tol)
    print(f"容差 {tol:g}  求值 {calls} 次  实际误差 {abs(value-exact):.4g}")
```

```text
容差 0.001  求值 9 次  实际误差 0.02632
容差 1e-05  求值 65 次  实际误差 1.114e-07
容差 1e-07  求值 217 次  实际误差 7.726e-10
容差 1e-09  求值 625 次  实际误差 5.04e-14
```

::: v-pre
## 5. 用对称样本消掉奇函数分量

积分对象换成 f(x)+x，真值不变。两法共享同一张随机表，各用 1024 次函数求值。
:::

<p class="nb-label">In [5]</p>

```python
def tilted(x):
    return f(x)+x


estimates = [[], []]
for seed in range(32):
    rng = Random(seed)
    xs = [rng.uniform(-1, 1) for _ in range(1024)]
    estimates[0].append(2*mean(tilted(x) for x in xs))
    estimates[1].append(mean(tilted(x)+tilted(-x) for x in xs[:512]))
for name, values in zip(("独立", "对偶"), estimates):
    errors = [abs(v-exact) for v in values]
    print(f"{name}  平均绝对误差 {mean(errors):.6f}  范围 [{min(errors):.6f}, {max(errors):.6f}]")
```

```text
独立  平均绝对误差 0.035914  范围 [0.002809, 0.090663]
对偶  平均绝对误差 0.017227  范围 [0.000178, 0.070089]
```

[返回《数值积分》](/math-for-llms/numerical-integration) · [全书目录](/math-for-llms/)
