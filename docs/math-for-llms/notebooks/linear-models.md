---
title: "线性模型（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/linear-models) · <a href="/math-for-llms/notebooks/linear-models.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/linear-models.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 线性模型

[返回中文讲义](/math-for-llms/linear-models) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
x, y = [-1, 0, 1], [1, 2, 6]
bias = sum(y) / len(y)
xy = sum(a*(b-bias) for a,b in zip(x,y))
xx = sum(a*a for a in x)
chart = "同一批观测下的岭回归"
columns = ['惩罚系数', '斜率', '训练均方误差', '新点预测']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 同一批观测下的岭回归
:::

<p class="nb-label">In [2]</p>

```python
errors = []
for penalty in (0, 1, 3, 8):
    w = xy / (xx + penalty)
    mse = sum((w*a+bias-b)**2 for a,b in zip(x,y)) / len(y)
    errors.append(mse)
    record([penalty, f"{w:.3f}", f"{mse:.3f}", f"{bias+2*w:.3f}"],
           f"截距固定在均值 {bias:g}，把斜率代回三个训练点，再外推到 x=2。")
```

```text
0  2.500  0.500  8.000
1  1.667  0.963  6.333
3  1.000  2.000  5.000
8  0.500  3.167  4.000
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert errors == sorted(errors)
assert abs(errors[0] - 0.5) < 1e-12
assert sum(a*(a*xy/xx+bias-b) for a,b in zip(x,y)) == 0
```

[返回《线性模型》](/math-for-llms/linear-models) · [全书目录](/math-for-llms/)
