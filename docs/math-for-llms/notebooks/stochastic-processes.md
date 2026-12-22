---
title: "随机过程（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/stochastic-processes) · <a href="/math-for-llms/notebooks/stochastic-processes.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/stochastic-processes.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 随机过程

[返回中文讲义](/math-for-llms/stochastic-processes) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 枚举六步路径

每一步独立重采样，甲记 1，乙记 0。每条路径按自身出现的概率加权。
:::

<p class="nb-label">In [1]</p>

```python
from fractions import Fraction as F
from itertools import product

p, horizon = F(3, 5), 6
paths = {"".join(row): p**row.count("甲")*(1-p)**row.count("乙")
         for row in product("甲乙", repeat=horizon)}
assert sum(paths.values()) == 1
print(f"路径数 {len(paths)}  总概率 {sum(paths.values())}")
```

```text
路径数 64  总概率 1
```

::: v-pre
## 2. 看见前缀后更新终点预测

直接对剩余路径做条件平均，再与已看到的甲个数加上未来的期望核对。
:::

<p class="nb-label">In [2]</p>

```python
def forecast(prefix):
    return prefix.count("甲") + (horizon-len(prefix))*p


def conditional(prefix):
    group = [(s, a) for s, a in paths.items() if s.startswith(prefix)]
    return sum(a*s.count("甲") for s, a in group)/sum(a for s, a in group)


prefixes = {s[:i] for s in paths for i in range(horizon+1)}
for prefix in prefixes:
    assert forecast(prefix) == conditional(prefix)
    if len(prefix) < horizon:
        assert forecast(prefix) == p*forecast(prefix+"甲") + (1-p)*forecast(prefix+"乙")
print(f"核对前缀 {len(prefixes)} 个  甲乙之后 {float(forecast('甲乙')):.2f}")
```

```text
核对前缀 127 个  甲乙之后 3.40
```

::: v-pre
## 3. 逐步揭开一条指定路径

这是一条人为挑选的路径。每揭开一个位置，记录已知计数和终点预测。
:::

<p class="nb-label">In [3]</p>

```python
path = "甲乙甲甲乙甲"
frames, trace = [], []
for i in range(horizon+1):
    prefix = path[:i]
    k, pred = prefix.count("甲"), forecast(prefix)
    trace.append((i, k, float(pred)))
    print(f"步 {i}  已见 {k}  预测 {float(pred):.1f}")
    frames.append(dict(cells=[["时刻", str(i)], ["已见甲", str(k)],
                              ["剩余步数", str(horizon-i)], ["终点预测", f"{float(pred):.1f}"]],
                       caption=f"已知前缀为「{prefix or '空'}」，剩余位置预计再出现 {float(pred-k):.1f} 次甲。"))
```

```text
步 0  已见 0  预测 3.6
步 1  已见 1  预测 4.0
步 2  已见 1  预测 3.4
步 3  已见 2  预测 3.8
步 4  已见 3  预测 4.2
步 5  已见 3  预测 3.6
步 6  已见 4  预测 4.0
```

::: v-pre
## 4. 第一次见到甲就停，最晚第六步

停下时只能用已揭开的前缀作决定。枚举所有路径，对停止时的预测加权。
:::

<p class="nb-label">In [4]</p>

```python
def stop(s):
    return s.index("甲")+1 if "甲" in s else horizon


stopped = sum(a*forecast(s[:stop(s)]) for s, a in paths.items())
best = sum(a*max(forecast(s[:i]) for i in range(horizon+1)) for s, a in paths.items())
print(f"起点 {float(forecast('')):.6f}  停止时 {float(stopped):.6f}  事后最高 {float(best):.6f}")
assert stopped == forecast("") < best
```

```text
起点 3.600000  停止时 3.600000  事后最高 4.368768
```

::: v-pre
## 5. 改为依赖前缀的生成规则

首位甲概率仍为 0.6，后续根据上一个词元改变。用真实条件概率逐步中心化。
:::

<p class="nb-label">In [5]</p>

```python
def chance(prefix):
    if not prefix:
        return p
    return F(4, 5) if prefix[-1] == "甲" else F(3, 10)


for prefix in ["", "甲", "乙"]:
    r = chance(prefix)
    centered = r*(1-r)+(1-r)*(-r)
    assert centered == 0
    print(f"前缀 {prefix or '空'}  固定中心漂移 {float(r-p):+.2f}  条件中心漂移 {float(centered):.2f}")
```

```text
前缀 空  固定中心漂移 +0.00  条件中心漂移 0.00
前缀 甲  固定中心漂移 +0.20  条件中心漂移 0.00
前缀 乙  固定中心漂移 -0.30  条件中心漂移 0.00
```

[返回《随机过程》](/math-for-llms/stochastic-processes) · [全书目录](/math-for-llms/)
