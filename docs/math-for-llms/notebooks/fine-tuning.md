---
title: "微调原理（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/fine-tuning) · <a href="/math-for-llms/notebooks/fine-tuning.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/fine-tuning.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 微调原理

[返回中文讲义](/math-for-llms/fine-tuning) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
d_in, d_out = 512, 768
dense = d_in * d_out
chart = "固定输入，逐步增加适配器秩"
columns = ["秩", "可训练参数", "稠密参数", "占比"]
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 固定输入，逐步增加适配器秩
:::

<p class="nb-label">In [2]</p>

```python
for rank in (1, 4, 8, 16, 32):
    trainable = rank * (d_in + d_out)
    record(
        [rank, trainable, dense, f"{trainable/dense:.2%}"],
        f"先把 {d_in} 维压到 {rank} 维，再映射到 {d_out} 维。",
    )
```

```text
1  1280  393216  0.33%
4  5120  393216  1.30%
8  10240  393216  2.60%
16  20480  393216  5.21%
32  40960  393216  10.42%
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
def mv(matrix, vector):
    return [sum(a * b for a, b in zip(row, vector)) for row in matrix]


x, a, b = [2, 1], [[1, -1]], [[3], [2]]
delta = [[row[0] * v for v in a[0]] for row in b]
assert mv(b, mv(a, x)) == mv(delta, x) == [3, 2]
print("低秩增量", mv(delta, x))
```

```text
低秩增量 [3, 2]
```

::: v-pre
## 4. 同一输入输出维数下，改变 LoRA 的秩

柱长只比较可训练参数量，不表示真实训练速度或精度。
:::

<p class="nb-label">In [4]</p>

```python
ranks_lens = [1, 4, 8, 16, 32]
lens = dict(
    title="改变秩，核对低秩分支形状与参数量",
    figure="fine-tuning",
    controls=[dict(label="秩", values=ranks_lens, initial=8)],
    scenarios=[],
)
for r in ranks_lens:
    n = r * (d_in + d_out)
    lens["scenarios"].append(
        dict(
            params=[r],
            frames=[
                dict(
                    lines=[
                        dict(points=[[85, 180], [500, 180]], color="grid"),
                        dict(
                            points=[
                                [85, 180],
                                [
                                    85 + 415 * n / (max(ranks_lens) * (d_in + d_out)),
                                    180,
                                ],
                            ],
                            color="teal",
                            width=24,
                        ),
                    ],
                    labels=[dict(point=[300, 100], text=f"{d_in} → {r} → {d_out}")],
                    metrics=[
                        ["A 的形状", f"{r} × {d_in}"],
                        ["B 的形状", f"{d_out} × {r}"],
                        ["可训练参数", f"{n:,}"],
                        ["占稠密矩阵", f"{n/dense:.2%}"],
                    ],
                    caption="横条以本组最大秩 32 的参数量为满格。增大秩会增加可训练参数，不直接给出质量保证。",
                )
            ],
        )
    )
```

[返回《微调原理》](/math-for-llms/fine-tuning) · [全书目录](/math-for-llms/)
