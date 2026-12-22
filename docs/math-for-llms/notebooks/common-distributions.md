---
title: "常见分布（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/common-distributions) · <a href="/math-for-llms/notebooks/common-distributions.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/common-distributions.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 常见分布

[返回中文讲义](/math-for-llms/common-distributions) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 独立重复四次

每次都从同一个前缀重新采样。先猜恰好出现两次甲有多少种顺序。
:::

<p class="nb-label">In [1]</p>

```python
from math import comb, exp, factorial, isclose, log, sqrt

def binomial(n, k, p):
    return comb(n, k)*p**k*(1-p)**(n-k)


p, n = 0.6, 4
counts = [binomial(n, k, p) for k in range(n+1)]
print("甲出现 0 到 4 次", *(f"{x:.4f}" for x in counts))
assert isclose(sum(counts), 1)
```

```text
甲出现 0 到 4 次 0.0256 0.1536 0.3456 0.3456 0.1296
```

::: v-pre
## 2. 对照类别得分与概率

从一对得分产生甲乙概率。先把两个得分都加 1000，检验整体平移。
:::

<p class="nb-label">In [2]</p>

```python
def softmax(scores):
    z = [exp(x-max(scores)) for x in scores]
    return [v/sum(z) for v in z]


for shift in (0, 1000):
    a, b = softmax([log(3)+shift, log(2)+shift])
    print(f"平移 {shift}  甲 {a:.6f}  乙 {b:.6f}")
    assert isclose(a, p)
```

```text
平移 0  甲 0.600000  乙 0.400000
平移 1000  甲 0.600000  乙 0.400000
```

::: v-pre
## 3. 固定期望次数，让稀有事件越来越稀有

改变试验次数，同时令每次发生概率为 2/n。比较没有发生和恰好两次的概率。
:::

<p class="nb-label">In [3]</p>

```python
def poisson(k, rate):
    return exp(-rate)*rate**k/factorial(k)


rate = 2
frames, comparisons = [], []
for m in [4, 10, 25, 100, 1000]:
    zero, two = [binomial(m, k, rate/m) for k in (0, 2)]
    target = poisson(2, rate)
    comparisons.append((m, zero, two))
    print(f"n={m}  零次 {zero:.6f}  两次 {two:.6f}")
    frames.append(dict(cells=[["试验次数", str(m)], ["事件概率", f"{rate/m:g}"],
                              ["二项两次", f"{two:.6f}"], ["泊松两次", f"{target:.6f}"]],
                       caption=f"期望次数固定为 {rate}，恰好两次的概率相差 {abs(two-target):.6f}。"))
print(f"泊松极限  零次 {poisson(0,rate):.6f}  两次 {target:.6f}")
```

```text
n=4  零次 0.062500  两次 0.375000
n=10  零次 0.107374  两次 0.301990
n=25  零次 0.124364  两次 0.282112
n=100  零次 0.132620  两次 0.273414
n=1000  零次 0.135065  两次 0.270942
泊松极限  零次 0.135335  两次 0.270671
```

::: v-pre
## 4. 用四次观察更新未知概率

假设这次并不知道甲的真实概率。从均匀先验开始，依次看到甲甲乙甲。
:::

<p class="nb-label">In [4]</p>

```python
alpha, beta = 1, 1
for token in "甲甲乙甲":
    alpha += int(token == "甲")
    beta += int(token == "乙")
    print(f"看到{token}  Beta({alpha},{beta})  下次甲 {alpha/(alpha+beta):.6f}")
assert (alpha, beta) == (4, 2)
```

```text
看到甲  Beta(2,1)  下次甲 0.666667
看到甲  Beta(3,1)  下次甲 0.750000
看到乙  Beta(3,2)  下次甲 0.600000
看到甲  Beta(4,2)  下次甲 0.666667
```

::: v-pre
## 5. 从计数分布读均值和标准差

用枚举核对二项公式，再看首次出现甲要等超过四次的概率。
:::

<p class="nb-label">In [5]</p>

```python
mean = sum(k*x for k, x in enumerate(counts))
variance = sum((k-mean)**2*x for k, x in enumerate(counts))
assert isclose(mean, n*p) and isclose(variance, n*p*(1-p))
print(f"均值 {mean:.2f}  标准差 {sqrt(variance):.6f}  等待超过四次 {counts[0]:.4f}")
```

```text
均值 2.40  标准差 0.979796  等待超过四次 0.0256
```

[返回《常见分布》](/math-for-llms/common-distributions) · [全书目录](/math-for-llms/)
