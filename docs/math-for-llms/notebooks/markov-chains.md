---
title: "马尔可夫链（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/markov-chains) · <a href="/math-for-llms/notebooks/markov-chains.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/markov-chains.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 马尔可夫链

[返回中文讲义](/math-for-llms/markov-chains) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 两种初始状态，共用一张转移表

行表示现在，列表示下一步。初始分布写成行向量，右乘转移矩阵。
:::

<p class="nb-label">In [1]</p>

```python
from fractions import Fraction as F

P = [[F(4, 5), F(1, 5)], [F(3, 10), F(7, 10)]]


def step(row):
    return tuple(sum(x*y for x, y in zip(row, col)) for col in zip(*P))


a, b = (1, 0), (0, 1)
assert all(sum(row) == 1 and min(row) >= 0 for row in P)
print(f"甲出发两步后为甲 {step(step(a))[0]}  乙出发两步后为甲 {step(step(b))[0]}")
```

```text
甲出发两步后为甲 7/10  乙出发两步后为甲 9/20
```

::: v-pre
## 2. 平稳分布与双向流量

用两条换向概率解平衡方程。核对一次转移以后整个分布是否保持不动。
:::

<p class="nb-label">In [2]</p>

```python
alpha, beta = P[0][1], P[1][0]
pi = (beta/(alpha+beta), alpha/(alpha+beta))
assert step(pi) == pi and pi[0]*alpha == pi[1]*beta
print(f"平稳分布 ({pi[0]}, {pi[1]})  每个方向的流量 {pi[0]*alpha}")
```

```text
平稳分布 (3/5, 2/5)  每个方向的流量 3/25
```

::: v-pre
## 3. 从两个端点向平稳分布靠近

总变差距离取两分布逐项差的绝对值之和的一半。检查误差每步的比例。
:::

<p class="nb-label">In [3]</p>

```python
def tv(x, y):
    return sum(abs(u-v) for u, v in zip(x, y))/2


decay = 1-alpha-beta
frames, rows = [], []
for t in range(8):
    worst = max(tv(a, pi), tv(b, pi))
    assert worst == max(pi)*abs(decay)**t
    rows.append((t, float(a[0]), float(b[0]), float(worst)))
    print(f"步 {t}  甲起点 {float(a[0]):.6f}  乙起点 {float(b[0]):.6f}  最远 {float(worst):.6f}")
    frames.append(dict(cells=[["步数", str(t)], ["甲起点", f"{float(a[0]):.5f}"],
                              ["乙起点", f"{float(b[0]):.5f}"], ["最远距离", f"{float(worst):.5f}"]],
                       caption=f"第 {t} 步，两种起点给出的甲概率相差 {float(abs(a[0]-b[0])):.6f}。"))
    a, b = step(a), step(b)
```

```text
步 0  甲起点 1.000000  乙起点 0.000000  最远 0.600000
步 1  甲起点 0.800000  乙起点 0.300000  最远 0.300000
步 2  甲起点 0.700000  乙起点 0.450000  最远 0.150000
步 3  甲起点 0.650000  乙起点 0.525000  最远 0.075000
步 4  甲起点 0.625000  乙起点 0.562500  最远 0.037500
步 5  甲起点 0.612500  乙起点 0.581250  最远 0.018750
步 6  甲起点 0.606250  乙起点 0.590625  最远 0.009375
步 7  甲起点 0.603125  乙起点 0.595313  最远 0.004687
```

::: v-pre
## 4. 看看有平稳分布却无法收敛的链

强制甲乙交替，分别从甲和均匀分布出发。两组的距离会怎样变化？
:::

<p class="nb-label">In [4]</p>

```python
row = (1, 0)
uniform = (F(1, 2), F(1, 2))
for t in range(4):
    print(f"步 {t}  甲概率 {row[0]}  到均匀分布的距离 {tv(row, uniform)}")
    row = row[::-1]
assert uniform == uniform[::-1]
```

```text
步 0  甲概率 1  到均匀分布的距离 1/2
步 1  甲概率 0  到均匀分布的距离 1/2
步 2  甲概率 1  到均匀分布的距离 1/2
步 3  甲概率 0  到均匀分布的距离 1/2
```

::: v-pre
## 5. 把乙设为终止状态

从甲出发，首次到乙就终止。比较前几步仍未结束的概率与平均等待步数。
:::

<p class="nb-label">In [5]</p>

```python
survival = [P[0][0]**t for t in range(5)]
print("仍未结束", *(f"{float(x):.4f}" for x in survival))
print(f"到乙平均等待 {1/alpha} 步")
assert sum(survival) == (1-P[0][0]**len(survival))/alpha
```

```text
仍未结束 1.0000 0.8000 0.6400 0.5120 0.4096
到乙平均等待 5 步
```

[返回《马尔可夫链》](/math-for-llms/markov-chains) · [全书目录](/math-for-llms/)
