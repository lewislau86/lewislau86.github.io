---
title: "干预演算（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/do-calculus) · <a href="/math-for-llms/notebooks/do-calculus.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/do-calculus.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 干预演算

[返回中文讲义](/math-for-llms/do-calculus) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 从四格日志还原分层均值

行是难度，列是是否查资料。每个格子只留下答对数与总数。
:::

<p class="nb-label">In [1]</p>

```python
from fractions import Fraction as F
from itertools import product

bits = (0, 1)
counts = (((64, 80), (18, 20)), ((4, 20), (40, 80)))
n = [sum(size for hits, size in row) for row in counts]
mu = [[F(hits, size) for hits, size in row] for row in counts]
adjust = [sum(F(n[d], sum(n))*mu[d][a] for d in bits) for a in bits]
for d in bits:
    print(("易题", "难题")[d], *(f"{float(x):.0%}" for x in mu[d]))
print("标准化", *adjust, "差", adjust[1]-adjust[0])
```

```text
易题 80% 90%
难题 20% 50%
标准化 1/2 7/10 差 1/5
```

::: v-pre
## 2. 给少见动作更高权重

按动作概率的倒数加权。把每组加权后的总数与目标总体比较。
:::

<p class="nb-label">In [2]</p>

```python
for a in bits:
    w = [F(n[d], counts[d][a][1]) for d in bits]
    total = sum(w[d]*counts[d][a][1] for d in bits)
    ipw = sum(w[d]*counts[d][a][0] for d in bits) / sum(n)
    print(f"A={a} 权重 {w[0]}, {w[1]}  加权题数 {total}  正确率 {ipw}")
    assert total == sum(n) and ipw == adjust[a]
```

```text
A=0 权重 5/4, 5  加权题数 200  正确率 1/2
A=1 权重 5, 5/4  加权题数 200  正确率 7/10
```

::: v-pre
## 3. 换一套机制，让难度不可见

检索只有通过证据到达才能影响作答。隐藏难度后，只给分析者 A、M、Y。
:::

<p class="nb-label">In [3]</p>

```python
units = list(product(bits, range(5), range(4), range(10)))
delivery = (1, 3)


def simulate(unit, action=None):
    d, u, v, r = unit
    a = int(u < (1, 4)[d]) if action is None else action
    m = int(v < delivery[a])
    y = int(r < (6, 1)[d] + 4*m)
    return a, m, y


log = [simulate(u) for u in units]
p = [F(sum(b == a for b, m, y in log), len(log)) for a in bits]
q = [[F(sum(b == a and c == m for b, c, y in log), p[a]*len(log))
      for m in bits] for a in bits]
for a in bits:
    print(f"A={a}  占比 {p[a]}  证据到达率 {q[a][1]}")
```

```text
A=0  占比 1/2  证据到达率 1/4
A=1  占比 1/2  证据到达率 3/4
```

::: v-pre
## 4. 先估证据的作用，再按动作混合

内层用自然动作分布，外层用指定动作下的证据分布。注意两层的下标。
:::

<p class="nb-label">In [4]</p>

```python
def success(a, m):
    sample = [y for b, c, y in log if (b, c) == (a, m)]
    return F(sum(sample), len(sample))


g = [sum(success(b, m)*p[b] for b in bits) for m in bits]
front = [sum(q[a][m]*g[m] for m in bits) for a in bits]
print("固定证据", *g)
print("前门结果", *front, "差", front[1]-front[0])
frames = []
for a, m in product(bits, repeat=2):
    partial = sum(q[a][j]*g[j] for j in range(m+1))
    frames.append(dict(cells=[["指定 A", str(a)], ["证据 M", str(m)],
                              ["外层权重", str(q[a][m])], ["累计正确率", str(partial)]],
                       caption=f"A={a} 时，M={m} 这一支贡献 {q[a][m]} × {g[m]}，累加到 {partial}。"))
```

```text
固定证据 7/20 3/4
前门结果 9/20 13/20 差 1/5
```

::: v-pre
## 5. 用生成器核验，并检查重叠

试着把第三格的 delivery 改为 (1, 2)，再从第三格开始重跑。最后一行模拟一个缺组的层。
:::

<p class="nb-label">In [5]</p>

```python
for a in bits:
    group = [y for b, m, y in log if b == a]
    exact = F(sum(simulate(u, a)[2] for u in units), len(units))
    print(f"A={a}  观察 {F(sum(group), len(group))}  干预 {exact}")
    assert front[a] == exact
for e in (F(1, 5), F(1, 100), F(0)):
    print(f"倾向 {e}  逆权重", 1/e if e else "无支持")
```

```text
A=0  观察 3/5  干预 9/20
A=1  观察 1/2  干预 13/20
倾向 1/5  逆权重 5
倾向 1/100  逆权重 100
倾向 0  逆权重 无支持
```

[返回《干预演算》](/math-for-llms/do-calculus) · [全书目录](/math-for-llms/)
