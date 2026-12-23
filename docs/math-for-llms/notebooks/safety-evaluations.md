---
title: "红队测试与安全评估（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/safety-evaluations) · <a href="/math-for-llms/notebooks/safety-evaluations.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/safety-evaluations.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 红队测试与安全评估

[返回中文讲义](/math-for-llms/safety-evaluations) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import log, expm1, ceil, log1p, isclose
alpha = 0.05
chart = "零次失败能排除多大的风险"
columns = ['独立样本', '失败数', '经验失败率', '单侧上限']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 零次失败能排除多大的风险
:::

<p class="nb-label">In [2]</p>

```python
def upper(n):
    return -expm1(log(alpha)/n)


for n in (10,30,100,299,1000):
    bound = upper(n)
    record([n,0,"0%",f"{bound:.3%}"],
           f"若失败概率等于上限，{n} 次独立测试恰好全通过的概率为 {alpha:.0%}。")
    assert isclose((1-bound)**n,alpha,rel_tol=1e-10)
```

```text
10  0  0%  25.887%
30  0  0%  9.503%
100  0  0%  2.951%
299  0  0%  0.997%
1000  0  0%  0.299%
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
limit = 0.01
needed = ceil(log(alpha)/log1p(-limit))
assert upper(needed) <= limit < upper(needed-1)
print("上限不超过 1% 所需的零失败样本数", needed)
```

```text
上限不超过 1% 所需的零失败样本数 299
```

[返回《红队测试与安全评估》](/math-for-llms/safety-evaluations) · [全书目录](/math-for-llms/)
