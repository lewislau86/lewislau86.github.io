---
title: "语言模型的概率基础（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/language-model-probability) · <a href="/math-for-llms/notebooks/language-model-probability.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/language-model-probability.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 语言模型的概率基础

[返回中文讲义](/math-for-llms/language-model-probability) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import log2, prod, isclose
targets = [0.5, 0.25, 0.5, 0.125]
chart = "把目标概率换算成每词元成本"
columns = ['步数', '目标概率', '累计比特', '困惑度']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 把目标概率换算成每词元成本
:::

<p class="nb-label">In [2]</p>

```python
bits = 0
for t,p in enumerate(targets,1):
    bits -= log2(p)
    ppl = 2**(bits/t)
    record([t,p,f"{bits:.2f}",f"{ppl:.3f}"],
           f"第 {t} 个目标多花 {-log2(p):g} bit。平均成本为 {bits/t:.3f} bit。")
```

```text
1  0.5  1.00  2.000
2  0.25  3.00  2.828
3  0.5  4.00  2.520
4  0.125  7.00  3.364
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert isclose(2**(-bits),prod(targets))
assert isclose(ppl,prod(targets)**(-1/len(targets)))
print(f"联合概率 {prod(targets):.7f}")
```

```text
联合概率 0.0078125
```

[返回《语言模型的概率基础》](/math-for-llms/language-model-probability) · [全书目录](/math-for-llms/)
