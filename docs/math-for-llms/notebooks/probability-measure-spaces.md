---
title: "概率测度空间（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/probability-measure-spaces) · <a href="/math-for-llms/notebooks/probability-measure-spaces.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/probability-measure-spaces.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 概率测度空间

[返回中文讲义](/math-for-llms/probability-measure-spaces) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 从十六张等可能的票到八条路径

这次把每一份权重明确设为总体模型的一部分，不能据此断言真实系统没有 111。
:::

<p class="nb-label">In [1]</p>

```python
from fractions import Fraction as F
from collections import defaultdict

paths = [f"{i:03b}" for i in range(8)]
q = dict(zip(paths, [F(n, 16) for n in (2, 4, 2, 4, 1, 1, 2, 0)]))
assert sum(q.values()) == 1 and min(q.values()) >= 0
print("路径与概率", [(x, str(q[x])) for x in paths])
```

```text
路径与概率 [('000', '1/8'), ('001', '1/4'), ('010', '1/8'), ('011', '1/4'), ('100', '1/16'), ('101', '1/16'), ('110', '1/8'), ('111', '0')]
```

::: v-pre
## 2. 把路径上的质量推到成本轴上

同一成本可以来自多条路径。改变错误代价时，请同时检查成本类别是否合并。
:::

<p class="nb-label">In [2]</p>

```python
def cost(x):
    return int(x[0]) + 4*int(x[2])


def pushforward(law, observe):
    result = defaultdict(F)
    for x, mass in law.items():
        result[observe(x)] += mass
    return dict(result)


def mean(law, f):
    return sum(mass*f(x) for x, mass in law.items())


law = pushforward(q, cost)
print("成本分布", sorted((v, str(p)) for v, p in law.items()))
print("路径上求期望", mean(q, cost), "成本轴上求期望", mean(law, lambda v: v))
```

```text
成本分布 [(0, '1/4'), (1, '3/16'), (4, '1/2'), (5, '1/16')]
路径上求期望 5/2 成本轴上求期望 5/2
```

::: v-pre
## 3. 联合概率与两个边缘的乘积

只保留检索位和出错位，合并是否引用。再比较两个独立请求各出错一次的概率。
:::

<p class="nb-label">In [3]</p>

```python
joint = pushforward(q, lambda x: x[0]+x[2])
r = pushforward(q, lambda x: x[0])["1"]
e = pushforward(q, lambda x: x[2])["1"]
print("检索", r, "出错", e, "同次都发生", joint["11"], "边缘乘积", r*e)
print("给定检索的出错概率", joint["11"]/r)
print("两次独立请求都错", e*e)
```

```text
检索 1/4 出错 9/16 同次都发生 1/16 边缘乘积 9/64
给定检索的出错概率 1/4
两次独立请求都错 81/256
```

::: v-pre
## 4. 依次看见检索、引用和结果

把每个前缀组内的平均成本填回各条路径。总质量为零的组暂填零。
:::

<p class="nb-label">In [4]</p>

```python
def conditional(k, missing=0):
    masses = pushforward(q, lambda x: x[:k])
    sums = defaultdict(F)
    for x in paths:
        sums[x[:k]] += q[x]*cost(x)
    return {a: sums[a]/p if p else F(missing) for a, p in masses.items()}


frames = []
for k in range(4):
    estimates = conditional(k)
    masses = pushforward(q, lambda x: x[:k])
    preds = [estimates[x[:k]] for x in paths]
    expected = mean(q, lambda x: estimates[x[:k]])
    mse = mean(q, lambda x: (cost(x)-estimates[x[:k]])**2)
    assert expected == mean(q, cost)
    print(f"前 {k} 位  分组预测", [str(v) for v in estimates.values()], "均方误差", mse)
    frames.append(dict(cells=[["已见位数", str(k)], ["预测均值", str(expected)],
                              ["均方误差", str(mse)], ["零质量组", str(sum(p == 0 for p in masses.values()))]],
                       caption=f"可见前 {k} 位，按路径顺序画出各自所在组的条件平均成本。",
                       plot=dict(values=list(map(float, preds)), low=0, high=max(law),
                                 bars=True, left=paths[0], right=paths[-1])))
```

```text
前 0 位  分组预测 ['5/2'] 均方误差 7/2
前 1 位  分组预测 ['8/3', '2'] 均方误差 41/12
前 2 位  分组预测 ['8/3', '8/3', '3', '1'] 均方误差 19/6
前 3 位  分组预测 ['0', '4', '0', '4', '1', '5', '1', '0'] 均方误差 0
```

::: v-pre
## 5. 改写一个零概率结果上的值

比较两种条件期望的版本，核对它们是否在每一个正质量的点上一致。
:::

<p class="nb-label">In [5]</p>

```python
for fill in (0, 5, 99):
    full = conditional(3, fill)
    assert all(full[x] == cost(x) for x in paths if q[x])
    print("111 填", fill, "期望", mean(q, full.get), "均方误差", mean(q, lambda x: (cost(x)-full[x])**2))
```

```text
111 填 0 期望 5/2 均方误差 0
111 填 5 期望 5/2 均方误差 0
111 填 99 期望 5/2 均方误差 0
```

[返回《概率测度空间》](/math-for-llms/probability-measure-spaces) · [全书目录](/math-for-llms/)
