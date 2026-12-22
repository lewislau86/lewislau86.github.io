---
title: "交叉熵（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/cross-entropy) · <a href="/math-for-llms/notebooks/cross-entropy.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/cross-entropy.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 交叉熵

[返回中文讲义](/math-for-llms/cross-entropy) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 同一张码表，两种样本来源

预测始终给甲 0.8。分别用真实分布与二十次抽样的频率给损失加权。
:::

<p class="nb-label">In [1]</p>

```python
from math import log, exp, log1p, isclose

def ce(target, pred):
    assert len(target) == len(pred)
    for dist in (target, pred):
        assert min(dist) >= 0 and isclose(sum(dist), 1)
    if any(a and not b for a, b in zip(target, pred)):
        return float("inf")
    return -sum(a*log(b) for a, b in zip(target, pred) if a)

truth, model = [0.6, 0.4], [0.8, 0.2]
sample = [16/20, 4/20]
h, risk = ce(truth, truth), ce(truth, model)
print(f"熵 {h:.6f}，总体交叉熵 {risk:.6f}，差 {risk-h:.6f} nat")
print(f"样本交叉熵 {ce(sample, model):.6f} nat")
```

```text
熵 0.673012，总体交叉熵 0.777661，差 0.104650 nat
样本交叉熵 0.500402 nat
```

::: v-pre
## 2. 从极端分数直接算损失

不要先把小概率舍入成零。把两个分数同时加上常数，损失应当保持不变。
:::

<p class="nb-label">In [2]</p>

```python
def log_probs(z):
    peak = max(z)
    shifted = [x-peak for x in z]
    normalizer = log(sum(exp(x) for x in shifted))
    return [x-normalizer for x in shifted]

def loss(z, y):
    return -sum(a*b for a, b in zip(y, log_probs(z)))

def bce(t, y):
    return max(t, 0)-y*t+log1p(exp(-abs(t)))

extreme = loss([1000.0, -1000.0], [0, 1])
assert extreme == bce(2000, 0)
print(f"真实类别落在低分端：损失 {extreme:.1f} nat")
```

```text
真实类别落在低分端：损失 2000.0 nat
```

::: v-pre
## 3. 用中心差分检查软标签梯度

第一类是正确答案。把平滑比例从 0 改到 0.2，观察梯度如何改变。
:::

<p class="nb-label">In [3]</p>

```python
z = [log(x) for x in model]
eps = 0.2
target = [1-eps/2, eps/2]
delta = 1e-5
grad = [exp(x)-a for x, a in zip(log_probs(z), target)]
for i in range(2):
    def shifted(h):
        return loss([x+(h if j == i else 0) for j, x in enumerate(z)], target)
    assert isclose((shifted(delta)-shifted(-delta))/(2*delta), grad[i], abs_tol=1e-9)
print(f"平滑目标 {target}，梯度 ({grad[0]:+.4f}, {grad[1]:+.4f})")
```

```text
平滑目标 [0.9, 0.1]，梯度 (-0.1000, +0.1000)
```

::: v-pre
## 4. 只给有效目标计分

两条序列各占三列。计算时跳过填充，保留第二条里唯一的有效目标。
:::

<p class="nb-label">In [4]</p>

```python
batch = [["甲", "甲", "乙"], ["乙", None, None]]
frames, totals, counts, slots = [], [], [], []
running = 0.0
valid = 0
for i, row in enumerate(batch, 1):
    subtotal, count = 0.0, 0
    for j, token in enumerate(row, 1):
        value = None
        if token is not None:
            value = -log(model["甲乙".index(token)])
            subtotal += value
            count += 1
            valid += 1
            running += value
        slots.append(value)
        frames.append(dict(cells=[["目标", token or "填充"], ["有效数", str(valid)],
                                  ["总损失", f"{running:.4f}"], ["平均 / nat", f"{running/valid:.4f}"]],
                           caption=f"第 {i} 条第 {j} 列，" + ("分子和分母都不变。" if value is None else f"增加 {value:.4f} nat，计数加一。")))
    totals.append(subtotal)
    counts.append(count)
mean = sum(totals)/sum(counts)
print(f"总损失 {running:.6f}，有效数 {valid}，均值 {mean:.6f} nat")
```

```text
总损失 3.665163，有效数 4，均值 0.916291 nat
```

::: v-pre
## 5. 三种平均，三个答案

先猜哪种写法给短序列更大的权重，再把按词元平均的损失转为困惑度。
:::

<p class="nb-label">In [5]</p>

```python
row_mean = sum(t/n for t, n in zip(totals, counts))/len(batch)
padded = running/len(slots)
ppl = exp(mean)
assert isclose(ppl, 2**(mean/log(2)))
print(f"按行平均 {row_mean:.6f}，除以总格数 {padded:.6f}")
print(f"按有效词元计算的困惑度 {ppl:.6f}")
```

```text
按行平均 1.147340，除以总格数 0.610860
按有效词元计算的困惑度 2.500000
```

[返回《交叉熵》](/math-for-llms/cross-entropy) · [全书目录](/math-for-llms/)
