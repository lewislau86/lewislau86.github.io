---
title: "最优性条件（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/optimality-conditions) · <a href="/math-for-llms/notebooks/optimality-conditions.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/optimality-conditions.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 最优性条件

[返回中文讲义](/math-for-llms/optimality-conditions) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 从一个样本到两个样本

比较单条负对数损失与两条相反记录的均值。把分差推大能让谁持续受益？
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, log1p, log, isclose


def softplus(x):
    return max(x, 0) + log1p(exp(-abs(x)))


def mean(g):
    return (softplus(g) + softplus(-g))/2


for g in [-2, 0, 1, 2, 10]:
    print(f"分差 {g:3}  只看甲 {softplus(-g):.6f}  均值 {mean(g):.6f}")
```

```text
分差  -2  只看甲 2.126928  均值 1.126928
分差   0  只看甲 0.693147  均值 0.693147
分差   1  只看甲 0.313262  均值 0.813262
分差   2  只看甲 0.126928  均值 1.126928
分差  10  只看甲 0.000045  均值 5.000045
```

::: v-pre
## 2. 沿着一条谷底走

固定分差为零，依次改变权重。给两个参数都加上二次代价，再看最低点。
:::

<p class="nb-label">In [2]</p>

```python
def cost(w, b):
    return mean(2*w+b) + (w*w+b*b)/2


for w in [-1, 0, 0.5, 1]:
    b = -2*w
    print(f"参数 ({w:g}, {b+0:g})  均值 {mean(2*w+b):.6f}  加罚后 {cost(w,b):.6f}")
```

```text
参数 (-1, 2)  均值 0.693147  加罚后 3.193147
参数 (0, 0)  均值 0.693147  加罚后 0.693147
参数 (0.5, -1)  均值 0.693147  加罚后 1.318147
参数 (1, -2)  均值 0.693147  加罚后 3.193147
```

::: v-pre
## 3. 把分差限制在下界以上

先解出固定分差下范数最小的一对参数，再判断下界是否挡住了原点。
:::

<p class="nb-label">In [3]</p>

```python
def solve(c):
    g = max(c, 0)
    w, b = 2*g/5, g/5
    multiplier = 1/(1+exp(-g)) - 0.5 + g/5
    return w, b, multiplier


cases, frames = [], []
for c in [-1, 0, 0.5, 1, 1.5]:
    w, b, mu = solve(c)
    val = cost(w, b)
    cases.append((c, w, b, mu, val))
    print(f"下界 {c:g}  解 ({w:g}, {b:g})  乘子 {mu:.6f}  目标 {val:.6f}")
    frames.append(dict(cells=[["分差下界", f"{c:g}"], ["最优参数", f"({w:g}, {b:g})"],
                              ["乘子", f"{mu:.5f}"], ["最小值", f"{val:.5f}"]],
                       caption=f"下界为 {c:g}，最优分差为 {2*w+b:g}，约束余量为 {2*w+b-c:g}。"))
```

```text
下界 -1  解 (0, 0)  乘子 0.000000  目标 0.693147
下界 0  解 (0, 0)  乘子 0.000000  目标 0.693147
下界 0.5  解 (0.2, 0.1)  乘子 0.222459  目标 0.749077
下界 1  解 (0.4, 0.2)  乘子 0.431059  目标 0.913262
下界 1.5  解 (0.6, 0.3)  乘子 0.617574  目标 1.176413
```

::: v-pre
## 4. 分别验算四条 KKT 条件

约束写成 c−2w−b≤0。试着反转拉格朗日项的符号，哪一步会报错？
:::

<p class="nb-label">In [4]</p>

```python
for c, w, b, mu, val in cases:
    g = 2*w+b
    r = exp(-softplus(-g))-0.5
    assert c-g <= 1e-12 and mu >= 0
    assert abs(mu*(c-g)) < 1e-12
    assert abs(2*r+w-2*mu) < 1e-12 and abs(r+b-mu) < 1e-12
print(f"{len(cases)} 组解全部通过 KKT 检查")
```

```text
5 组解全部通过 KKT 检查
```

::: v-pre
## 5. 乘子等于收紧下界的边际代价吗

在下界 1 附近重新求解两次，用最优值的差商验证乘子。
:::

<p class="nb-label">In [5]</p>

```python
def optimum(c):
    w, b, _ = solve(c)
    return cost(w, b)


h = 1e-5
slope = (optimum(1+h)-optimum(1-h))/(2*h)
print(f"最优值斜率 {slope:.6f}  乘子 {solve(1)[2]:.6f}")
assert isclose(slope, solve(1)[2])
assert isclose(optimum(-1), log(2))
```

```text
最优值斜率 0.431059  乘子 0.431059
```

[返回《最优性条件》](/math-for-llms/optimality-conditions) · [全书目录](/math-for-llms/)
