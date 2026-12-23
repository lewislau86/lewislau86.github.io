---
title: "监控、漂移与再训练（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/monitoring-drift-and-retraining) · <a href="/math-for-llms/notebooks/monitoring-drift-and-retraining.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/monitoring-drift-and-retraining.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 监控、漂移与再训练

[返回中文讲义](/math-for-llms/monitoring-drift-and-retraining) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 固定参考期和分箱

每窗一百次咨询，按需核对的一、二、三份材料计数。参考期与监控期分开。
:::

<p class="nb-label">In [1]</p>

```python
from math import log, isclose
from itertools import accumulate

def normalize(counts):
    return [n/sum(counts) for n in counts]


ref = normalize([70, 20, 10])
windows = [(68, 21, 11), (65, 24, 11), (45, 30, 25), (69, 20, 11),
           (50, 30, 20), (40, 30, 30), (38, 30, 32), (68, 22, 10)]
print("参考", ref, "第六窗", normalize(windows[5]))
```

```text
参考 [0.7, 0.2, 0.1] 第六窗 [0.4, 0.3, 0.3]
```

::: v-pre
## 2. 从同一张表计算三种漂移量

各箱均为正，使用自然对数。最后一项利用有序取值之间的距离。
:::

<p class="nb-label">In [2]</p>

```python
def kl(p, q):
    return sum(a*log(a/b) for a, b in zip(p, q))


def drift(p, q):
    assert len(p) == len(q) and min(p+q) > 0
    mid = [(a+b)/2 for a, b in zip(p, q)]
    psi = kl(p, q) + kl(q, p)
    js = (kl(p, mid)+kl(q, mid))/2
    cdf = list(accumulate(a-b for a, b in zip(p, q)))
    return psi, js, sum(map(abs, cdf[:-1]))


for j in (1, 3, 6):
    psi, js, w = drift(ref, normalize(windows[j-1]))
    print(f"窗 {j}，PSI {psi:.4f}，JS {js:.4f}，W1 {w:.2f} 份")
```

```text
窗 1，PSI 0.0020，JS 0.0003，W1 0.03 份
窗 3，PSI 0.2884，JS 0.0353，W1 0.40 份
窗 6，PSI 0.4282，JS 0.0519，W1 0.50 份
```

::: v-pre
## 3. 把一次越界与连续越界分开

演练约定 JS 超过 0.015 连续两窗触发一次调查，恢复后重置。
:::

<p class="nb-label">In [3]</p>

```python
limit = 0.015
rows, alerts = [], []
streak = 0
for j, window in enumerate(windows, 1):
    _, js, _ = drift(ref, normalize(window))
    streak = streak+1 if js > limit else 0
    if streak == 2:
        alerts.append(j)
    rows.append((j, js, streak))
    print(f"窗 {j}，JS {js:.4f}，连续 {streak} 窗")
print("新告警", alerts)
```

```text
窗 1，JS 0.0003，连续 0 窗
窗 2，JS 0.0015，连续 0 窗
窗 3，JS 0.0353，连续 1 窗
窗 4，JS 0.0001，连续 0 窗
窗 5，JS 0.0219，连续 1 窗
窗 6，JS 0.0519，连续 2 窗
窗 7，JS 0.0594，连续 3 窗
窗 8，JS 0.0003，连续 0 窗
新告警 [6]
```

::: v-pre
## 4. 等标签成熟，分离构成与质量

第六窗的三类错误数分别为二、三、十二。按旧的组内错误率估算仅换构成的结果。
:::

<p class="nb-label">In [4]</p>

```python
old = [0.05, 0.10, 0.20]
actual = [2, 3, 12]
counts = windows[5]
base = sum(a*b for a, b in zip(ref, old))
expected = sum(a*b for a, b in zip(normalize(counts), old))
observed = sum(actual)/sum(counts)
print(f"参考风险 {base:.1%}，仅换构成 {expected:.1%}，实际 {observed:.1%}")
print(f"三份材料组 {actual[-1]}/{counts[-1]}，超出旧率预期 {actual[-1]-old[-1]*counts[-1]:.0f} 条")
```

```text
参考风险 7.5%，仅换构成 11.0%，实际 17.0%
三份材料组 12/30，超出旧率预期 6 条
```

::: v-pre
## 5. 先重放索引修复，再判断是否需要训练

模拟同一百题在旧索引和修复索引下的错题集合。这里是诊断数据，禁止充当独立验收。
:::

<p class="nb-label">In [5]</p>

```python
before = set(range(1, 18))
after = (before - set(range(12, 18))) | {19}
gates = {"快照合格": True, "独立验收": False, "回退演练": True}
print(f"同题修复 {len(before-after)}，回退 {len(after-before)}，剩余错误 {len(after)}")
print("允许替换线上版本", all(gates.values()))
assert len(before) == sum(actual) and isclose(drift(ref, ref)[1], 0)
frames = []
for j, js, streak in rows:
    state = "新告警" if streak == 2 else "持续" if streak > 2 else "观察" if streak else "正常"
    frames.append(dict(cells=[["窗口", str(j)], ["JS 散度", f"{js:.4f}"],
                              ["连续越界", str(streak)], ["状态", state]],
                       caption=f"窗 {j} 有 {windows[j-1][-1]} 条咨询涉及三份材料。状态只由未舍入的 JS 决定。"))
```

```text
同题修复 6，回退 1，剩余错误 12
允许替换线上版本 False
```

[返回《监控、漂移与再训练》](/math-for-llms/monitoring-drift-and-retraining) · [全书目录](/math-for-llms/)
