---
title: "假设检验（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/hypothesis-testing) · <a href="/math-for-llms/notebooks/hypothesis-testing.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/hypothesis-testing.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 假设检验

[返回中文讲义](/math-for-llms/hypothesis-testing) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 固定方向，计算一次右尾概率

旧规则给甲的概率为 0.6。事先约定只检测上升，且固定观察 20 次。
:::

<p class="nb-label">In [1]</p>

```python
from math import comb, isclose


n, observed, p0, alpha = 20, 16, 0.6, 0.05


def mass(n, j, p):
    return comb(n,j)*p**j*(1-p)**(n-j)


def tail(n, k, p):
    return sum(mass(n,j,p) for j in range(k,n+1))


pvalue = tail(n, observed, p0)
print(f"恰好 {observed} 次 {mass(n,observed,p0):.6f}  至少 {observed} 次 {pvalue:.6f}")
```

```text
恰好 16 次 0.034991  至少 16 次 0.050952
```

::: v-pre
## 2. 逐个移动拒绝门槛

把门槛向右推一次，比较误报和检出率。备择情形暂取真实概率 0.8。
:::

<p class="nb-label">In [2]</p>

```python
def critical(size, level):
    return next(k for k in range(size+2) if tail(size,k,p0) <= level)


cut = critical(n, alpha)
size = tail(n, cut, p0)
power = tail(n, cut, 0.8)
frames = []
for k in range(14,19):
    false_alarm, detect = tail(n,k,p0), tail(n,k,0.8)
    print(f"门槛 {k}  误报 {false_alarm:.6f}  检出 {detect:.6f}")
    frames.append(dict(cells=[["至少出现", f"{k} 次"], ["误报率", f"{false_alarm:.2%}"],
                              ["检出率", f"{detect:.2%}"], ["漏报率", f"{1-detect:.2%}"]],
                       caption=f"把门槛定为 {k}，观测到 {observed} 次时会{'拒绝' if observed>=k else '不拒绝'}原假设。"))
assert size <= alpha < tail(n,cut-1,p0)
```

```text
门槛 14  误报 0.250011  检出 0.913307
门槛 15  误报 0.125599  检出 0.804208
门槛 16  误报 0.050952  检出 0.629648
门槛 17  误报 0.015961  检出 0.411449
门槛 18  误报 0.003611  检出 0.206085
```

::: v-pre
## 3. 事先规划样本量

固定两种概率和显著性水平，枚举第一次达到八成检出率的样本量。
:::

<p class="nb-label">In [3]</p>

```python
def plan(m):
    k = critical(m, alpha)
    return m, k, tail(m,k,p0), tail(m,k,0.8)


first = next(m for m in range(1,151) if plan(m)[3] >= 0.8)
for m in [first-1, first, first+1]:
    m, k, a, b = plan(m)
    print(f"样本 {m}  门槛 {k}  误报 {a:.6f}  检出 {b:.6f}")
```

```text
样本 35  门槛 27  误报 0.025953  检出 0.745012
样本 36  门槛 27  误报 0.044897  检出 0.832420
样本 37  门槛 28  误报 0.034794  检出 0.809111
```

::: v-pre
## 4. 同时查看二十个独立前缀

全部前缀都符合原假设时，比较用实际误报率和标称上限计算的结果。
:::

<p class="nb-label">In [4]</p>

```python
m = 20
adjusted = critical(n, alpha/m)
print(f"至少一次误报 {1-(1-size)**m:.6f}  若单项恰为 5% 则为 {1-(1-alpha)**m:.6f}")
print(f"校正后门槛 {adjusted}  联合上界 {m*tail(n,adjusted,p0):.6f}")
```

```text
至少一次误报 0.275156  若单项恰为 5% 则为 0.641514
校正后门槛 19  联合上界 0.010481
```

::: v-pre
## 5. 两个模型在同一组题上作答

只数一方答对的题目。在零假设下，十道有分歧的题里每一方等可能获胜。
:::

<p class="nb-label">In [5]</p>

```python
both, only_new, only_old, neither = 8, 8, 2, 2
pairs = both+only_new+only_old+neither
different = only_new+only_old
paired = tail(different,only_new,0.5)
print(f"新旧差值 {(only_new-only_old)/pairs:.1%}  分歧 {different}  单侧概率 {paired:.6f}")
assert isclose(paired,56/1024)
```

```text
新旧差值 30.0%  分歧 10  单侧概率 0.054688
```

[返回《假设检验》](/math-for-llms/hypothesis-testing) · [全书目录](/math-for-llms/)
