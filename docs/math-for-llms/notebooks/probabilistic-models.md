---
title: "概率模型（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/probabilistic-models) · <a href="/math-for-llms/notebooks/probabilistic-models.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/probabilistic-models.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 概率模型

[返回中文讲义](/math-for-llms/probabilistic-models) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
hit_a, hit_b = 0.8, 0.2
chart = "观测到一次命中后更新来源概率"
columns = ['来源先验', '来源贡献', '证据概率', '来源后验']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 观测到一次命中后更新来源概率
:::

<p class="nb-label">In [2]</p>

```python
posteriors = []
for prior in (0.1, 0.2, 0.5, 0.8):
    joint = prior * hit_a
    evidence = joint + (1-prior)*hit_b
    post = joint / evidence
    posteriors.append(post)
    record([f"{x:.3f}" for x in (prior, joint, evidence, post)],
           f"两种来源共贡献 {evidence:.3f} 的命中概率，其中 A 贡献 {joint:.3f}。")
```

```text
0.100  0.080  0.260  0.308
0.200  0.160  0.320  0.500
0.500  0.400  0.500  0.800
0.800  0.640  0.680  0.941
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert abs(posteriors[1]-0.5) < 1e-12
assert all(abs(p/(1-p) - 4*q/(1-q)) < 1e-10
           for q,p in zip((0.1,0.2,0.5,0.8), posteriors))
```

[返回《概率模型》](/math-for-llms/probabilistic-models) · [全书目录](/math-for-llms/)
