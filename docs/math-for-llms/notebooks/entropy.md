---
title: "熵（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/entropy) · <a href="/math-for-llms/notebooks/entropy.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/entropy.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 熵

[返回中文讲义](/math-for-llms/entropy) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 先看一次，再看平均

甲乙概率不等，先猜哪一个出现时提供的信息更多。把 p 改成 0.5 后重新运行。
:::

<p class="nb-label">In [1]</p>

```python
from math import log2, isclose
from heapq import heapify, heappop, heappush

def entropy(probs):
    assert all(x >= 0 for x in probs) and isclose(sum(probs), 1)
    return -sum(x * log2(x) for x in probs if x > 0)

p = 0.6
marginal = [p, 1-p]
h = entropy(marginal)
for name, x in zip("甲乙", marginal):
    print(f"{name}：信息量 {-log2(x):.6f}，加权贡献 {-x*log2(x):.6f}")
print(f"单个词元的熵 {h:.6f} bit")
```

```text
甲：信息量 0.736966，加权贡献 0.442179
乙：信息量 1.321928，加权贡献 0.528771
单个词元的熵 0.970951 bit
```

::: v-pre
## 2. 看见前一个词元

转移矩阵保持边缘分布不变。把 stay 改成 p，看看上下文还值多少比特。
:::

<p class="nb-label">In [2]</p>

```python
stay = 0.8
back = p * (1-stay) / (1-p)
rows = [[stay, 1-stay], [back, 1-back]]
joint = [w*x for w, row in zip(marginal, rows) for x in row]
rate = sum(w*entropy(row) for w, row in zip(marginal, rows))
assert isclose(joint[0]+joint[2], p)
assert isclose(entropy(joint), h+rate)
print(f"甲后 {entropy(rows[0]):.6f}，乙后 {entropy(rows[1]):.6f}")
print(f"条件熵 {rate:.6f}，联合熵 {entropy(joint):.6f}")
```

```text
甲后 0.721928，乙后 0.881291
条件熵 0.785673，联合熵 1.756624
```

::: v-pre
## 3. 延长平稳序列

序列第一位没有上文。把总熵除以长度，观察第一位的影响怎样被摊薄。
:::

<p class="nb-label">In [3]</p>

```python
lengths = [1, 2, 4, 8, 16, 64]
frames = []
for n in lengths:
    total = h+(n-1)*rate
    frames.append(dict(cells=[["词元数", str(n)], ["总熵", f"{total:.4f}"],
                              ["平均每位", f"{total/n:.4f}"], ["熵率", f"{rate:.4f}"]],
                       caption=f"首位用边缘分布，接下来 {n-1} 位用转移概率。每位比熵率多 {total/n-rate:.5f} bit。"))
    print(f"{n:2d} 位：每位 {total/n:.6f} bit")
```

```text
 1 位：每位 0.970951 bit
 2 位：每位 0.878312 bit
 4 位：每位 0.831993 bit
 8 位：每位 0.808833 bit
16 位：每位 0.797253 bit
64 位：每位 0.788568 bit
```

::: v-pre
## 4. 合并最小的两个权重

把两位当成一个符号。每次合并都给两个子树的每个叶子增加一位。
:::

<p class="nb-label">In [4]</p>

```python
def huffman_cost(probs):
    heap = [x for x in probs if x > 0]
    heapify(heap)
    cost = 0
    while len(heap) > 1:
        merged = heappop(heap) + heappop(heap)
        cost += merged
        heappush(heap, merged)
    return cost

cost = huffman_cost(joint)
assert h+rate-1e-12 <= cost < h+rate+1
print(f"每对平均码长 {cost:.6f}，每位 {cost/2:.6f} bit")
```

```text
每对平均码长 1.760000，每位 0.880000 bit
```

::: v-pre
## 5. 同一个分布的三种摘要

同时算碰撞概率和最大概率。均匀分布下，这三个熵会重合。
:::

<p class="nb-label">In [5]</p>

```python
collision = -log2(sum(x*x for x in marginal))
minimum = -log2(max(marginal))
assert minimum <= collision+1e-12 and collision <= h+1e-12
print(f"最小熵 {minimum:.6f}，碰撞熵 {collision:.6f}，香农熵 {h:.6f}")
```

```text
最小熵 0.736966，碰撞熵 0.943416，香农熵 0.970951
```

[返回《熵》](/math-for-llms/entropy) · [全书目录](/math-for-llms/)
