---
title: "数值优化（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/numerical-optimization) · <a href="/math-for-llms/notebooks/numerical-optimization.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/numerical-optimization.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 数值优化

[返回中文讲义](/math-for-llms/numerical-optimization) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 先检查梯度，再决定往哪走

常数 8 不改变导数。后面会单独改变这个常数，看看数值差分是否同意。
:::

<p class="nb-label">In [1]</p>

```python
from math import isclose, isfinite


def f(x, base=8):
    r = x-2
    square = r*r
    return base+square/2+square*square/4


def grad(x):
    r = x-2
    return r+r**3


x0 = 0.0
print(f"起点目标 {f(x0):g}  梯度 {grad(x0):g}  曲率 {1+3*(x0-2)**2:g}")
```

```text
起点目标 14  梯度 -10  曲率 13
```

::: v-pre
## 2. 并排核对前向差分和中心差分

每次把扰动缩小十倍。有限差分使用原目标，误差以解析导数为准。
:::

<p class="nb-label">In [2]</p>

```python
def slopes(x, h, base=8):
    a, b, c = f(x-h, base), f(x, base), f(x+h, base)
    return (c-b)/h, (c-a)/(2*h)


rows, frames = [], []
for k in range(1, 18):
    h = 1/10**k
    right, center = slopes(x0, h)
    err1, err2 = abs(right-grad(x0)), abs(center-grad(x0))
    rows.append((k, err1, err2))
    frames.append(dict(cells=[["扰动 h", f"1e-{k}"], ["前向误差", f"{err1:.3g}"],
                              ["中心差分", f"{center:.7g}"], ["中心误差", f"{err2:.3g}"]],
                       caption=f"扰动为 10 的负 {k} 次方，前向差分给出 {right:.8g}。"))
    if k in (1, 3, 5, 7, 10, 14, 17):
        print(f"k={k:2}  前向误差 {err1:.4g}  中心误差 {err2:.4g}")
assert rows[4][2] < rows[0][2] and rows[-1][2] > 1
```

```text
k= 1  前向误差 0.6302  中心误差 0.02
k= 3  前向误差 0.006498  中心误差 2e-06
k= 5  前向误差 6.5e-05  中心误差 2.431e-10
k= 7  前向误差 6.47e-07  中心误差 1.637e-08
k=10  前向误差 8.274e-07  中心误差 8.274e-07
k=14  前向误差 0.0524  中心误差 0.1252
k=17  前向误差 10  中心误差 10
```

::: v-pre
## 3. 改一个对导数没有影响的常数

固定差分间距。观察函数值相减时有多少信息还留得下来。
:::

<p class="nb-label">In [3]</p>

```python
for base in (8, 10**8, 10**16):
    center = slopes(0., 1e-5, base)[1]
    print(f"常数 {base:g}  中心差分 {center:.7f}")
```

```text
常数 8  中心差分 -10.0000000
常数 1e+08  中心差分 -10.0001693
常数 1e+16  中心差分 0.0000000
```

::: v-pre
## 4. 搜索充分下降且斜率足够平的试探点

在这个例子中从 1 开始减半即可找到候选。一般问题还需要扩大区间和细化搜索。
:::

<p class="nb-label">In [4]</p>

```python
def search(x, p, c1=1e-4, c2=0.9):
    slope = grad(x)*p
    if slope >= 0:
        raise ValueError("需要下降方向")
    for j in range(25):
        step = 2.0**(-j)
        z = x+step*p
        value = f(z)
        armijo = isfinite(value) and value <= f(x)+c1*step*slope
        curvature = abs(grad(z)*p) <= c2*abs(slope)
        print(f"步长 {step:g}  目标 {value:.6f}  下降 {armijo}  曲率 {curvature}")
        if armijo and curvature:
            return z
    raise RuntimeError("减半序列没有满足强 Wolfe 条件的点")


x1 = search(x0, -grad(x0))
```

```text
步长 1  目标 1064.000000  下降 False  曲率 False
步长 0.5  目标 32.750000  下降 False  曲率 False
步长 0.25  目标 8.140625  下降 True  曲率 True
```

::: v-pre
## 5. 用同一对历史量校正方向，再核验局部模型

一维割线近似给出逆曲率。对比牛顿步的真实下降量和模型预测下降量。
:::

<p class="nb-label">In [5]</p>

```python
s, y = x1-x0, grad(x1)-grad(x0)
assert s*y > 0
p = -s*grad(x1)/y
print(f"割线逆曲率 {s/y:.6f}  新方向 {p:.6f}")
for step in (-grad(x0)/13, -grad(x0)):
    predicted = -(grad(x0)*step+13*step**2/2)
    actual = f(x0)-f(x0+step)
    ratio = actual/predicted if predicted > 0 else None
    print(f"位移 {step:.6f}  预测 {predicted:.6f}  实际 {actual:.6f}")
    if ratio is not None:
        print(f"下降比 {ratio:.6f}")
assert isclose(grad(2), 0)
```

```text
割线逆曲率 0.235294  新方向 -0.147059
位移 0.769231  预测 3.846154  实际 4.668954
下降比 1.213928
位移 10.000000  预测 -550.000000  实际 -1050.000000
```

[返回《数值优化》](/math-for-llms/numerical-optimization) · [全书目录](/math-for-llms/)
