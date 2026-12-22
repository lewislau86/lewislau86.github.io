---
title: "随机优化（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/stochastic-optimization) · <a href="/math-for-llms/notebooks/stochastic-optimization.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/stochastic-optimization.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 随机优化

[返回中文讲义](/math-for-llms/stochastic-optimization) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 从两条训练记录中抽取一条

只研究横坐标。两条记录的目标分别为 1 和 3，损失为平方误差的一半。
:::

<p class="nb-label">In [1]</p>

```python
from itertools import product
from statistics import mean, pvariance
from math import isclose

data = (1, 3)


def risk(x):
    return mean((x-a)**2/2 for a in data)


for x in (0, 2, 3):
    print(f"x={x}  风险 {risk(x):.2f}  单条梯度 {[x-a for a in data]}  均值 {x-2}")
```

```text
x=0  风险 2.50  单条梯度 [-1, -3]  均值 -2
x=2  风险 0.50  单条梯度 [1, -1]  均值 0
x=3  风险 1.00  单条梯度 [2, 0]  均值 1
```

::: v-pre
## 2. 精确枚举有放回的小批量

在同一个参数点比较不同批量的梯度方差。每一条有序抽样路径都等可能。
:::

<p class="nb-label">In [2]</p>

```python
def gradients(x, size):
    return [x-mean(batch) for batch in product(data, repeat=size)]


batch_rows = []
for size in [1, 2, 4, 8]:
    samples = gradients(2, size)
    v = pvariance(samples)
    batch_rows.append((size, v))
    assert mean(samples) == 0 and isclose(v, 1/size)
    print(f"批量 {size}  路径 {len(samples)}  梯度方差 {v:.3f}")
```

```text
批量 1  路径 2  梯度方差 1.000
批量 2  路径 4  梯度方差 0.500
批量 4  路径 16  梯度方差 0.250
批量 8  路径 256  梯度方差 0.125
```

::: v-pre
## 3. 有放回和不放回

把两条记录各看一次，再与独立抽两次比较。
:::

<p class="nb-label">In [3]</p>

```python
without = [2-mean(batch) for batch in [(1, 3), (3, 1)]]
print(f"不放回方差 {pvariance(without):g}  有放回方差 {pvariance(gradients(2,2)):g}")
```

```text
不放回方差 0  有放回方差 0.5
```

::: v-pre
## 4. 枚举八步随机更新

每一轮都把当前路径扩成两条。看期望参数与平均超额风险为何同时需要记录。
:::

<p class="nb-label">In [4]</p>

```python
rate = 0.5
positions = [0.0]
rows, frames = [], []
for k in range(9):
    error = mean((x-2)**2 for x in positions)
    avg = mean(positions)
    rows.append((k, avg, error/2))
    assert isclose(error, 4*0.25**k+(1-0.25**k)/3)
    print(f"步 {k}  平均参数 {avg:.5f}  平均超额风险 {error/2:.6f}")
    frames.append(dict(cells=[["步数", str(k)], ["路径数", str(len(positions))],
                              ["平均参数", f"{avg:.4f}"], ["超额风险", f"{error/2:.5f}"]],
                       caption=f"第 {k} 步，参数的总体方差为 {pvariance(positions):.5f}。"))
    positions = [x-rate*(x-a) for x in positions for a in data]
```

```text
步 0  平均参数 0.00000  平均超额风险 2.000000
步 1  平均参数 1.00000  平均超额风险 0.625000
步 2  平均参数 1.50000  平均超额风险 0.281250
步 3  平均参数 1.75000  平均超额风险 0.195312
步 4  平均参数 1.87500  平均超额风险 0.173828
步 5  平均参数 1.93750  平均超额风险 0.168457
步 6  平均参数 1.96875  平均超额风险 0.167114
步 7  平均参数 1.98438  平均超额风险 0.166779
步 8  平均参数 1.99219  平均超额风险 0.166695
```

::: v-pre
## 5. 同一组八步路径换成递减步长

比较相同抽样预算下的精确平均，不引入随机种子。递减步长取 1/k。
:::

<p class="nb-label">In [5]</p>

```python
plans = list(product(data, repeat=8))
for name in ["常数", "递减"]:
    values = []
    for plan in plans:
        x = 0
        for k, a in enumerate(plan, 1):
            eta = rate if name == "常数" else 1/k
            x -= eta*(x-a)
        values.append(risk(x)-risk(2))
    print(f"{name}  平均 {mean(values):.6f}  范围 [{min(values):.6f}, {max(values):.6f}]")
assert isclose(mean(values), 1/16)
```

```text
常数  平均 0.166695  范围 [0.000008, 0.503914]
递减  平均 0.062500  范围 [0.000000, 0.500000]
```

[返回《随机优化》](/math-for-llms/stochastic-optimization) · [全书目录](/math-for-llms/)
