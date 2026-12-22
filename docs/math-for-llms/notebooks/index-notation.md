---
title: "爱因斯坦求和约定与指标记号（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/index-notation) · <a href="/math-for-llms/notebooks/index-notation.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/index-notation.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 爱因斯坦求和约定与指标记号

[返回中文讲义](/math-for-llms/index-notation) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 先固定输出格，再展开求和轴

用两个查询、四个键、三个特征。挑第二个查询与第三个键，先算三个乘积。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, isclose, sqrt

Q = [[1, 2, 0], [2, -1, 3]]
K = [[1, 0, 1], [0, 2, 1], [3, 2, 1], [-1, 1, 0]]
terms = [a*b for a, b in zip(Q[1], K[2], strict=True)]
print('逐项乘积', terms, '点积', sum(terms))
frames = []
for t, term in enumerate(terms, 1):
    frames.append(dict(cells=[['查询分量', str(Q[1][t-1])], ['键分量', str(K[2][t-1])],
                              ['本项乘积', str(term)], ['部分和', str(sum(terms[:t]))]],
                       caption=f'固定 i = 2、j = 3，读到特征 a = {t}。'
                               f'已累加 {terms[:t]}，还剩 {len(terms)-t} 项。'))
```

```text
逐项乘积 [6, -2, 3] 点积 7
```

::: v-pre
## 2. 用显式循环实现 ia,ja->ij

先确定输出行列数。再把收缩轴移到循环最外层，两种写法应得到同一张表。
:::

<p class="nb-label">In [2]</p>

```python
I, J, D = len(Q), len(K), len(Q[0])
assert all(len(row) == D for row in Q + K)
scores = [[sum(Q[i][a] * K[j][a] for a in range(D))
           for j in range(J)] for i in range(I)]
print('分数', scores)
alt = [[0]*J for _ in range(I)]
for a in range(D):
    for i in range(I):
        for j in range(J):
            alt[i][j] += Q[i][a]*K[j][a]
assert scores == alt and scores[1][2] == sum(terms)
```

```text
分数 [[1, 4, 7, 1], [5, 1, 7, -3]]
```

::: v-pre
## 3. 把对角线和迹分开

检查相同标签在一个操作数里出现两次时，取出的是哪些元素。保留标签和消去标签有何区别？
:::

<p class="nb-label">In [3]</p>

```python
square = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
diag = [square[i][i] for i in range(len(square))]
print('对角线', diag, '迹', sum(diag))
```

```text
对角线 [1, 5, 9] 迹 15
```

::: v-pre
## 4. 从分数到输出：这一次消去键位置

本例为没有掩码的交叉注意力。改变某一个值向量，先判断分数表是否会变化。
:::

<p class="nb-label">In [4]</p>

```python
V = [[1, 0], [0, 1], [2, 1], [1, -1]]


def normalize(row):
    m = max(row)
    u = [exp((z-m)/sqrt(D)) for z in row]
    return [x / sum(u) for x in u]


A = [normalize(row) for row in scores]
Y = [[sum(A[i][j]*V[j][v] for j in range(J))
      for v in range(len(V[0]))] for i in range(I)]
for row in Y:
    print('输出', [round(x, 5) for x in row])
assert len(V) == J and all(isclose(sum(row), 1) for row in A)
```

```text
输出 [1.66403, 0.92424]
输出 [1.71779, 0.76187]
```

::: v-pre
## 5. 练习：同时打乱键和值，再只打乱键

保留每对键和值之间的绑定关系。对照只交换键时第一行输出的变化。
:::

<p class="nb-label">In [5]</p>

```python
order = [2, 1, 0, 3]


def permute(values):
    return [sum(A[0][order[j]] * values[j][v] for j in range(J))
            for v in range(len(V[0]))]


paired = permute([V[j] for j in order])
unpaired = permute(V)
assert all(isclose(a, b) for a, b in zip(paired, Y[0]))
assert not all(isclose(a, b) for a, b in zip(unpaired, Y[0]))
print('同步交换', [round(x, 5) for x in paired])
print('只换键', [round(x, 5) for x in unpaired])
```

```text
同步交换 [1.66403, 0.92424]
只换键 [0.88252, 0.14273]
```

[返回《爱因斯坦求和约定与指标记号》](/math-for-llms/index-notation) · [全书目录](/math-for-llms/)
