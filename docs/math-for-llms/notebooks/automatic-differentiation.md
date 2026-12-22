---
title: "自动微分（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/automatic-differentiation) · <a href="/math-for-llms/notebooks/automatic-differentiation.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/automatic-differentiation.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 自动微分

[返回中文讲义](/math-for-llms/automatic-differentiation) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 给每个数附上一个变化率

用双数表示值和切向量。先算平方，检查乘法中两个输入位置的贡献。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, log1p, isclose


class Dual:
    def __init__(self, x, dx):
        self.x, self.dx = x, dx

    def __add__(self, other):
        return Dual(self.x + other.x, self.dx + other.dx)

    def __mul__(self, other):
        if isinstance(other, (int, float)):
            return Dual(self.x * other, self.dx * other)
        return Dual(self.x * other.x, self.dx * other.x + self.x * other.dx)

    def __neg__(self):
        return Dual(-self.x, -self.dx)


z = Dual(3, 1)
print(f"平方 {(z*z).x}  变化率 {(z*z).dx}")
```

```text
平方 9  变化率 6
```

::: v-pre
## 2. 用同一个函数计算值和方向导数

把权重写两遍，制造一条重复的边。分别从两个坐标方向和等高线方向送入种子。
:::

<p class="nb-label">In [2]</p>

```python
def sigmoid(z):
    if isinstance(z, Dual):
        p = sigmoid(z.x)
        return Dual(p, p*(1-p)*z.dx)
    return exp(min(z, 0))/(1+exp(-abs(z)))


def softplus(z):
    if isinstance(z, Dual):
        return Dual(softplus(z.x), sigmoid(z.x)*z.dx)
    if isinstance(z, (int, float)):
        return max(z, 0) + log1p(exp(-abs(z)))
    return z.softplus()


def program(w, b, half):
    g = w + w + b
    return (softplus(-g) + softplus(g)) * half


seeds = [(1, 0), (0, 1), (1, -2), (2, 1)]
forward = []
for u, v in seeds:
    out = program(Dual(1, u), Dual(-1, v), Dual(0.5, 0))
    forward.append(out.dx)
    print(f"方向 ({u}, {v})  值 {out.x:.6f}  变化率 {out.dx:.6f}")
```

```text
方向 (1, 0)  值 0.813262  变化率 0.462117
方向 (0, 1)  值 0.813262  变化率 0.231059
方向 (1, -2)  值 0.813262  变化率 0.000000
方向 (2, 1)  值 0.813262  变化率 1.155293
```

::: v-pre
## 3. 建立带局部导数的图

每条边保留父节点和局部导数。同一个父节点出现两次时，边也要保留两条。
:::

<p class="nb-label">In [3]</p>

```python
class Node:
    def __init__(self, x, edges=()):
        self.x, self.edges = x, edges

    def __add__(self, other):
        return Node(self.x + other.x, ((self, 1), (other, 1)))

    def __mul__(self, other):
        return Node(self.x * other.x, ((self, other.x), (other, self.x)))

    def __neg__(self):
        return Node(-self.x, ((self, -1),))

    def softplus(self):
        return Node(softplus(self.x), ((self, sigmoid(self.x)),))


w, b = Node(1.0), Node(-1.0)
result = program(w, b, Node(0.5))
print(f"图的输出 {result.x:.6f}  重复输入的边数 {len((w+w).edges)}")
```

```text
图的输出 0.813262  重复输入的边数 2
```

::: v-pre
## 4. 逆拓扑遍历，累加每条边的贡献

先访问父节点再记下当前节点，反过来就是回传顺序。重复调用时要重新清零。
:::

<p class="nb-label">In [4]</p>

```python
def backward(root, zero=0, one=1):
    order, seen = [], set()

    def visit(z):
        if z in seen:
            return
        seen.add(z)
        for parent, _ in z.edges:
            visit(parent)
        order.append(z)

    visit(root)
    for z in order:
        z.grad = zero
    root.grad = one
    for z in reversed(order):
        for parent, local in z.edges:
            parent.grad = parent.grad + z.grad * local
    return order


order = backward(result)
backward(result)
print(f"节点 {len(order)}  反向梯度 ({w.grad:.6f}, {b.grad:.6f})")
frames = []
for (u, v), jvp in zip(seeds, forward):
    inner = w.grad*u + b.grad*v
    h = 1e-5
    fd = (program(1+h*u, -1+h*v, 0.5) - program(1-h*u, -1-h*v, 0.5))/(2*h)
    assert abs(inner-jvp) < 1e-12 and abs(fd-jvp) < 1e-9
    frames.append(dict(cells=[["方向", f"({u}, {v})"], ["前向", f"{jvp:.5f}"],
                              ["梯度点积", f"{inner:.5f}"], ["中心差分", f"{round(fd, 9) + 0.0:.5f}"]],
                       caption=f"方向 ({u}, {v}) 让分差以 {2*u+v} 的速率变化，三种算法的结果在显示精度下一致。"))
```

```text
节点 10  反向梯度 (0.462117, 0.231059)
```

::: v-pre
## 5. 让反向程序也携带变化率

把双数放到节点内部。局部导数也必须能随输入变化，才能读出梯度的方向导数。
:::

<p class="nb-label">In [5]</p>

```python
def curvature(u, v):
    w, b = Node(Dual(1, u)), Node(Dual(-1, v))
    root = program(w, b, Node(Dual(0.5, 0)))
    backward(root, Dual(0, 0), Dual(1, 0))
    return w.grad.dx, b.grad.dx


p = sigmoid(1)
for u, v in seeds:
    x, y = curvature(u, v)
    ref = p*(1-p)*(2*u+v)
    assert isclose(x, 2*ref, abs_tol=1e-12) and isclose(y, ref, abs_tol=1e-12)
    print(f"方向 ({u}, {v})  Hv ({x:.6f}, {y:.6f})")
```

```text
方向 (1, 0)  Hv (0.786448, 0.393224)
方向 (0, 1)  Hv (0.393224, 0.196612)
方向 (1, -2)  Hv (0.000000, 0.000000)
方向 (2, 1)  Hv (1.966119, 0.983060)
```

[返回《自动微分》](/math-for-llms/automatic-differentiation) · [全书目录](/math-for-llms/)
