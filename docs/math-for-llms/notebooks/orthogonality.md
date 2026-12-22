---
title: "正交与标准正交（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/orthogonality) · <a href="/math-for-llms/notebooks/orthogonality.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/orthogonality.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 正交与标准正交

[返回中文讲义](/math-for-llms/orthogonality) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 直接用斜基做点积

输入是 (3, 1)。拿到合法读数后，与两列分别做点积能找回原输入吗？
:::

<p class="nb-label">In [1]</p>

```python
from math import hypot
a, b = (1, 0, 1), (0, 1, 1)
y = (3, 1, 4)
def dot(x, y):
    return sum(i*j for i, j in zip(x, y, strict=True))

def unit(x):
    length = hypot(*x)
    if length == 0:
        raise ValueError("零向量没有单位方向")
    return tuple(i/length for i in x)

print("两列点积", dot(a, b), "读出的数", dot(a, y), dot(b, y))
```

```text
两列点积 1 读出的数 7 5
```

::: v-pre
## 2. 逐步扣除重复分量

将系数从 0 增至 1，找出残差与 a 正交的那一步。
:::

<p class="nb-label">In [2]</p>

```python
frames = []
for k in range(5):
    t = k/4
    r = tuple(j-t*i for i, j in zip(a, b))
    overlap = dot(a, r)
    print("系数", t, "点积", overlap, "长度平方", dot(r, r))
    frames.append(dict(cells=[["扣除系数", str(t)], ["剩余长度²", str(dot(r, r))],
                              ["与 a 的点积", str(overlap)], ["是否正交", "是" if overlap == 0 else "否"]],
                       caption=f"从第二列减去 {t} 倍第一列，观察点积何时变号。"))
```

```text
系数 0.0 点积 1.0 长度平方 2.0
系数 0.25 点积 0.5 长度平方 1.625
系数 0.5 点积 0.0 长度平方 1.5
系数 0.75 点积 -0.5 长度平方 1.625
系数 1.0 点积 -1.0 长度平方 2.0
```

::: v-pre
## 3. 构造薄 QR

R 的第二列记录了 b 沿两根新轴各走多远。
:::

<p class="nb-label">In [3]</p>

```python
q1 = unit(a)
r12 = dot(q1, b)
v = tuple(j-r12*i for i, j in zip(q1, b))
q2 = unit(v)
R = ((hypot(*a), r12), (0, hypot(*v)))
print("新轴点积绝对值", round(abs(dot(q1, q2)), 8))
print("R", [[round(t, 5) for t in row] for row in R])
```

```text
新轴点积绝对值 0.0
R [[1.41421, 0.70711], [0, 1.22474]]
```

::: v-pre
## 4. 正交投影与能量分解

用有冲突的记录算一次投影。对照第 2 章的法向量解法。
:::

<p class="nb-label">In [4]</p>

```python
z = (3, 1, 7)
c = (dot(q1, z), dot(q2, z))
p = tuple(c[0]*i+c[1]*j for i, j in zip(q1, q2))
err = tuple(t-s for t, s in zip(z, p))
print("投影", tuple(round(i, 5) for i in p))
print("总量", dot(z, z), "投影", round(dot(p, p)), "残差", round(dot(err, err)))
```

```text
投影 (4.0, 2.0, 6.0)
总量 59 投影 56 残差 3
```

::: v-pre
## 5. 反射也能把列对准坐标轴

观察反射两次后能否回到原位。
:::

<p class="nb-label">In [5]</p>

```python
u = unit((a[0]+hypot(*a), a[1], a[2]))
def reflect(x):
    return tuple(t-2*dot(u, x)*i for t, i in zip(x, u))

print("反射", tuple(round(i, 5)+0.0 for i in reflect(a)))
print("再反射", tuple(round(i, 5)+0.0 for i in reflect(reflect(a))))
```

```text
反射 (-1.41421, 0.0, 0.0)
再反射 (1.0, 0.0, 1.0)
```

[返回《正交与标准正交》](/math-for-llms/orthogonality) · [全书目录](/math-for-llms/)
