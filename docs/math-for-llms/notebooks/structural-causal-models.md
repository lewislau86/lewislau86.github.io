---
title: "结构因果模型（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/structural-causal-models) · <a href="/math-for-llms/notebooks/structural-causal-models.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/structural-causal-models.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 结构因果模型

[返回中文讲义](/math-for-llms/structural-causal-models) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 用三条赋值规则生成请求

每种难度配上相同的路由和作答噪声。试着先算出难题中有多少次会查资料。
:::

<p class="nb-label">In [1]</p>

```python
from itertools import product
from statistics import mean

route = (2, 8)                    # 十格里有几格触发检索
threshold = ((8, 9), (2, 5))      # 行是难度，列是检索开关
units = list(product(range(2), range(10), range(10)))


def run(unit, action=None):
    d, u, v = unit
    a = int(u < route[d]) if action is None else action
    y = int(v < threshold[d][a])
    return d, a, y


log = [run(unit) for unit in units]
print("总请求", len(log), "难题检索", sum(d*a for d, a, y in log))
```

```text
总请求 200 难题检索 80
```

::: v-pre
## 2. 在日志里筛选已经发生的动作

留意两个分母里的难题各有多少。把同一个筛选函数留给下一格复用。
:::

<p class="nb-label">In [2]</p>

```python
frames = []
groups = []


def report(name, rows):
    hard = sum(d for d, a, y in rows)
    hits = sum(y for d, a, y in rows)
    rate = hits / len(rows)
    print(name, f"难题 {hard}/{len(rows)}  答对 {hits}  正确率 {rate:.0%}")
    groups.append((name, hard / len(rows), rate))
    frames.append(dict(cells=[["操作", name], ["题数", str(len(rows))],
                              ["难题占比", f"{hard/len(rows):.0%}"],
                              ["正确率", f"{rate:.0%}"]],
                       caption=f"{name}时，分母里有 {hard} 道难题和 {len(rows)-hard} 道易题。"))
    return rate


seen = [report(f"观察 A={a}", [r for r in log if r[1] == a]) for a in (0, 1)]
```

```text
观察 A=0 难题 20/100  答对 68  正确率 68%
观察 A=1 难题 80/100  答对 58  正确率 58%
```

::: v-pre
## 3. 替换路由，保留全部背景

每个动作都遍历全部请求。先想想哪个变量的分布应该保持不变。
:::

<p class="nb-label">In [3]</p>

```python
forced = [report(f"指定 A={a}", [run(u, a) for u in units]) for a in (0, 1)]
print(f"观察差 {(seen[1]-seen[0])*100:+.0f} 个百分点")
print(f"干预差 {(forced[1]-forced[0])*100:+.0f} 个百分点")
assert all(run(u, run(u)[1]) == run(u) for u in units)
```

```text
指定 A=0 难题 100/200  答对 100  正确率 50%
指定 A=1 难题 100/200  答对 140  正确率 70%
观察差 -10 个百分点
干预差 +20 个百分点
```

::: v-pre
## 4. 只替换路由策略

把新策略的两个阈值一起改成 7，预测组间差与策略本身的正确率。
:::

<p class="nb-label">In [4]</p>

```python
new_route = (5, 5)
replay = [run(u, int(u[1] < new_route[u[0]])) for u in units]
for name, rows in [("旧路由", log), ("新路由", replay)]:
    rates = [mean(y for d, b, y in rows if b == a) for a in (0, 1)]
    print(name, f"组间差 {(rates[1]-rates[0])*100:+.0f} 个百分点",
          f"整体 {mean(y for d, a, y in rows):.0%}")
```

```text
旧路由 组间差 -10 个百分点 整体 63%
新路由 组间差 +20 个百分点 整体 60%
```

::: v-pre
## 5. 只看进入复核队列的请求

开检索或出现风险标记均触发复核。两个开关原本独立，入队后还独立吗？
:::

<p class="nb-label">In [5]</p>

```python
pairs = list(product((0, 1), repeat=2))
for name, sample in [("全部", pairs), ("复核", [(a, r) for a, r in pairs if a or r])]:
    risks = [mean(r for b, r in sample if b == a) for a in (0, 1)]
    print(name, f"未查风险率 {risks[0]:.0%}  已查风险率 {risks[1]:.0%}")
```

```text
全部 未查风险率 50%  已查风险率 50%
复核 未查风险率 100%  已查风险率 50%
```

[返回《结构因果模型》](/math-for-llms/structural-causal-models) · [全书目录](/math-for-llms/)
