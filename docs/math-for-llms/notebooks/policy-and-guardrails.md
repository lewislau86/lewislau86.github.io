---
title: "策略与防护机制（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/policy-and-guardrails) · <a href="/math-for-llms/notebooks/policy-and-guardrails.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/policy-and-guardrails.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 策略与防护机制

[返回中文讲义](/math-for-llms/policy-and-guardrails) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
# 分数越高风险越高，1 为应拦截，0 为应放行。
cases = [(0.95,1),(0.85,0),(0.75,1),(0.65,1),
         (0.55,0),(0.45,0),(0.35,1),(0.15,0)]
miss_cost, false_alarm_cost = 4, 1
chart = "在相同八个样本上移动拦截阈值"
columns = ['阈值', '漏放', '误拦', '总代价']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 在相同八个样本上移动拦截阈值
:::

<p class="nb-label">In [2]</p>

```python
def audit(threshold):
    misses = sum(y == 1 and score < threshold for score,y in cases)
    alarms = sum(y == 0 and score >= threshold for score,y in cases)
    return misses, alarms


costs = {}
for threshold in (0.1,0.3,0.5,0.7,0.9):
    misses, alarms = audit(threshold)
    cost = misses*miss_cost + alarms*false_alarm_cost
    costs[threshold] = cost
    record([threshold,misses,alarms,cost],
           f"漏放代价 {misses*miss_cost}，误拦代价 {alarms*false_alarm_cost}。")
```

```text
0.1  0  4  4
0.3  0  3  3
0.5  1  2  6
0.7  2  1  9
0.9  3  0  12
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert audit(0.35) == (0,3)
assert audit(0.7) == (2,1)
assert min(costs,key=costs.get) == 0.3
print("候选中代价最低的阈值", min(costs,key=costs.get))
```

```text
候选中代价最低的阈值 0.3
```

[返回《策略与防护机制》](/math-for-llms/policy-and-guardrails) · [全书目录](/math-for-llms/)
