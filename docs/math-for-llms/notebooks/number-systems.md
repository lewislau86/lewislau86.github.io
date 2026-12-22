---
title: "数系与数值表示（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/number-systems) · <a href="/math-for-llms/notebooks/number-systems.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/number-systems.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 数系与数值表示

[返回中文讲义](/math-for-llms/number-systems) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 读出 −13.625 的 FP32 位模式

先把 0.625 写成二进制小数，再拼上 13 的整数部分。把输入改成正的 13.625，预测哪一位会翻转。
:::

<p class="nb-label">In [1]</p>

```python
# Python 3.10+，标准库。所有数值实验只针对下列有限输入。
import math
import random
import struct

x = -13.625
word = struct.unpack('>I', struct.pack('>f', x))[0]
bits = f'{word:032b}'
s, e, f = bits[0], bits[1:9], bits[9:]
decoded = (-1)**int(s) * (1 + int(f, 2) / 2**23) * 2**(int(e, 2) - 127)
assert decoded == x
print(s, e, f, hex(word), decoded)
```

```text
1 10000010 10110100000000000000000 0xc15a0000 -13.625
```

::: v-pre
## 2. 在 1 的右边加上不同的增量，比较相邻刻度

每行的两列分别是加 1 次和加 1,000 次的结果。如果第一次舍入就回到了 1，后面 999 次还能改变结果吗？
:::

<p class="nb-label">In [2]</p>

```python
def fp32(x):
    return struct.unpack('>f', struct.pack('>f', x))[0]


def fp16(x):
    return struct.unpack('>e', struct.pack('>e', x))[0]


def bf16(x):
    # 对本实验的有限 FP32 位串，丢弃低 16 位；中点向偶数舍入。
    word = struct.unpack('>I', struct.pack('>f', x))[0]
    rounded = (word + 0x7fff + ((word >> 16) & 1)) & 0xffff0000
    return struct.unpack('>f', struct.pack('>I', rounded))[0]


def accumulate(cast, n):
    total, step = cast(1), cast(0.001)
    for _ in range(n):
        total = cast(total + step)
    return total


formats = {'BF16': bf16, 'FP16': fp16, 'FP32': fp32}
for name, cast in formats.items():
    print(name, *(f'{accumulate(cast, n):.9f}' for n in (1, 1000)))
assert bf16(1 + 2**-8) == 1
assert bf16(1 + 3 * 2**-9) == 1 + 2**-7
assert accumulate(bf16, 1000) == 1
frames = [{'step': n, 'exact': 1 + n / 1000,
           'values': {name: accumulate(fn, n) for name, fn in formats.items()}}
          for n in (0, 1, 2, 5, 10, 50, 100, 250, 500, 750, 1000)]
```

```text
BF16 1.000000000 1.000000000
FP16 1.000976562 1.976562500
FP32 1.001000047 2.000046730
```

::: v-pre
## 3. 对称 INT8 量化：比较反量化结果与输入

把第一个权重从 −1.2 改成 −12，其他权重不动。观察刻度和最大绝对误差，解释为什么一个离群值能影响整组数。
:::

<p class="nb-label">In [3]</p>

```python
w = [-1.2, 0.3, -0.7, 0.9, 0.0, -0.1, 0.5, -0.4]
scale = max(map(abs, w)) / 127
codes = [round(x / scale) for x in w]
err = [x - q * scale for x, q in zip(w, codes)]
sqnr = 10 * math.log10(sum(x*x for x in w) / sum(x*x for x in err))
print(codes)
print(f'scale={scale:.7f}  max_error={max(map(abs, err)):.7f}  SQNR={sqnr:.2f} dB')
assert max(map(abs, err)) <= scale / 2
```

```text
[-127, 32, -74, 95, 0, -11, 53, -42]
scale=0.0094488  max_error=0.0039370  SQNR=49.34 dB
```

::: v-pre
## 4. 稳定的 softmax：先减最大值，再求指数

给所有分数同时加上 1,000 再运行。比较两次权重，想一想减去最大值为什么不改变概率之比。
:::

<p class="nb-label">In [4]</p>

```python
scores = [88.5, 88.7, 88.3, 88.6]
weights = [math.exp(z - max(scores)) for z in scores]
print('softmax', [round(a / sum(weights), 5) for a in weights])
```

```text
softmax [0.24124, 0.29465, 0.19751, 0.26661]
```

::: v-pre
## 5. 练习：固定刻度下的随机舍入（不是完整 BF16 模拟）

每次更新要么前进一格，要么原地不动。试着换一个随机种子，区分一次实验的累计更新量和它的期望。
:::

<p class="nb-label">In [5]</p>

```python
rng = random.Random(42)
gap, delta, n = 2**-7, 0.001, 10000
count = sum(rng.random() < delta / gap for _ in range(n))
print('随机舍入', count * gap, '期望', n * delta, '就近舍入', n * round(delta / gap) * gap)
```

```text
随机舍入 10.046875 期望 10.0 就近舍入 0.0
```

[返回《数系与数值表示》](/math-for-llms/number-systems) · [全书目录](/math-for-llms/)
