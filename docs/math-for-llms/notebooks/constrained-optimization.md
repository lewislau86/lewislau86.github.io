---
title: "约束优化（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/constrained-optimization) · <a href="/math-for-llms/notebooks/constrained-optimization.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/constrained-optimization.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 约束优化

[返回中文讲义](/math-for-llms/constrained-optimization) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 预算放在两个坐标之间

两个权重非负且和为 1。消去 y 以后，先检查一元目标的极小点。
:::

<p class="nb-label">In [1]</p>

```python
from math import hypot, isclose


def loss(x, y):
    return ((x-2)**2+9*(y-1)**2)/2


opt = (0.2, 0.8)
for z in [(0, 1), opt, (0.5, 0.5), (1, 0)]:
    print(f"权重 {z}  损失 {loss(*z):.4f}")
```

```text
权重 (0, 1)  损失 2.0000
权重 (0.2, 0.8)  损失 1.8000
权重 (0.5, 0.5)  损失 2.2500
权重 (1, 0)  损失 5.0000
```

::: v-pre
## 2. 从任意点回到线段

先作正交投影，再限制到两个端点之间。比较直接归一化的结果。
:::

<p class="nb-label">In [2]</p>

```python
def project(a, b):
    x = min(1.0, max(0.0, (1+a-b)/2))
    return x, 1-x


for z in [(2, 1), (-1, 2), (0.25, 0.45)]:
    x, y = project(*z)
    print(f"输入 {z}  投影 ({x:g}, {y:g})")
```

```text
输入 (2, 1)  投影 (1, 0)
输入 (-1, 2)  投影 (0, 1)
输入 (0.25, 0.45)  投影 (0.4, 0.6)
```

::: v-pre
## 3. 执行投影梯度下降

从右端点开始。打印投影后的可行点，并跟踪沿约束方向的误差。
:::

<p class="nb-label">In [3]</p>

```python
def update(z, rate):
    x, y = z
    return project(x-rate*(x-2), y-rate*9*(y-1))


path = [(1.0, 0.0)]
for _ in range(6):
    path.append(update(path[-1], 0.1))
frames = []
for k, (x, y) in enumerate(path):
    assert isclose(x+y, 1) and min(x, y) >= 0
    assert isclose(x-opt[0], 0.8*0.5**k)
    print(f"步 {k}  x={x:.4f}  y={y:.4f}  损失 {loss(x,y):.6f}")
    frames.append(dict(cells=[["步数", str(k)], ["权重 x", f"{x:.4f}"],
                              ["权重 y", f"{y:.4f}"], ["损失", f"{loss(x,y):.5f}"]],
                       caption=f"第 {k} 步，两权重之和为 {x+y:g}，横向误差为 {x-opt[0]:.4f}。"))
```

```text
步 0  x=1.0000  y=0.0000  损失 5.000000
步 1  x=0.6000  y=0.4000  损失 2.600000
步 2  x=0.4000  y=0.6000  损失 2.000000
步 3  x=0.3000  y=0.7000  损失 1.850000
步 4  x=0.2500  y=0.7500  损失 1.812500
步 5  x=0.2250  y=0.7750  损失 1.803125
步 6  x=0.2125  y=0.7875  损失 1.800781
```

::: v-pre
## 4. 梯度不为零时怎样判断最优

在解析解检查拉格朗日乘子和投影梯度映射，两种残差都应接近零。
:::

<p class="nb-label">In [4]</p>

```python
x, y = opt
lam = 2-x
gx, gy = x-2, 9*(y-1)
a, b = update(opt, 0.1)
residual = hypot(a-x, b-y)/0.1
assert hypot(gx+lam, gy+lam) < 1e-12 and residual < 1e-12
print(f"乘子 {lam:.2f}  梯度范数 {hypot(gx,gy):.6f}  投影残差 {residual:.6f}")
```

```text
乘子 1.80  梯度范数 2.545584  投影残差 0.000000
```

::: v-pre
## 5. 只投影一次会怎样

把无约束最优点投影回来，再和约束最优点比较。思考哪种距离与损失一致。
:::

<p class="nb-label">In [5]</p>

```python
once = project(2, 1)
print(f"投影一次 {loss(*once):.4f}  约束最优 {loss(*opt):.4f}")
assert loss(*once) > loss(*opt)
```

```text
投影一次 5.0000  约束最优 1.8000
```

[返回《约束优化》](/math-for-llms/constrained-optimization) · [全书目录](/math-for-llms/)
