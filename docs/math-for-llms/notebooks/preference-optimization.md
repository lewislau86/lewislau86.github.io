---
title: "偏好优化、RLHF 与 DPO（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/preference-optimization) · <a href="/math-for-llms/notebooks/preference-optimization.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/preference-optimization.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 偏好优化、RLHF 与 DPO

[返回中文讲义](/math-for-llms/preference-optimization) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import log, exp, log1p, isclose
reference_odds = 2
beta = 0.5
chart = "固定偏好对，改变策略的相对几率"
columns = ['策略几率', '相对倍数', '偏好概率', 'DPO损失']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 固定偏好对，改变策略的相对几率
:::

<p class="nb-label">In [2]</p>

```python
def softplus(x):
    return max(x,0) + log1p(exp(-abs(x)))


for odds in (0.5,1,2,4,8):
    ratio = odds/reference_odds
    margin = beta*log(ratio)
    loss = softplus(-margin)
    preference = exp(-loss)
    record([odds,ratio,f"{preference:.3f}",f"{loss:.3f}"],
           f"相对参考策略，胜答与负答的概率比变成原来的 {ratio:g} 倍。")
    assert isclose(softplus(-margin)-softplus(margin), -margin, abs_tol=1e-12)
```

```text
0.5  0.25  0.333  1.099
1  0.5  0.414  0.881
2  1.0  0.500  0.693
4  2.0  0.586  0.535
8  4.0  0.667  0.405
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert softplus(0) == log(2)
assert isclose(preference,2/3)
print(f"标签对调后的末轮损失 {softplus(margin):.3f}")
```

```text
标签对调后的末轮损失 1.099
```

[返回《偏好优化、RLHF 与 DPO》](/math-for-llms/preference-optimization) · [全书目录](/math-for-llms/)
