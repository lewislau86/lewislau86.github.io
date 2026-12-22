---
title: "集中不等式（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/concentration-inequalities) · <a href="/math-for-llms/notebooks/concentration-inequalities.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/concentration-inequalities.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 集中不等式

[返回中文讲义](/math-for-llms/concentration-inequalities) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 用二项分布精确计算尾概率

从相同前缀独立重采样 100 次。把恰好 75 次也算入右尾，使用整数权重避免阈值舍入。
:::

<p class="nb-label">In [1]</p>

```python
from math import ceil, comb, exp, log

def tail(n, k):
    return sum(comb(n, j)*3**j*2**(n-j) for j in range(k, n+1))/5**n


p, threshold = 0.6, 0.75
eps = threshold-p
print(f"至少 75 次 {tail(100,75):.8f}  超过 75 次 {tail(100,76):.8f}")
```

```text
至少 75 次 0.00118900  超过 75 次 0.00056154
```

::: v-pre
## 2. 只用均值和方差

用非负的样本频率做马尔可夫界，再对偏离均值的平方应用同一个不等式。
:::

<p class="nb-label">In [2]</p>

```python
n = 100
sigma2 = p*(1-p)
markov = p/threshold
cheb = sigma2/(n*eps**2)
print(f"马尔可夫 {markov:.8f}  切比雪夫 {cheb:.8f}")
```

```text
马尔可夫 0.80000000  切比雪夫 0.10666667
```

::: v-pre
## 3. 比较三个指数上界

固定同一个单侧事件。切比雪夫给出的双侧界也能覆盖这条右尾。
:::

<p class="nb-label">In [3]</p>

```python
def divergence(q, p):
    return q*log(q/p)+(1-q)*log((1-q)/(1-p))


def bounds(n):
    hoeffding = exp(-2*n*eps**2)
    bernstein = exp(-n*eps**2/(2*sigma2+2*eps/3))
    chernoff = exp(-n*divergence(threshold, p))
    return hoeffding, bernstein, chernoff


hoeff, bern, chern = bounds(n)
print(f"霍夫丁 {hoeff:.8f}  伯恩斯坦 {bern:.8f}  切尔诺夫 {chern:.8f}")
```

```text
霍夫丁 0.01110900  伯恩斯坦 0.02066507  切尔诺夫 0.00683516
```

::: v-pre
## 4. 增加独立抽样次数

只用 4 的倍数，确保 75% 对应整数。先猜样本翻倍后精确尾概率是否也只缩小一半。
:::

<p class="nb-label">In [4]</p>

```python
frames, rows = [], []
for m in (20, 40, 80, 100, 200):
    k = 3*m//4
    true = tail(m, k)
    h, b, c = bounds(m)
    assert 0 < true <= min(h, b, c, sigma2/(m*eps**2))
    rows.append((m, true, h, c))
    print(f"n={m}  精确 {true:.8f}  霍夫丁 {h:.8f}")
    frames.append(dict(cells=[["抽样数", str(m)], ["精确概率", f"{true:.3g}"],
                              ["霍夫丁界", f"{h:.3g}"], ["切尔诺夫界", f"{c:.3g}"]],
                       caption=f"独立抽样 {m} 次，右尾从 {k} 次甲开始，霍夫丁界约为真值的 {h/true:.2f} 倍。"))
```

```text
n=20  精确 0.12559897  霍夫丁 0.40656966
n=40  精确 0.03522248  霍夫丁 0.16529889
n=80  精确 0.00356130  霍夫丁 0.02732372
n=100  精确 0.00118900  霍夫丁 0.01110900
n=200  精确 0.00000590  霍夫丁 0.00012341
```

::: v-pre
## 5. 同时检查多个预先固定的前缀

改成双侧误差不超过 0.05，所有前缀的总失败概率预算为 0.05。输出每个前缀的充分样本数。
:::

<p class="nb-label">In [5]</p>

```python
tol, delta = 0.05, 0.05
for size in [1, 10, 100]:
    minimum = ceil(log(2*size/delta)/(2*tol**2))
    assert 2*size*exp(-2*minimum*tol**2) <= delta
    print(f"前缀数 {size}  每个前缀至少取 {minimum} 次可满足该界")
```

```text
前缀数 1  每个前缀至少取 738 次可满足该界
前缀数 10  每个前缀至少取 1199 次可满足该界
前缀数 100  每个前缀至少取 1659 次可满足该界
```

[返回《集中不等式》](/math-for-llms/concentration-inequalities) · [全书目录](/math-for-llms/)
