---
title: "浮点运算（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/floating-point-arithmetic) · <a href="/math-for-llms/notebooks/floating-point-arithmetic.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/floating-point-arithmetic.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 浮点运算

[返回中文讲义](/math-for-llms/floating-point-arithmetic) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 读出半精度的三个字段

先猜 1 和 2 附近的刻度是否一样。只在明确调用 half 的地方舍入。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, fsum, isclose, log, log1p, sqrt
from struct import pack, unpack

def half(x):
    return unpack(">e", pack(">e", x))[0]


def fields(x):
    bits = f"{int.from_bytes(pack('>e', x), 'big'):016b}"
    return bits[0], bits[1:6], bits[6:]


for x in (1, 1+2**-11, 1+2**-10, 2, 2**-24):
    print(f"输入 {x:.10g}  编码 {' '.join(fields(x))}  读回 {half(x):.10g}")
assert half(1+2**-11) == 1 and half(1+3*2**-11) == 1+2**-9
```

```text
输入 1  编码 0 01111 0000000000  读回 1
输入 1.000488281  编码 0 01111 0000000000  读回 1
输入 1.000976562  编码 0 01111 0000000001  读回 1.000976562
输入 2  编码 0 10000 0000000000  读回 2
输入 5.960464478e-08  编码 0 00000 0000000001  读回 5.960464478e-08
```

::: v-pre
## 2. 每次加半个刻度

同一批输入，比较逐次舍入、补偿累加与最后才舍入。检查补偿项的符号。
:::

<p class="nb-label">In [2]</p>

```python
delta = 2**-11
plain = compensated = 1.0
carry = 0.0
rows, frames = [], []
for k in range(1, 17):
    plain = half(plain+delta)
    inc = half(delta-carry)
    new = half(compensated+inc)
    carry = half(half(new-compensated)-inc)
    compensated = new
    exact = 1+k*delta
    rows.append((k, plain, compensated, exact))
    assert compensated == half(exact)
    frames.append(dict(cells=[["加法次数", str(k)], ["逐次舍入", f"{plain:.7f}"],
                              ["补偿累加", f"{compensated:.7f}"], ["精确和", f"{exact:.7f}"]],
                       caption=f"第 {k} 次加法后，下一轮要减去的补偿项为 {carry:+.8f}。"))
    if k <= 4 or k == 16:
        print(f"步 {k:2}  普通 {plain:.7f}  补偿 {compensated:.7f}  精确 {exact:.7f}")
```

```text
步  1  普通 1.0000000  补偿 1.0000000  精确 1.0004883
步  2  普通 1.0000000  补偿 1.0009766  精确 1.0009766
步  3  普通 1.0000000  补偿 1.0019531  精确 1.0014648
步  4  普通 1.0000000  补偿 1.0019531  精确 1.0019531
步 16  普通 1.0000000  补偿 1.0078125  精确 1.0078125
```

::: v-pre
## 3. 两个接近的数相减

用同一个二进制可精确表示的输入。根号函数使用 Python 浮点精度。
:::

<p class="nb-label">In [3]</p>

```python
t = 2**-54
direct = sqrt(1+t)-1
rational = t/(sqrt(1+t)+1)
print(f"直接相减 {direct:.6g}  有理化 {rational:.6g}")
print(f"小量取对数 {log(1+t):.6g}  log1p {log1p(t):.6g}")
assert direct == 0 and rational == t/2
```

```text
直接相减 0  有理化 2.77556e-17
小量取对数 0  log1p 5.55112e-17
```

::: v-pre
## 4. 从分数直接算负对数概率

最大分数平移到零，先在平移后的坐标系算损失，避免对极小概率再取对数。
:::

<p class="nb-label">In [4]</p>

```python
def evaluate(scores, target):
    peak = max(scores)
    offsets = [v-peak for v in scores]
    weights = [exp(v) for v in offsets]
    total = fsum(weights)
    return [w/total for w in weights], log(total)-offsets[target]


for shift in (0, 1000):
    probs, loss = evaluate([shift, shift-1, shift-1000], 2)
    assert isclose(fsum(probs), 1)
    print(f"平移 {shift}  末项概率 {probs[-1]:g}  损失 {loss:.6f}")
```

```text
平移 0  末项概率 0  损失 1000.313262
平移 1000  末项概率 0  损失 1000.313262
```

::: v-pre
## 5. 梯度先放大，再写入半精度

只模拟一次存储。比较先舍入再放大与先放大再舍入，最后在较高精度恢复。
:::

<p class="nb-label">In [5]</p>

```python
g = 2**-26
for scale in (1, 4, 1024):
    stored = half(g*scale)
    print(f"倍率 {scale:4}  写入 {stored:.7g}  恢复 {stored/scale:.7g}")
assert half(g) == 0 and half(g*1024)/1024 == g
```

```text
倍率    1  写入 0  恢复 0
倍率    4  写入 5.960464e-08  恢复 1.490116e-08
倍率 1024  写入 1.525879e-05  恢复 1.490116e-08
```

[返回《浮点运算》](/math-for-llms/floating-point-arithmetic) · [全书目录](/math-for-llms/)
