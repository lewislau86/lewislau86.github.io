---
title: "贝叶斯推断（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/bayesian-inference) · <a href="/math-for-llms/notebooks/bayesian-inference.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/bayesian-inference.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 贝叶斯推断

[返回中文讲义](/math-for-llms/bayesian-inference) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 把先验和计数合并

甲乙起初各加一份。先合并两个小批次，再与一次更新比较。
:::

<p class="nb-label">In [1]</p>

```python
from math import comb, prod, isclose


def update(a, b, k, n):
    assert 0 <= k <= n and min(a,b) > 0
    return a+k, b+n-k


n, k = 20, 16
a, b = update(1,1,k,n)
assert update(*update(1,1,7,10),9,10) == (a,b)
mu = a/(a+b)
mode = (a-1)/(a+b-2)
print(f"后验 Beta({a}, {b})  均值 {mu:.6f}  众数 {mode:.6f}")
```

```text
后验 Beta(17, 5)  均值 0.772727  众数 0.800000
```

::: v-pre
## 2. 不改观测，改变先验的分量

从均匀先验切换到均值固定为 0.6 的一组先验，观察后验平均怎样向先验靠拢。
:::

<p class="nb-label">In [2]</p>

```python
frames = []
for x, y in [(1,1), (3,2), (6,4), (12,8), (60,40)]:
    u, v = update(x,y,k,n)
    center = u/(u+v)
    weight = n/(n+x+y)
    assert isclose(center,weight*k/n+(1-weight)*x/(x+y))
    print(f"先验 ({x}, {y})  数据权重 {weight:.4f}  后验均值 {center:.6f}")
    frames.append(dict(cells=[["先验参数", f"({x}, {y})"], ["先验均值", f"{x/(x+y):.2f}"],
                              ["数据权重", f"{weight:.2%}"], ["后验均值", f"{center:.5f}"]],
                       caption=f"先验总量 {x+y}，观测总量 {n}，下次为甲的预测概率是 {center:.2%}。"))
```

```text
先验 (1, 1)  数据权重 0.9091  后验均值 0.772727
先验 (3, 2)  数据权重 0.8000  后验均值 0.760000
先验 (6, 4)  数据权重 0.6667  后验均值 0.733333
先验 (12, 8)  数据权重 0.5000  后验均值 0.700000
先验 (60, 40)  数据权重 0.1667  后验均值 0.633333
```

::: v-pre
## 3. 用二项尾和算后验区间

这里的形状参数都是正整数。用累积分布的单调性做二分查找。
:::

<p class="nb-label">In [3]</p>

```python
def cdf(t):
    m = a+b-1
    return sum(comb(m,j)*t**j*(1-t)**(m-j) for j in range(a,m+1))


def quantile(q):
    lo, hi = 0.0, 1.0
    for _ in range(55):
        mid = (lo+hi)/2
        if cdf(mid) < q:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


left, right = quantile(0.025), quantile(0.975)
print(f"等尾区间 [{left:.6f}, {right:.6f}]  高于 0.6 的概率 {1-cdf(0.6):.6f}")
assert isclose(cdf(right)-cdf(left),0.95)
```

```text
等尾区间 [0.580934, 0.917824]  高于 0.6 的概率 0.963044
```

::: v-pre
## 4. 未来四次的预测

四次抽样共享同一个未知概率。比较积分预测和直接代入后验均值的预测。
:::

<p class="nb-label">In [4]</p>

```python
def rising(x, m):
    return prod(range(x,x+m))


def predict(m, j):
    return comb(m,j)*rising(a,j)*rising(b,m-j)/rising(a+b,m)


pred = [predict(4,j) for j in range(5)]
plug = [comb(4,j)*mu**j*(1-mu)**(4-j) for j in range(5)]
assert isclose(sum(pred),1) and isclose(sum(plug),1)
for j in range(5):
    print(f"甲 {j} 次  积分 {pred[j]:.6f}  代入 {plug[j]:.6f}")
```

```text
甲 0 次  积分 0.005534  代入 0.002668
甲 1 次  积分 0.047036  代入 0.036285
甲 2 次  积分 0.181423  代入 0.185054
甲 3 次  积分 0.383004  代入 0.419456
甲 4 次  积分 0.383004  代入 0.356537
```

::: v-pre
## 5. 固定概率模型和均匀先验模型

两边都计算恰好十六次的计数概率，贝叶斯因子的分子取均匀先验模型。
:::

<p class="nb-label">In [5]</p>

```python
fixed = comb(n,k)*0.6**k*0.4**(n-k)
evidence = 1/(n+1)
print(f"固定模型 {fixed:.6f}  均匀先验模型 {evidence:.6f}  贝叶斯因子 {evidence/fixed:.6f}")
```

```text
固定模型 0.034991  均匀先验模型 0.047619  贝叶斯因子 1.360902
```

[返回《贝叶斯推断》](/math-for-llms/bayesian-inference) · [全书目录](/math-for-llms/)
