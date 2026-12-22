---
title: "图神经网络（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/graph-neural-networks) · <a href="/math-for-llms/notebooks/graph-neural-networks.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/graph-neural-networks.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 图神经网络

[返回中文讲义](/math-for-llms/graph-neural-networks) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 一次局部图卷积

只让 A 携带一个单位的信号。先加自环，再用两端的新度数算权重。
:::

<p class="nb-label">In [1]</p>

```python
from math import sqrt, exp, isclose

nodes = "ABCDEF"
edges = ["AB", "AC", "BC", "CD", "DE", "DF", "EF"]
pairs = [(nodes.index(a), nodes.index(b)) for a, b in edges]
n = len(nodes)

def neighborhoods(n, pairs):
    rows = [[i] for i in range(n)]
    for i, j in pairs:
        rows[i].append(j)
        rows[j].append(i)
    return rows

def layer(x, rows):
    return [sum(x[j]/sqrt(len(row)*len(rows[j])) for j in row)
            for row in rows]

rows = neighborhoods(n, pairs)
seed = [1.0, 0, 0, 0, 0, 0]
first = layer(seed, rows)
print("加环度数", list(map(len, rows)))
print("第一层", [round(x, 6) for x in first])
```

```text
加环度数 [3, 3, 4, 4, 3, 3]
第一层 [0.333333, 0.333333, 0.288675, 0.0, 0.0, 0.0]
```

::: v-pre
## 2. 逐层追踪与过平滑

归一化后的差异是否会消失？比较首次到达的层数与很深时的数值。
:::

<p class="nb-label">In [2]</p>

```python
def energy(x):
    z = [a/sqrt(len(r)) for a, r in zip(x, rows)]
    return sum((z[i]-z[j])**2 for i, j in pairs)

history = [seed]
for _ in range(100):
    history.append(layer(history[-1], rows))
frames = []
for k in [0, 1, 2, 3, 5, 10, 20, 50]:
    x = history[k]
    print(f"层 {k:2d}：A {x[0]:.6f}，C {x[2]:.6f}，F {x[5]:.6f}，能量 {energy(x):.8f}")
    frames.append(dict(cells=[["层数", str(k)], ["A", f"{x[0]:.5f}"],
                              ["C", f"{x[2]:.5f}"], ["F", f"{x[5]:.5f}"]],
                       caption=f"第 {k} 层，非零顶点 {sum(v > 0 for v in x)} 个，归一化能量 {energy(x):.8f}。"))
if seed == [1, 0, 0, 0, 0, 0]:
    assert isclose(history[3][5], 1/48)
```

```text
层  0：A 1.000000，C 0.000000，F 0.000000，能量 0.66666667
层  1：A 0.333333，C 0.288675，F 0.000000，能量 0.02546296
层  2：A 0.305556，C 0.264619，F 0.000000，能量 0.01575360
层  3：A 0.280093，C 0.260609，F 0.020833，能量 0.01156157
层  5：A 0.246206，C 0.237778，F 0.053819，能量 0.00633289
层 10：A 0.195358，C 0.203642，F 0.104642，能量 0.00140768
层 20：A 0.160082，C 0.179971，F 0.139918，能量 0.00006955
层 50：A 0.150111，C 0.173279，F 0.149889，能量 0.00000001
```

::: v-pre
## 3. 同时重排特征和边

置换表把旧下标映到新下标。读出时再按旧顺序取回结果。
:::

<p class="nb-label">In [3]</p>

```python
perm = [4, 0, 5, 1, 3, 2]
moved = [0.0]*n
for i in range(n):
    moved[perm[i]] = seed[i]
new_rows = neighborhoods(n, [(perm[i], perm[j]) for i, j in pairs])
new_y = layer(moved, new_rows)
error = max(abs(new_y[perm[i]]-first[i]) for i in range(n))
assert error < 1e-12
print(f"重排还原后的最大误差 {error:.2e}，求和读出 {sum(new_y):.6f}")
```

```text
重排还原后的最大误差 0.00e+00，求和读出 0.955342
```

::: v-pre
## 4. 换一种聚合器

C 接收自己的特征和 A、B、D 三个邻居。分数只为演示局部归一化，不做参数训练。
:::

<p class="nb-label">In [4]</p>

```python
values = [seed[j] for j in rows[2]]
scores = [2*v for v in values]
weights = [exp(s-max(scores)) for s in scores]
alpha = [a/sum(weights) for a in weights]
attention = sum(a*v for a, v in zip(alpha, values))
neighbors = [seed[j] for j in rows[2][1:]]
print(f"C 的邻居均值 {sum(neighbors)/len(neighbors):.6f}，含自身注意力 {attention:.6f}")
print("两个邻域的求和", sum([1, 1]), sum([1, 1, 1]))
```

```text
C 的邻居均值 0.333333，含自身注意力 0.711235
两个邻域的求和 2 3
```

::: v-pre
## 5. 同色起步的颜色细化

把两个图放在一起编码颜色，保证相同数字代表相同签名。六环与两个三角形能分开吗？
:::

<p class="nb-label">In [5]</p>

```python
def refine(graphs, steps):
    colors = [[0]*len(g) for g in graphs]
    for _ in range(steps):
        keys = [[(c[i], tuple(sorted(c[j] for j in row[1:]))) for i, row in enumerate(g)]
                for g, c in zip(graphs, colors)]
        palette = {key: i for i, key in enumerate(sorted({k for group in keys for k in group}))}
        colors = [[palette[k] for k in group] for group in keys]
    return [sorted(c) for c in colors]

cycle = neighborhoods(6, [(i, (i+1)%6) for i in range(6)])
two = neighborhoods(6, [e for e in pairs if e != (2, 3)])
colors = refine([cycle, two], 6)
print("六轮颜色", colors)
```

```text
六轮颜色 [[0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0]]
```

[返回《图神经网络》](/math-for-llms/graph-neural-networks) · [全书目录](/math-for-llms/)
