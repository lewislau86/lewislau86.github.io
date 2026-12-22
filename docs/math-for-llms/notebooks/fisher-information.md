---
title: "费舍尔信息（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/fisher-information) · <a href="/math-for-llms/notebooks/fisher-information.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/fisher-information.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 费舍尔信息

[返回中文讲义](/math-for-llms/fisher-information) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 两种结果的得分

在模型自身的分布下抽样。为什么两种得分平均后是零，平方平均却很大？
:::

<p class="nb-label">In [1]</p>

```python
from math import log, log1p, exp, isclose

p = 0.6
scores = [1/p, -1/(1-p)]
average = p*scores[0]+(1-p)*scores[1]
info = p*scores[0]**2+(1-p)*scores[1]**2
assert isclose(average, 0, abs_tol=1e-12)
assert isclose(info, 1/(p*(1-p)))
print(f"得分 {scores[0]:+.6f}，{scores[1]:+.6f}，信息 {info:.6f}")
```

```text
得分 +1.666667，-2.500000，信息 4.166667
```

::: v-pre
## 2. 在同一点比较三种量

数据中甲的频率为 0.8，模型仍给甲 0.6。换到对数几率坐标再比较。
:::

<p class="nb-label">In [2]</p>

```python
freq = 16/20
jac = p*(1-p)
empirical = freq*(1-p)**2+(1-freq)*p**2
observed = jac
expected = info*jac**2
print(f"对数几率：期望 {expected:.6f}，观测 {observed:.6f}，经验 {empirical:.6f}")
print(f"概率坐标：观测 {freq/p**2+(1-freq)/(1-p)**2:.6f}")
```

```text
对数几率：期望 0.240000，观测 0.240000，经验 0.200000
概率坐标：观测 3.472222
```

::: v-pre
## 3. 缩小概率改变量

固定起点，逐次缩短步长。比较精确 KL 和只保留二次项的近似。
:::

<p class="nb-label">In [3]</p>

```python
def divergence(p, d):
    return -p*log1p(d/p)-(1-p)*log1p(-d/(1-p))

frames, records = [], []
for d in [0.2, 0.1, 0.05, 0.02, 0.01]:
    exact = divergence(p, d)
    approx = info*d*d/2
    relative = abs(approx/exact-1)
    records.append((d, exact, approx, relative))
    print(f"步长 {d:.2f}：KL {exact:.7f}，二次项 {approx:.7f}，相对误差 {relative:.2%}")
    frames.append(dict(cells=[["概率步长", f"{d:.2f}"], ["实际 KL", f"{exact:.7f}"],
                              ["二次项", f"{approx:.7f}"], ["相对误差", f"{relative:.2%}"]],
                       caption=f"从 {p:.2f} 走到 {p+d:.2f}。两倍 KL 除以步长平方为 {2*exact/d**2:.5f}，与起点信息 {info:.5f} 比较。"))
for start in (0.60, 0.98):
    print(f"起点 {start:.2f}，增加一个百分点：KL {divergence(start, 0.01):.7f} nat")
```

```text
步长 0.20：KL 0.1046496，二次项 0.0833333，相对误差 20.37%
步长 0.10：KL 0.0225824，二次项 0.0208333，相对误差 7.75%
步长 0.05：KL 0.0053869，二次项 0.0052083，相对误差 3.32%
步长 0.02：KL 0.0008434，二次项 0.0008333，相对误差 1.20%
步长 0.01：KL 0.0002095，二次项 0.0002083，相对误差 0.58%
起点 0.60，增加一个百分点：KL 0.0002095 nat
起点 0.98，增加一个百分点：KL 0.0039136 nat
```

::: v-pre
## 4. 多次独立观测

在模型正确的前提下，比较样本比例方差与无偏估计量的方差下界。
:::

<p class="nb-label">In [4]</p>

```python
n = 20
bound = 1/(n*info)
assert isclose(bound, p*(1-p)/n)
print(f"{n} 次独立观测：总信息 {n*info:.6f}，方差下界 {bound:.6f}")
```

```text
20 次独立观测：总信息 83.333333，方差下界 0.012000
```

::: v-pre
## 5. 两套坐标走同一个自然梯度方向

优化经验交叉熵。两种坐标的切向量对应，有限步长的实际终点会有差别。
:::

<p class="nb-label">In [5]</p>

```python
eta = 0.5
g_p = (p-freq)/jac
g_z = p-freq
dp = -g_p/info
dz = -g_z/expected
assert isclose(dp, jac*dz, abs_tol=1e-12)
z = log(p/(1-p))
direct = p+eta*dp
mapped = 1/(1+exp(-z-eta*dz))
print(f"概率方向 {dp:.6f}，对数几率方向 {dz:.6f}")
print(f"直接更新 {direct:.6f}，映回概率 {mapped:.6f}")
```

```text
概率方向 0.200000，对数几率方向 0.833333
直接更新 0.700000，映回概率 0.694689
```

[返回《费舍尔信息》](/math-for-llms/fisher-information) · [全书目录](/math-for-llms/)
