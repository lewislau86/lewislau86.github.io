---
title: "描述统计（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/descriptive-statistics) · <a href="/math-for-llms/notebooks/descriptive-statistics.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/descriptive-statistics.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 描述统计

[返回中文讲义](/math-for-llms/descriptive-statistics) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 先把十次请求从小到大排好

这是一组合成的首词元延迟，单位为毫秒。先猜第十条记录对均值和中位数各有多大影响。
:::

<p class="nb-label">In [1]</p>

```python
from math import ceil, sqrt
from statistics import mean, median, variance, pvariance


times = [41, 43, 42, 45, 44, 46, 48, 47, 49, 120]
n = len(times)
ordered = sorted(times)
print("排序", *ordered)
for data in [times[:-1], times]:
    print(f"{len(data)} 条  均值 {mean(data):.2f}  中位数 {median(data):.2f}")
```

```text
排序 41 42 43 44 45 46 47 48 49 120
9 条  均值 45.00  中位数 45.00
10 条  均值 52.50  中位数 45.50
```

::: v-pre
## 2. 经验分布和两种分位数约定

用第一次达到目标比例的读数定义经验分位数，再和相邻次序统计量之间的线性插值比较。
:::

<p class="nb-label">In [2]</p>

```python
def ecdf(x):
    return sum(t <= x for t in ordered)/n


def quantile(q):
    assert 0 < q <= 1
    return ordered[ceil(n*q)-1]


def interpolated(q):
    pos = (n-1)*q
    i = int(pos)
    return ordered[i] + (pos-i)*(ordered[min(i+1, n-1)]-ordered[i])


for q in [0.25, 0.5, 0.75, 0.9, 0.95]:
    print(f"p{100*q:g}  经验 {quantile(q)}  插值 {interpolated(q):.2f}")
assert ecdf(ordered[-1]) == 1 and ecdf(quantile(0.95)) >= 0.95
```

```text
p25  经验 43  插值 43.25
p50  经验 45  插值 45.50
p75  经验 48  插值 47.75
p90  经验 49  插值 56.10
p95  经验 120  插值 88.05
```

::: v-pre
## 3. 三把尺子看同一条慢请求

先固定四分位数的算法。样本标准差、四分位距和绝对中位差会把最后一点放在哪里？
:::

<p class="nb-label">In [3]</p>

```python
q1, q3 = quantile(0.25), quantile(0.75)
iqr = q3-q1
upper = q3+1.5*iqr
mad = median(abs(x-median(times)) for x in times)
z = (times[-1]-mean(times))/sqrt(variance(times))
print(f"总体口径方差 {pvariance(times):.3f}  校正方差 {variance(times):.3f}")
print(f"上围栏 {upper:g}  MAD {mad:g}  样本标准分 {z:.3f}")
assert abs(z) <= (n-1)/sqrt(n)+1e-12
```

```text
总体口径方差 512.250  校正方差 569.167
上围栏 55.5  MAD 2.5  样本标准分 2.829
```

::: v-pre
## 4. 改动最后一条，检查统计量的敏感性

保留前九条，最后一条越来越慢。哪几项会停在原地？
:::

<p class="nb-label">In [4]</p>

```python
frames = []
for last in [50, 60, 80, 120, 200]:
    xs = times[:-1]+[last]
    trimmed = mean(sorted(xs)[1:-1])
    print(f"末次 {last}  均值 {mean(xs):.1f}  中位数 {median(xs):.1f}  截尾均值 {trimmed:.1f}")
    frames.append(dict(cells=[["末次延迟", f"{last} ms"], ["均值", f"{mean(xs):.1f}"],
                              ["中位数", f"{median(xs):.1f}"], ["截尾均值", f"{trimmed:.1f}"]],
                       caption=f"末次为 {last} 毫秒，均值比中位数高 {mean(xs)-median(xs):.1f} 毫秒。"))
```

```text
末次 50  均值 45.5  中位数 45.5  截尾均值 45.5
末次 60  均值 46.5  中位数 45.5  截尾均值 45.5
末次 80  均值 48.5  中位数 45.5  截尾均值 45.5
末次 120  均值 52.5  中位数 45.5  截尾均值 45.5
末次 200  均值 60.5  中位数 45.5  截尾均值 45.5
```

::: v-pre
## 5. 顺序接近与直线拟合是两个问题

请求的输入长度依次为 1 到 10 个单位。用原值和秩分别计算相关，再数一数逆序对。
:::

<p class="nb-label">In [5]</p>

```python
def corr(x, y):
    a, b = mean(x), mean(y)
    cross = sum((u-a)*(v-b) for u, v in zip(x, y, strict=True))
    return cross/sqrt(sum((u-a)**2 for u in x)*sum((v-b)**2 for v in y))


lengths = list(range(1, n+1))
assert len(set(times)) == n
ranks = [ordered.index(t)+1 for t in times]
discordant = sum(a > b for i, a in enumerate(times) for b in times[i+1:])
tau = 1-2*discordant/(n*(n-1)/2)
print(f"Pearson {corr(lengths,times):.4f}  Spearman {corr(lengths,ranks):.4f}  Kendall {tau:.4f}")
```

```text
Pearson 0.6068  Spearman 0.9636  Kendall 0.8667
```

[返回《描述统计》](/math-for-llms/descriptive-statistics) · [全书目录](/math-for-llms/)
