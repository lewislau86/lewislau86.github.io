---
title: "数据混合比例优化（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/data-mixtures) · <a href="/math-for-llms/notebooks/data-mixtures.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/data-mixtures.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 数据混合比例优化

[返回中文讲义](/math-for-llms/data-mixtures) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 库存比例与温度平滑

手册、问答和公告的库存单位是词元。温度越高，三个来源的比例越接近。
:::

<p class="nb-label">In [1]</p>

```python
from math import log, exp, isclose

stock = [900, 400, 100]
budget = 600


def normalize(v):
    return [t/sum(v) for t in v]


for temp in (1, 2):
    w = normalize([n**(1/temp) for n in stock])
    print(f"温度 {temp}", [round(t, 4) for t in w])
```

```text
温度 1 [0.6429, 0.2857, 0.0714]
温度 2 [0.5, 0.3333, 0.1667]
```

::: v-pre
## 2. 用三个词类做确定性代理实验

三列依次为时间、票务、地点。训练与验证计数是两组独立指定的合成输入。
:::

<p class="nb-label">In [2]</p>

```python
train = [[8, 1, 1], [1, 7, 2], [1, 1, 8]]
valid = [[15, 3, 2], [3, 13, 4], [2, 4, 14]]
target = [.4, .4, .2]


def proxy(w):
    probs = [(1 + budget*sum(a*p for a, p in zip(w, column))/10)/(budget+3)
             for column in zip(*train)]
    assert isclose(sum(probs), 1)
    return [-sum(c*log(p) for c, p in zip(row, probs))/sum(row) for row in valid]


def risk(w, goal):
    return sum(a*b for a, b in zip(goal, proxy(w)))


for name, weights in [("库存", normalize(stock)), ("均匀", [1/3]*3), ("手选", [.5, .3, .2])]:
    print(name, f"验证损失 {risk(weights,target):.5f}")
```

```text
库存 验证损失 1.14378
均匀 验证损失 1.11168
手选 验证损失 1.10197
```

::: v-pre
## 3. 在带约束的单纯形上搜索

每个域占比至少一成。公告域最多允许两次等效遍历。
:::

<p class="nb-label">In [3]</p>

```python
grid = [(i/10, j/10, (10-i-j)/10) for i in range(1, 9) for j in range(1, 10-i)
        if (10-i-j)*budget <= 20*stock[2]]
best = min(grid, key=lambda w: risk(w, target))
print("可行配比", len(grid), "最优", best, f"验证损失 {risk(best,target):.5f}")
print("各域损失", [round(a, 5) for a in proxy(best)])
```

```text
可行配比 21 最优 (0.4, 0.4, 0.2) 验证损失 1.08705
各域损失 [1.01518, 1.10092, 1.20301]
```

::: v-pre
## 4. 保持同一个候选集，只改目标人群

逐渐增加公告权重，其余两个域均分剩余权重。观察约束何时生效。
:::

<p class="nb-label">In [4]</p>

```python
frames, path = [], []
for i in range(1, 7):
    t = i/10
    goal = [(1-t)/2, (1-t)/2, t]
    winner = min(grid, key=lambda w: risk(w, goal))
    path.append((t, winner))
    print(f"公告目标 {t:.0%}  最优 {winner}  公告遍历 {winner[2]*budget/stock[2]:.1f}")
    frames.append(dict(cells=[["公告目标", f"{t:.0%}"], ["手册", f"{winner[0]:.0%}"],
                              ["问答", f"{winner[1]:.0%}"], ["公告", f"{winner[2]:.0%}"]],
                       caption=f"公告目标权重为 {t:.0%} 时，所选训练配比给公告分配 {round(winner[2]*budget)} 个词元。"))
```

```text
公告目标 10%  最优 (0.4, 0.5, 0.1)  公告遍历 0.6
公告目标 20%  最优 (0.4, 0.4, 0.2)  公告遍历 1.2
公告目标 30%  最优 (0.3, 0.4, 0.3)  公告遍历 1.8
公告目标 40%  最优 (0.3, 0.4, 0.3)  公告遍历 1.8
公告目标 50%  最优 (0.3, 0.4, 0.3)  公告遍历 1.8
公告目标 60%  最优 (0.3, 0.4, 0.3)  公告遍历 1.8
```

::: v-pre
## 5. 对比按原损失和按超额损失选择困难域

只做一次指数重加权示意，参考分数是给定的合成输入。
:::

<p class="nb-label">In [5]</p>

```python
losses = proxy(best)
reference = [1.00, .75, 1.25]
excess = [a-b for a, b in zip(losses, reference)]
for name, v in [("原损失", losses), ("超额", excess)]:
    next_w = normalize([exp(a) for a in v])
    print(name, "更新后", [round(a, 4) for a in next_w])
```

```text
原损失 更新后 [0.3034, 0.3305, 0.3661]
超额 更新后 [0.2995, 0.419, 0.2815]
```

[返回《数据混合比例优化》](/math-for-llms/data-mixtures) · [全书目录](/math-for-llms/)
