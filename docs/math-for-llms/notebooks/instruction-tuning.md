---
title: "指令微调与监督微调（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/instruction-tuning) · <a href="/math-for-llms/notebooks/instruction-tuning.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/instruction-tuning.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 指令微调与监督微调

[返回中文讲义](/math-for-llms/instruction-tuning) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import log2, isclose
# 每项依次为目标词元的条件概率和标签掩码，掩码中的零表示提示或填充。
examples = [
    ([0.25, 0.5, 0.5, 0.5], [0, 0, 1, 0]),
    ([0.25, 0.25, 0.25, 0.25], [0, 1, 1, 1]),
    ([0.125, 0.5, 0.5, 0.5], [0, 1, 1, 0]),
]
chart = "同一批问答的两种损失权重"
columns = ['样本数', '有效词元', '词元均值', '样本均值']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 同一批问答的两种损失权重
:::

<p class="nb-label">In [2]</p>

```python
def supervised_bits(probs, mask):
    assert len(probs) == len(mask)
    return [-log2(p) for p, keep in zip(probs, mask) if keep]


costs, means = [], []
for i, (probs, mask) in enumerate(examples, 1):
    bits = supervised_bits(probs, mask)
    if not bits:
        raise ValueError("回答被截断，没有监督目标")
    costs.extend(bits)
    means.append(sum(bits)/len(bits))
    record([i,len(costs),f"{sum(costs)/len(costs):.3f}",f"{sum(means)/len(means):.3f}"],
           f"新增回答含 {len(bits)} 个有效目标，共花 {sum(bits):g} bit。")
```

```text
1  1  1.000  1.000
2  4  1.750  1.500
3  6  1.500  1.333
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert costs == [1,2,2,2,1,1]
assert isclose(sum(means)/len(means), 4/3)
assert supervised_bits([0.01,0.5], [0,1]) == [1]
print("总比特", sum(costs))
```

```text
总比特 9.0
```

[返回《指令微调与监督微调》](/math-for-llms/instruction-tuning) · [全书目录](/math-for-llms/)
