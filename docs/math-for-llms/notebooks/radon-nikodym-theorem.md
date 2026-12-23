---
title: "拉东–尼科迪姆定理（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/radon-nikodym-theorem) · <a href="/math-for-llms/notebooks/radon-nikodym-theorem.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/radon-nikodym-theorem.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 拉东–尼科迪姆定理

[返回中文讲义](/math-for-llms/radon-nikodym-theorem) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 让新旧策略共用相同的条件结果分布

每条路径依次记录检索、引用、出错。只改变检索概率，组内的四条路径比例固定。
:::

<p class="nb-label">In [1]</p>

```python
from fractions import Fraction as F
from math import log

paths = [f"{i:03b}" for i in range(8)]
cost = {x: int(x[0])+4*int(x[2]) for x in paths}


def policy(r):
    assert 0 <= r <= 1
    direct = [(1-r)*n/6 for n in (1, 2, 1, 2)]
    search = [r*n/4 for n in (1, 1, 2, 0)]
    return dict(zip(paths, direct+search))


q, p = policy(F(1, 4)), policy(F(3, 4))
print("旧策略成本", sum(q[x]*cost[x] for x in paths))
print("目标策略成本", sum(p[x]*cost[x] for x in paths))
```

```text
旧策略成本 5/2
目标策略成本 13/6
```

::: v-pre
## 2. 先检查绝对连续，再做除法

权重的分子是目标概率。两个策略都不给质量的路径，可以任选一个有限值。
:::

<p class="nb-label">In [2]</p>

```python
def density(target, base):
    missing = [x for x in target if target[x] > 0 and base.get(x, 0) == 0]
    if missing:
        raise ValueError("缺失路径 " + ", ".join(missing))
    return {x: target.get(x, 0)/mass if mass else F(0) for x, mass in base.items()}


w = density(p, q)
print("路径权重", [str(w[x]) for x in paths])
print("权重均值", sum(q[x]*w[x] for x in paths))
print("重加权成本", sum(q[x]*w[x]*cost[x] for x in paths))
```

```text
路径权重 ['1/3', '1/3', '1/3', '1/3', '3', '3', '3', '0']
权重均值 1
重加权成本 13/6
```

::: v-pre
## 3. 在所有事件上验证换测度

每个掩码对应八条路径中的一个子集，包含空集和全集。对数以自然对数为底。
:::

<p class="nb-label">In [3]</p>

```python
checked = 0
for mask in range(1 << len(paths)):
    event = [x for j, x in enumerate(paths) if mask & (1 << j)]
    assert sum(p[x] for x in event) == sum(q[x]*w[x] for x in event)
    checked += 1
print("逐一核对事件", checked)
print(f"KL(P||Q) {sum(float(p[x])*log(w[x]) for x in paths if p[x]):.6f} nat")
```

```text
逐一核对事件 256
KL(P||Q) 0.549306 nat
```

::: v-pre
## 4. 只改目标策略，观察两组成本贡献

左柱和右柱分别为未检索和检索路径对总体的加权贡献。两柱相加得到总成本。
:::

<p class="nb-label">In [4]</p>

```python
frames = []
for j in range(9):
    r = F(j, 8)
    target = policy(r)
    weight = density(target, q)
    parts = [sum(q[x]*weight[x]*cost[x] for x in paths if x[0] == a) for a in "01"]
    assert sum(parts) == sum(target[x]*cost[x] for x in paths)
    print(f"目标检索率 {str(r):>3}  两组贡献 {parts[0]} 和 {parts[1]}  总成本 {sum(parts)}")
    frames.append(dict(cells=[["目标检索率", str(r)], ["未检索权重", str(weight["000"])],
                              ["检索权重", str(weight["100"])], ["总成本", str(sum(parts))]],
                       caption=f"目标检索率 {r}，两组成本贡献分别为 {parts[0]} 和 {parts[1]}。",
                       plot=dict(values=list(map(float, parts)), low=0, high=3,
                                 bars=True, left="未检索贡献", right="检索贡献")))
```

```text
目标检索率   0  两组贡献 8/3 和 0  总成本 8/3
目标检索率 1/8  两组贡献 7/3 和 1/4  总成本 31/12
目标检索率 1/4  两组贡献 2 和 1/2  总成本 5/2
目标检索率 3/8  两组贡献 5/3 和 3/4  总成本 29/12
目标检索率 1/2  两组贡献 4/3 和 1  总成本 7/3
目标检索率 5/8  两组贡献 1 和 5/4  总成本 9/4
目标检索率 3/4  两组贡献 2/3 和 3/2  总成本 13/6
目标检索率 7/8  两组贡献 1/3 和 7/4  总成本 25/12
目标检索率   1  两组贡献 0 和 2  总成本 2
```

::: v-pre
## 5. 固定目标，减小旧策略的覆盖率

对所有路径精确求单次加权成本的方差。最后让旧策略缺少整个检索组。
:::

<p class="nb-label">In [5]</p>

```python
def weighted_variance(base, target):
    weight = density(target, base)
    avg = sum(target[x]*cost[x] for x in paths)
    return sum(base[x]*(weight[x]*cost[x]-avg)**2 for x in paths)


rows = []
for m in (2, 4, 8, 16, 32, 64):
    base = policy(F(1, m))
    var = weighted_variance(base, p)
    rows.append((m, float(var)))
    print(f"旧检索率 1/{m:<2}  检索权重 {density(p, base)['100']}  方差 {float(var):.4f}")
try:
    density(p, policy(F(0)))
except ValueError as exc:
    print(exc)
```

```text
旧检索率 1/2   检索权重 3/2  方差 4.5139
旧检索率 1/4   检索权重 3  方差 11.9444
旧检索率 1/8   检索权重 6  方差 27.5675
旧检索率 1/16  检索权重 12  方差 59.0167
旧检索率 1/32  检索权重 24  方差 121.9937
旧检索率 1/64  检索权重 48  方差 247.9828
缺失路径 100, 101, 110
```

[返回《拉东–尼科迪姆定理》](/math-for-llms/radon-nikodym-theorem) · [全书目录](/math-for-llms/)
