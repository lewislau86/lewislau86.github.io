---
title: "纳什均衡（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/nash-equilibria) · <a href="/math-for-llms/notebooks/nash-equilibria.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/nash-equilibria.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 纳什均衡

[返回中文讲义](/math-for-llms/nash-equilibria) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from itertools import product
from fractions import Fraction

# A 和 B 分别代表核对日期、核对来源，两位助手的收益表互为转置。
pay = {("A", "A"): 1, ("A", "B"): 4, ("B", "A"): 3, ("B", "B"): 0}
chart = "固定对方的选择，检查单方改选收益"
columns = ["分工", "甲的收益", "乙的收益", "最大改进"]
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 固定对方的选择，检查单方改选收益
:::

<p class="nb-label">In [2]</p>

```python
equilibria = []
for a, b in product("AB", repeat=2):
    first, second = pay[a, b], pay[b, a]
    gain_a = max(pay[x, b] for x in "AB") - first
    gain_b = max(pay[x, a] for x in "AB") - second
    gap = max(gain_a, gain_b)
    if gap == 0:
        equilibria.append(a + b)
    record(
        [a + b, first, second, gap],
        f"只有甲能改时最多多得 {gain_a} 分，只有乙能改时最多多得 {gain_b} 分。",
    )
```

```text
AA  1  1  2
AB  4  3  0
BA  3  4  0
BB  0  0  4
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert equilibria == ["AB", "BA"]
q = Fraction(2, 3)
u_a = q * pay["A", "A"] + (1 - q) * pay["A", "B"]
u_b = q * pay["B", "A"] + (1 - q) * pay["B", "B"]
assert u_a == u_b == 2
print("混合均衡中选择 A 的概率", q, "单人期望收益", u_a)
```

```text
混合均衡中选择 A 的概率 2/3 单人期望收益 2
```

::: v-pre
## 4. 改变双方混合策略，比较各自的最佳回应

概率取 0 到 1，每步 0.05；收益由同一张收益表计算。
:::

<p class="nb-label">In [4]</p>

```python
probs = [t / 20 for t in range(21)]
lens = dict(
    title="改变双方策略概率，找单方改选的收益",
    figure="nash-equilibria",
    controls=[
        dict(label="甲选 A 的概率", values=probs, initial=0.5),
        dict(label="乙选 A 的概率", values=probs, initial=0.5),
    ],
    scenarios=[],
)
for p in probs:
    for q in probs:
        aA = q * pay["A", "A"] + (1 - q) * pay["A", "B"]
        aB = q * pay["B", "A"] + (1 - q) * pay["B", "B"]
        bA = p * pay["A", "A"] + (1 - p) * pay["A", "B"]
        bB = p * pay["B", "A"] + (1 - p) * pay["B", "B"]
        lines_lens = []
        labels_lens = []
        for idx, (name, value) in enumerate(
            zip(["甲选 A", "甲选 B", "乙选 A", "乙选 B"], [aA, aB, bA, bB])
        ):
            y = 92 + 62 * idx
            lines_lens.append(
                dict(
                    points=[[160, y], [160 + 90 * value, y]],
                    color="blue" if idx < 2 else "teal",
                    width=17,
                )
            )
            labels_lens.append(dict(point=[75, y], text=name))
        gain_a = max(aA, aB) - (p * aA + (1 - p) * aB)
        gain_b = max(bA, bB) - (q * bA + (1 - q) * bB)
        lens["scenarios"].append(
            dict(
                params=[p, q],
                frames=[
                    dict(
                        lines=lines_lens,
                        labels=labels_lens,
                        metrics=[
                            ["甲的 A / B 收益", f"{aA:.2f} / {aB:.2f}"],
                            ["乙的 A / B 收益", f"{bA:.2f} / {bB:.2f}"],
                            ["甲最大单方改进", f"{gain_a:.2f}"],
                            ["乙最大单方改进", f"{gain_b:.2f}"],
                        ],
                        caption="横条使用同一收益尺度。纯策略均衡在 (1, 0) 和 (0, 1)；精确混合均衡为 (2/3, 2/3)，不在当前 0.05 网格上。",
                    )
                ],
            )
        )
```

[返回《纳什均衡》](/math-for-llms/nash-equilibria) · [全书目录](/math-for-llms/)
