---
title: "正定矩阵（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/positive-definite) · <a href="/math-for-llms/notebooks/positive-definite.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/positive-definite.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 正定矩阵

[返回中文讲义](/math-for-llms/positive-definite) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 把向量长度写成二次型

改变输入，核对两个计算顺序是否始终相等。
:::

<p class="nb-label">In [1]</p>

```python
from math import sqrt, log
A = ((1, 0), (0, 1), (1, 1))
def dot(x, y):
    return sum(a*b for a, b in zip(x, y, strict=True))

def mv(M, x):
    return tuple(dot(row, x) for row in M)

cols = tuple(zip(*A))
G = tuple(mv(cols, c) for c in cols)
for x in [(3, 1), (1, -1), (0, 0)]:
    y = mv(A, x)
    print(x, "二次型", dot(x, mv(G, x)), "输出长度平方", dot(y, y))
```

```text
(3, 1) 二次型 26 输出长度平方 26
(1, -1) 二次型 2 输出长度平方 2
(0, 0) 二次型 0 输出长度平方 0
```

::: v-pre
## 2. 改变非对角元

固定对角为 2，增大非负的交叉项，寻找从碗底变成鞍点的分界。
:::

<p class="nb-label">In [2]</p>

```python
frames = []
for t in [0, 1, 1.5, 2, 2.5, 3]:
    small, large = 2-t, 2+t
    kind = "正定" if small > 0 else ("半正定，奇异" if small == 0 else "不定")
    print("交叉项", t, "最小特征值", small, kind)
    frames.append(dict(cells=[["非对角元", str(t)], ["行列式", str(small*large)],
                              ["最小特征值", str(small)], ["类型", kind]],
                       caption=f"沿单位差方向取值 {small}，沿单位和方向取值 {large}。"))
```

```text
交叉项 0 最小特征值 2 正定
交叉项 1 最小特征值 1 正定
交叉项 1.5 最小特征值 0.5 正定
交叉项 2 最小特征值 0 半正定，奇异
交叉项 2.5 最小特征值 -0.5 不定
交叉项 3 最小特征值 -1 不定
```

::: v-pre
## 3. 逐项解出下三角因子

先从左上角开平方，最后一个根号下的数等于舒尔补。
:::

<p class="nb-label">In [3]</p>

```python
def chol2(M):
    (a, b), (c, d) = M
    if b != c or a <= 0:
        raise ValueError("需要对称矩阵和正的首主元")
    l11 = sqrt(a)
    l21 = c/l11
    rest = d-l21**2
    if rest <= 0:
        raise ValueError("第二个主元非正")
    return ((l11, 0), (l21, sqrt(rest)))

L = chol2(G)
print("下三角", [[round(v, 5) for v in row] for row in L])
print("对数行列式", round(2*sum(log(L[i][i]) for i in range(2)), 6))
```

```text
下三角 [[1.41421, 0], [0.70711, 1.22474]]
对数行列式 1.098612
```

::: v-pre
## 4. 从半正定出发加一个对角项

给奇异矩阵的两个对角元同时加上相同的量，比较小特征值和条件数。
:::

<p class="nb-label">In [4]</p>

```python
for alpha in [0, 0.01, 0.1, 1]:
    cond = (4+alpha)/alpha if alpha else float("inf")
    print("平移", alpha, "新特征值", (4+alpha, alpha), "条件数", f"{cond:g}")
```

```text
平移 0 新特征值 (4, 0) 条件数 inf
平移 0.01 新特征值 (4.01, 0.01) 条件数 401
平移 0.1 新特征值 (4.1, 0.1) 条件数 41
平移 1 新特征值 (5, 1) 条件数 5
```

::: v-pre
## 5. 用三角方程白化

向量左乘下三角因子的逆，验算变换后的协方差。
:::

<p class="nb-label">In [5]</p>

```python
def forward(x):
    a = x[0]/L[0][0]
    return a, (x[1]-L[1][0]*a)/L[1][1]

W = tuple(zip(forward((1, 0)), forward((0, 1))))
print("白化", [[round(dot(i, mv(G, j)), 6) for j in W] for i in W])
```

```text
白化 [[1.0, 0.0], [0.0, 1.0]]
```

[返回《正定矩阵》](/math-for-llms/positive-definite) · [全书目录](/math-for-llms/)
