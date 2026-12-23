---
title: "人工参与与监控（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/human-review-and-monitoring) · <a href="/math-for-llms/notebooks/human-review-and-monitoring.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/human-review-and-monitoring.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 人工参与与监控

[返回中文讲义](/math-for-llms/human-review-and-monitoring) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import isclose
# 仅用于演示抽样组成的作用。每层观察到的错误比例保持不变。
high_total, normal_total = 100, 900
chart = "把分层抽检结果还原到全量"
columns = ['高风险抽检', '常规抽检', '直接合并', '分层加权']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 把分层抽检结果还原到全量
:::

<p class="nb-label">In [2]</p>

```python
def weighted(high, normal):
    return (high_total*high + normal_total*normal)/(high_total+normal_total)


for high_n in (5,10,25,50,100):
    normal_n = 100
    high_errors, normal_errors = high_n//5, 2
    pooled = (high_errors+normal_errors)/(high_n+normal_n)
    estimate = weighted(high_errors/high_n,normal_errors/normal_n)
    record([high_n,normal_n,f"{pooled:.2%}",f"{estimate:.2%}"],
           f"高风险样本发现 {high_errors} 个错误，常规样本发现 {normal_errors} 个。")
    assert isclose(estimate,0.038)
```

```text
5  100  2.86%  3.80%
10  100  3.64%  3.80%
25  100  5.60%  3.80%
50  100  8.00%  3.80%
100  100  11.00%  3.80%
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert isclose(pooled,0.11)
assert isclose(estimate*(high_total+normal_total), 20+18)
print(f"估计错误总数 {estimate*(high_total+normal_total):.0f}")
```

```text
估计错误总数 38
```

[返回《人工参与与监控》](/math-for-llms/human-review-and-monitoring) · [全书目录](/math-for-llms/)
