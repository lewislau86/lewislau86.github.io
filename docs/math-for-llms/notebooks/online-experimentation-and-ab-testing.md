---
title: "在线实验与 A/B 测试（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/online-experimentation-and-ab-testing) · <a href="/math-for-llms/notebooks/online-experimentation-and-ab-testing.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/online-experimentation-and-ab-testing.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 在线实验与 A/B 测试

[返回中文讲义](/math-for-llms/online-experimentation-and-ab-testing) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 开始前估算每组人数

计划检测完成率从 60% 升到 62%。双侧显著性水平 5%，目标功效 80%，两组等大。
:::

<p class="nb-label">In [1]</p>

```python
from math import ceil, sqrt, erfc
from statistics import NormalDist

z = NormalDist().inv_cdf
a, b = 0.60, 0.62
mid = (a+b)/2
noise = z(0.975)*sqrt(2*mid*(1-mid)) + z(0.8)*sqrt(a*(1-a)+b*(1-b))
needed = ceil((noise/(b-a))**2)
print(f"主指标每组约需 {needed} 人")
```

```text
主指标每组约需 9336 人
```

::: v-pre
## 2. 先检查计数，再看结果

按用户独立等概率分配。第二行是另造的异常日志，不参加后面的效果估计。
:::

<p class="nb-label">In [2]</p>

```python
def srm(n0, n1):
    stat = (n1-n0)**2 / (n1+n0)
    return stat, erfc(sqrt(stat/2))


for n0, n1 in [(10000, 10000), (10000, 9400)]:
    stat, p = srm(n0, n1)
    print(f"{n0} / {n1}，卡方 {stat:.2f}，p = {p:.6f}")
```

```text
10000 / 10000，卡方 0.00，p = 1.000000
10000 / 9400，卡方 18.56，p = 0.000016
```

::: v-pre
## 3. 在预先约定的终点比较每名用户的结果

两组各一万人。主指标为首个任务在一天内完成的用户占比。
:::

<p class="nb-label">In [3]</p>

```python
def interval(x0, n0, x1, n1):
    p0, p1 = x0/n0, x1/n1
    se = sqrt(p0*(1-p0)/n0 + p1*(1-p1)/n1)
    d = p1-p0
    return d, d-z(0.975)*se, d+z(0.975)*se


n = 10000
delta, low, high = interval(6000, n, 6200, n)
print(f"完成率差 {delta*100:+.2f}，95% 区间 [{low*100:.2f}, {high*100:.2f}] 个百分点")
print(f"相对提升 {delta/(6000/n):.2%}")
```

```text
完成率差 +2.00，95% 区间 [0.65, 3.35] 个百分点
相对提升 3.33%
```

::: v-pre
## 4. 用同样的分母检查超时

护栏要求超时率差的双侧 95% 区间上端低于 0.5 个百分点。
:::

<p class="nb-label">In [4]</p>

```python
margin = 0.005
change, left, right = interval(200, n, 240, n)
print(f"超时率差 {change*100:+.2f}，95% 区间 [{left*100:.2f}, {right*100:.2f}] 个百分点")
print("满足两项上线条件" if low > 0 and right < margin else "暂缓全量上线")
```

```text
超时率差 +0.40，95% 区间 [-0.01, 0.81] 个百分点
暂缓全量上线
```

::: v-pre
## 5. 事前推演不同规模下的护栏精度

固定假设比例，重算计划区间。每一行都是独立方案，不允许看着结果逐次追加样本。
:::

<p class="nb-label">In [5]</p>

```python
rows, frames = [], []
for size in (5000, 10000, 20000, 40000, 80000, 160000, 200000):
    _, l, u = interval(size*20//1000, size, size*24//1000, size)
    rows.append((size, l*100, u*100))
    print(f"每组 {size} 人，超时差上端 {u*100:.3f} 个百分点")
    frames.append(dict(cells=[["每组人数", str(size)], ["容许上限", f"{margin*100:.2f}"],
                              ["区间下端", f"{l*100:.3f}"], ["区间上端", f"{u*100:.3f}"]],
                       caption=f"每组 {size} 人的假设方案，区间上端{'低于' if u < margin else '未低于'}容许上限。单位为百分点。"))
assert srm(n, n)[1] == 1 and left < change < right
```

```text
每组 5000 人，超时差上端 0.975 个百分点
每组 10000 人，超时差上端 0.807 个百分点
每组 20000 人，超时差上端 0.687 个百分点
每组 40000 人，超时差上端 0.603 个百分点
每组 80000 人，超时差上端 0.544 个百分点
每组 160000 人，超时差上端 0.502 个百分点
每组 200000 人，超时差上端 0.491 个百分点
```

[返回《在线实验与 A/B 测试》](/math-for-llms/online-experimentation-and-ab-testing) · [全书目录](/math-for-llms/)
