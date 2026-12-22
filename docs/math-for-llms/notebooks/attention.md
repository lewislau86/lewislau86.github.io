---
title: "注意力机制的数学原理（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/attention) · <a href="/math-for-llms/notebooks/attention.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/attention.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 注意力机制的数学原理

[返回中文讲义](/math-for-llms/attention) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 三个位置、一个头，每行只在可见位置上归一化

每行依次打印查询位置、三个权重和输出向量。先不算点积：第一个位置只能看到自己，它的输出应该等于哪个向量？
:::

<p class="nb-label">In [1]</p>

```python
# Python 3.10+，标准库。Q、K、V 是人为构造的投影结果，不来自训练。
from math import exp, isclose, log, sqrt

Q = [[1, 0], [1, 1], [0, 1]]
K = [[1, 0], [1, 1], [0, 3]]
V = [[2, 0], [0, 2], [8, 8]]


def dot(x, y):
    return sum(a*b for a, b in zip(x, y, strict=True))


def attend(q, keys, values, visible, temperature=1.0):
    if temperature <= 0 or not any(visible):
        raise ValueError('温度必须为正，每行至少有一个可见键')
    scores = [dot(q, k) / (sqrt(len(q)) * temperature) for k in keys]
    m = max(z for z, ok in zip(scores, visible, strict=True) if ok)
    u = [exp(z - m) if ok else 0.0 for z, ok in zip(scores, visible)]
    weights = [x / sum(u) for x in u]
    output = [dot(weights, col) for col in zip(*values, strict=True)]
    return weights, output


def fmt(xs):
    return '  '.join(f'{x:.4f}' for x in xs)


matrix = []
for i, q in enumerate(Q):
    mask = [j <= i for j in range(len(K))]
    a, y = attend(q, K, V, mask)
    assert isclose(sum(a), 1) and not any(a[i+1:])
    matrix.append(a)
    print(f'{i+1}   {fmt(a)}  →  {fmt(y)}')
```

```text
1   1.0000  0.0000  0.0000  →  2.0000  0.0000
2   0.3302  0.6698  0.0000  →  0.6605  1.3395
3   0.0879  0.1784  0.7337  →  6.0453  6.2262
```

::: v-pre
## 2. 只修改未来位置，验证前缀不变

第二个位置看不到第三个位置。用断言比较修改前后和直接截断前缀的结果，再把最后打印的无遮罩输出与上一格第二行对照。
:::

<p class="nb-label">In [2]</p>

```python
mask = [True, True, False]
expected = attend(Q[1], K, V, mask)
changed_k = K[:2] + [[100, 100]]
changed_v = V[:2] + [[-20, -20]]
assert attend(Q[1], changed_k, changed_v, mask) == expected
prefix_a, prefix_y = attend(Q[1], K[:2], V[:2], [True, True])
assert (prefix_a + [0.0], prefix_y) == expected
leak, wrong = attend(Q[1], K, V, [True] * 3)
print('无遮罩', fmt(leak), '→', fmt(wrong))
```

```text
无遮罩 0.1400  0.2840  0.5760 → 4.8879  5.1758
```

::: v-pre
## 3. 改变温度，记录第二行的分布、输出与熵

只改变温度，保留相同的查询和掩码。观察前两个权重的差距与熵怎样变化，第三个权重为什么始终是零？
:::

<p class="nb-label">In [3]</p>

```python
def entropy(weights):
    return -sum(x * log(x) for x in weights if x > 0)


frames = []
for t in (0.125, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 4.0):
    a, y = attend(Q[1], K, V, mask, t)
    frames.append(dict(t=t, weights=a, y=y, entropy=entropy(a)))
    print(f'温度 {t:5.3f}   {fmt(a)}   熵 {entropy(a):.4f}')
assert all(u['entropy'] < v['entropy'] for u, v in zip(frames, frames[1:]))
```

```text
温度 0.125   0.0035  0.9965  0.0000   熵 0.0232
温度 0.250   0.0558  0.9442  0.0000   熵 0.2153
温度 0.500   0.1956  0.8044  0.0000   熵 0.4942
温度 0.750   0.2803  0.7197  0.0000   熵 0.5933
温度 1.000   0.3302  0.6698  0.0000   熵 0.6343
温度 1.250   0.3622  0.6378  0.0000   熵 0.6547
温度 1.500   0.3843  0.6157  0.0000   熵 0.6661
温度 2.000   0.4125  0.5875  0.0000   熵 0.6778
温度 4.000   0.4559  0.5441  0.0000   熵 0.6893
```

::: v-pre
## 4. 分块计算 softmax：核对不同切块与一次性计算

最后一块出现了更大的分数时，之前的分子和分母都要换算到新的基准。试着将 factor 固定为 1，看看哪个块大小会先触发断言。
:::

<p class="nb-label">In [4]</p>

```python
def online(q, keys, values, block_size):
    m, den = -float('inf'), 0.0
    num = [0.0] * len(values[0])
    for i in range(0, len(keys), block_size):
        block = keys[i:i+block_size]
        scores = [dot(q, k) / sqrt(len(q)) for k in block]
        new_m = max(m, max(scores))
        factor = exp(m - new_m)
        u = [exp(z - new_m) for z in scores]
        den = factor * den + sum(u)
        cols = zip(*values[i:i+block_size], strict=True)
        num = [factor*x + dot(u, col) for x, col in zip(num, cols)]
        m = new_m
    return [x / den for x in num]


for size in (1, 2, 3):
    result = online(Q[2], K, V, size)
    target = attend(Q[2], K, V, [True] * 3)[1]
    assert all(isclose(x, y, abs_tol=1e-12) for x, y in zip(result, target))
    print('块大小', size, '→', fmt(result))
```

```text
块大小 1 → 6.0453  6.2262
块大小 2 → 6.0453  6.2262
块大小 3 → 6.0453  6.2262
```

::: v-pre
## 5. 练习：固定上下文，对比不同 KV 头数的缓存

按 K 和 V 两份缓存、32 层、批量 1、4,096 个位置、每头 128 维、每个元素 2 字节估算。把 KV 头数从 32 减到 8，缓存会缩小几倍？
:::

<p class="nb-label">In [5]</p>

```python
for heads in (32, 8, 1):
    size = 2 * 32 * 1 * 4096 * heads * 128 * 2
    print(f'{heads} 个 KV 头：{size // 2**20} MiB')
```

```text
32 个 KV 头：2048 MiB
8 个 KV 头：512 MiB
1 个 KV 头：64 MiB
```

[返回《注意力机制的数学原理》](/math-for-llms/attention) · [全书目录](/math-for-llms/)
