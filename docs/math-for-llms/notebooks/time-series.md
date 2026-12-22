---
title: "时间序列（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/time-series) · <a href="/math-for-llms/notebooks/time-series.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/time-series.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 时间序列

[返回中文讲义](/math-for-llms/time-series) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 同一批窗口，改变时间顺序

每分钟取首词元延迟的中位数。排序不改变直方图，但会改变相邻两项的关系。
:::

<p class="nb-label">In [1]</p>

```python
from statistics import mean
from math import sqrt, isclose


series = [42, 43, 46, 48, 47, 44, 42, 41, 43, 46, 49, 48, 45, 43, 42, 44]


def acf(xs, lag):
    m = mean(xs)
    dev = [x-m for x in xs]
    return sum(x*y for x,y in zip(dev,dev[lag:]))/sum(x*x for x in dev)


for label, xs in [("原序", series), ("排序", sorted(series))]:
    print(f"{label}  平均 {mean(xs):.4f}  一阶相关 {acf(xs,1):.4f}  二阶相关 {acf(xs,2):.4f}")
```

```text
原序  平均 44.5625  一阶相关 0.5908  二阶相关 -0.1970
排序  平均 44.5625  一阶相关 0.7851  二阶相关 0.6340
```

::: v-pre
## 2. 从相关里扣掉中间一项

用同一套自相关估计计算二阶偏自相关，再沿时间做一次差分。
:::

<p class="nb-label">In [2]</p>

```python
r1, r2 = acf(series,1), acf(series,2)
pacf2 = (r2-r1*r1)/(1-r1*r1)
differences = [y-x for x,y in zip(series,series[1:])]
assert sum(differences) == series[-1]-series[0]
print(f"二阶偏自相关 {pacf2:.6f}  差分均值 {mean(differences):.6f}")
```

```text
二阶偏自相关 -0.838793  差分均值 0.133333
```

::: v-pre
## 3. 从最后一个观测出发预测多步

另设一个参数已知的平稳 AR(1) 模型。计算预测均值和误差标准差，比较它们的长期极限。
:::

<p class="nb-label">In [3]</p>

```python
level, phi, sigma = 45, 0.75, 2


def forecast(last, h):
    center = level + phi**h*(last-level)
    sd = sigma*sqrt(sum(phi**(2*j) for j in range(h)))
    return center, sd


frames, path = [], []
for h in [1, 2, 4, 8, 16]:
    y, sd = forecast(series[-1],h)
    path.append((h,y,sd))
    print(f"步数 {h:2}  预测 {y:.5f}  误差标准差 {sd:.5f}")
    frames.append(dict(cells=[["步数", str(h)], ["预测均值", f"{y:.4f}"],
                              ["起点权重", f"{phi**h:.4f}"], ["误差标准差", f"{sd:.4f}"]],
                       caption=f"向前预测 {h} 步，最后一次观测的偏差还剩 {phi**h:.2%}。"))
```

```text
步数  1  预测 44.25000  误差标准差 2.00000
步数  2  预测 44.43750  误差标准差 2.50000
步数  4  预测 44.68359  误差标准差 2.86837
步数  8  预测 44.89989  误差标准差 3.00852
步数 16  预测 44.98998  误差标准差 3.02356
```

::: v-pre
## 4. 只用过去的窗口拟合一条直线

每次将前一项当作输入、后一项当作响应。只把截至当前时刻已知的数送进拟合函数。
:::

<p class="nb-label">In [4]</p>

```python
def fit_one(xs):
    x, y = xs[:-1], xs[1:]
    mx, my = mean(x), mean(y)
    slope = sum((u-mx)*(v-my) for u,v in zip(x,y))/sum((u-mx)**2 for u in x)
    return my+slope*(xs[-1]-mx)


rows = []
for t in range(8,len(series)):
    past = series[:t]
    rows.append((t+1,series[t],past[-1],fit_one(past)))
for t, actual, naive, pred in rows:
    print(f"窗口 {t:2}  真值 {actual}  沿用 {naive}  拟合 {pred:.3f}")
```

```text
窗口  9  真值 43  沿用 41  拟合 42.000
窗口 10  真值 46  沿用 43  拟合 43.560
窗口 11  真值 49  沿用 46  拟合 45.569
窗口 12  真值 48  沿用 49  拟合 48.174
窗口 13  真值 45  沿用 48  拟合 47.441
窗口 14  真值 43  沿用 45  拟合 45.215
窗口 15  真值 42  沿用 43  拟合 43.887
窗口 16  真值 44  沿用 42  拟合 43.065
```

::: v-pre
## 5. 在完全相同的八个时点上比较

用平均绝对误差比较一步预测，和上面的已知参数模型分开解读。
:::

<p class="nb-label">In [5]</p>

```python
for col, label in [(2,"沿用上一项"), (3,"滚动拟合")]:
    errors = [row[1]-row[col] for row in rows]
    print(f"{label}  MAE {mean(map(abs,errors)):.5f}  平均误差 {mean(errors):.5f}")
assert isclose(acf(series,0),1)
```

```text
沿用上一项  MAE 2.12500  平均误差 0.37500
滚动拟合  MAE 1.81543  平均误差 0.13608
```

[返回《时间序列》](/math-for-llms/time-series) · [全书目录](/math-for-llms/)
