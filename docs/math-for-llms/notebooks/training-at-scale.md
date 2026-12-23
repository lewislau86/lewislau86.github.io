---
title: "大规模训练（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/training-at-scale) · <a href="/math-for-llms/notebooks/training-at-scale.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/training-at-scale.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 大规模训练

[返回中文讲义](/math-for-llms/training-at-scale) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
import math
batch, micro = 64, 2
gradient_bytes = 2 * 1_000_000_000
chart = "固定全局批量，改变数据并行度"
columns = ['副本数', '累积次数', '每步序列', '每卡通信GB']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 固定全局批量，改变数据并行度
:::

<p class="nb-label">In [2]</p>

```python
for replicas in (1,2,4,8,16):
    accum, remainder = divmod(batch, micro*replicas)
    assert remainder == 0
    sent = 2*(replicas-1)/replicas * gradient_bytes
    record([replicas, accum, micro*replicas*accum, f"{sent/1e9:.2f}"],
           f"每个副本先累积 {accum} 次，只在更新前做一次环形全归约。")
```

```text
1  32  64  0.00
2  16  64  2.00
4  8  64  3.00
8  4  64  3.50
16  2  64  3.75
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert sent == 3_750_000_000
assert math.isclose(sent*replicas,2*(replicas-1)*gradient_bytes)
```

[返回《大规模训练》](/math-for-llms/training-at-scale) · [全书目录](/math-for-llms/)
