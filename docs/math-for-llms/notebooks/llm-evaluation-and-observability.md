---
title: "大模型评估、可观测性与防护（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/llm-evaluation-and-observability) · <a href="/math-for-llms/notebooks/llm-evaluation-and-observability.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/llm-evaluation-and-observability.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 大模型评估、可观测性与防护

[返回中文讲义](/math-for-llms/llm-evaluation-and-observability) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 将一次续借问答拆成可计时的操作

只使用合成编号、版本和相对毫秒。规则检索与借阅状态读取可以并行。
:::

<p class="nb-label">In [1]</p>

```python
spans = [("接入", 0, 8), ("检索", 8, 38), ("状态", 8, 58),
         ("生成", 58, 138), ("核验", 138, 150)]
wall = max(b for _, a, b in spans) - min(a for _, a, b in spans)
work = sum(b-a for _, a, b in spans)
print(f"请求历时 {wall} ms，子操作总计 {work} ms，重叠 {work-wall} ms")
```

```text
请求历时 150 ms，子操作总计 180 ms，重叠 30 ms
```

::: v-pre
## 2. 沿关键路径估算节省

把两个并行分支分别加速二十毫秒，保持其他环节不变。
:::

<p class="nb-label">In [2]</p>

```python
def elapsed(retrieval, state):
    return 8 + max(retrieval, state) + 80 + 12


for r, s in [(30, 50), (10, 50), (30, 30)]:
    print(f"检索 {r}，状态 {s}，总历时 {elapsed(r,s)} ms")
assert elapsed(30, 50) == wall
```

```text
检索 30，状态 50，总历时 150 ms
检索 10，状态 50，总历时 150 ms
检索 30，状态 30，总历时 130 ms
```

::: v-pre
## 3. 在交付前核查规则与回执

证据里记录规则版本与天数。声称续借完成时，额外要求同一请求的成功回执。
:::

<p class="nb-label">In [3]</p>

```python
def action(case):
    if case["rule"] != "v2" or case["days"] != 3:
        return "重查规则"
    if case["claim"] and case["receipt"] != (case["id"], "成功"):
        return "转人工"
    return "放行"


ok = dict(id="Q7", rule="v2", days=3, claim=True, receipt=("Q7", "成功"))
cases = [ok, {**ok, "rule": "v1", "days": 7}, {**ok, "receipt": None},
         {**ok, "receipt": ("Q8", "成功")}, {**ok, "claim": False, "receipt": None}]
for i, case in enumerate(cases, 1):
    print(f"用例 {i}，{action(case)}")
```

```text
用例 1，放行
用例 2，重查规则
用例 3，转人工
用例 4，转人工
用例 5，放行
```

::: v-pre
## 4. 用独立标注的冻结样本衡量防护代价

共一百条合成记录，风险档为零至四。各档给出人工判定的错误数和合格数。
:::

<p class="nb-label">In [4]</p>

```python
bad, good = [1, 1, 2, 5, 7], [40, 25, 13, 5, 1]
rows = []
for threshold in range(6):
    missed = sum(bad[:threshold])
    blocked = sum(good[threshold:])
    passed = sum(good[:threshold]) + missed
    loss = 5*missed + blocked
    rows.append((threshold, missed, blocked, passed, loss))
    print(f"阈值 {threshold}，漏放 {missed:2}，误拦 {blocked:2}，放行 {passed:3}，损失 {loss:2}")
```

```text
阈值 0，漏放  0，误拦 84，放行   0，损失 84
阈值 1，漏放  1，误拦 44，放行  41，损失 49
阈值 2，漏放  2，误拦 19，放行  67，损失 29
阈值 3，漏放  4，误拦  6，放行  82，损失 26
阈值 4，漏放  9，误拦  1，放行  92，损失 46
阈值 5，漏放 16，误拦  0，放行 100，损失 80
```

::: v-pre
## 5. 把事故变成回归用例，再核算成本

固定预期动作并检查。单独估算一次生成的词元成本，价格是虚构的教学单位。
:::

<p class="nb-label">In [5]</p>

```python
expected = ["放行", "重查规则", "转人工", "转人工", "放行"]
assert [action(c) for c in cases] == expected
cost = (800*2+120*6)/1000
best = min(rows, key=lambda row: row[-1])
print(f"{len(cases)} 条回归全部通过，单次生成 {cost:.2f} 单位")
print(f"风险档实验最低损失阈值 {best[0]}，放行内错误率 {best[1]/best[3]:.2%}")
frames = []
for t, missed, blocked, passed, loss in rows:
    frames.append(dict(cells=[["拦截阈值", str(t)], ["错误放行", str(missed)],
                              ["误拦合格", str(blocked)], ["总损失", str(loss)]],
                       caption=f"阈值 {t} 放行 {passed} 条，每次漏放计五分，每次误拦计一分。"))
```

```text
5 条回归全部通过，单次生成 2.32 单位
风险档实验最低损失阈值 3，放行内错误率 4.88%
```

[返回《大模型评估、可观测性与防护》](/math-for-llms/llm-evaluation-and-observability) · [全书目录](/math-for-llms/)
