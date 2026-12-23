---
title: "强化学习（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/reinforcement-learning) · <a href="/math-for-llms/notebooks/reinforcement-learning.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/reinforcement-learning.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 强化学习

[返回中文讲义](/math-for-llms/reinforcement-learning) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
gamma = 0.9
v = [0.0, 0.0, 0.0]
chart = "把终点奖励逐步传回起点"
columns = ['迭代', '起点', '中间站', '终点前']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 把终点奖励逐步传回起点
:::

<p class="nb-label">In [2]</p>

```python
for k in range(4):
    record([k] + [f"{x:.2f}" for x in v],
           f"完成 {k} 轮同步更新。起点可以立即取 2，也可以走向中间站。")
    v = [max(2, gamma*v[1]), gamma*v[2], 3.0]
```

```text
0  0.00  0.00  0.00
1  2.00  0.00  3.00
2  2.00  2.70  3.00
3  2.43  2.70  3.00
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert v == [max(2, gamma**2*3), gamma*3, 3.0]
assert 0.8**2*3 < 2
print(f"折扣分界 {(2/3)**0.5:.4f}")
```

```text
折扣分界 0.8165
```

[返回《强化学习》](/math-for-llms/reinforcement-learning) · [全书目录](/math-for-llms/)
