---
title: "对抗博弈论（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/adversarial-game-theory) · <a href="/math-for-llms/notebooks/adversarial-game-theory.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/adversarial-game-theory.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 对抗博弈论

[返回中文讲义](/math-for-llms/adversarial-game-theory) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from fractions import Fraction as F
# 假定只有一种差错，复核正确类别就能将损失降至零。
cost_a, cost_b = 4, 2
frequency_a = F(4,5)
chart = "同一份复核预算下的平均与最坏损失"
columns = ['复核A概率', 'A类损失', 'B类损失', '最坏损失']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 同一份复核预算下的平均与最坏损失
:::

<p class="nb-label">In [2]</p>

```python
worst, average = {}, {}
for p in (F(0),F(1,3),F(1,2),F(2,3),F(5,6),F(1)):
    a, b = cost_a*(1-p), cost_b*p
    worst[p] = max(a,b)
    average[p] = frequency_a*a + (1-frequency_a)*b
    record([p,a,b,worst[p]],
           f"按固定频率加权的平均损失为 {average[p]}，较坏情形的期望损失为 {worst[p]}。")
```

```text
0  4  0  4
1/3  8/3  2/3  8/3
1/2  2  1  2
2/3  4/3  4/3  4/3
5/6  2/3  5/3  5/3
1  0  2  2
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
p_star = F(cost_a,cost_a+cost_b)
assert min(worst,key=worst.get) == p_star
assert min(average,key=average.get) == 1
assert worst[p_star] == F(4,3)
print("平均目标最优", min(average.values()), "稳健方案的平均损失", average[p_star])
```

```text
平均目标最优 2/5 稳健方案的平均损失 4/3
```

[返回《对抗博弈论》](/math-for-llms/adversarial-game-theory) · [全书目录](/math-for-llms/)
