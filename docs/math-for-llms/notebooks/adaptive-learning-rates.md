---
title: "自适应学习率（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/adaptive-learning-rates) · <a href="/math-for-llms/notebooks/adaptive-learning-rates.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/adaptive-learning-rates.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 自适应学习率

[返回中文讲义](/math-for-llms/adaptive-learning-rates) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 同一个学习率下的两个坐标

起点是原点，目标为 (2,1)。对照普通梯度下降和按历史平方缩放的第一步。
:::

<p class="nb-label">In [1]</p>

```python
from math import sqrt, isclose

eta, eps = 0.1, 1e-8
g0 = (-2, -9)
for g in g0:
    print(f"梯度 {g}  普通位移 {-eta*g:.6f}  归一化位移 {-eta*g/(abs(g)+eps):.6f}")
```

```text
梯度 -2  普通位移 0.200000  归一化位移 0.100000
梯度 -9  普通位移 0.900000  归一化位移 0.100000
```

::: v-pre
## 2. 固定梯度流，比较两种分母

前三步是小梯度，第四步出现一次尖峰。观察过去的尖峰在两种算法里保留多久。
:::

<p class="nb-label">In [2]</p>

```python
stream = [1, 1, 1, 8, 1, 1, 1, 1]
acc = rms = 0
scales = []
for k, g in enumerate(stream, 1):
    acc += g*g
    rms = 0.5*rms+0.5*g*g
    a = eta/(sqrt(acc)+eps)
    r = eta/(sqrt(rms)+eps)
    scales.append((k, a, r))
    print(f"步 {k}  AdaGrad 系数 {a:.6f}  RMSProp 系数 {r:.6f}")
```

```text
步 1  AdaGrad 系数 0.100000  RMSProp 系数 0.141421
步 2  AdaGrad 系数 0.070711  RMSProp 系数 0.115470
步 3  AdaGrad 系数 0.057735  RMSProp 系数 0.106904
步 4  AdaGrad 系数 0.012217  RMSProp 系数 0.017558
步 5  AdaGrad 系数 0.012127  RMSProp 系数 0.024457
步 6  AdaGrad 系数 0.012039  RMSProp 系数 0.033597
步 7  AdaGrad 系数 0.011952  RMSProp 系数 0.045039
步 8  AdaGrad 系数 0.011868  RMSProp 系数 0.058076
```

::: v-pre
## 3. 在一条换向的梯度序列上计算 Adam

故意使用较短的记忆时间，方便观察方向翻转。每次返回下一步需要的原始状态。
:::

<p class="nb-label">In [3]</p>

```python
def adam(g, m, v, k, b1=0.8, b2=0.9):
    m = b1*m+(1-b1)*g
    v = b2*v+(1-b2)*g*g
    mh, vh = m/(1-b1**k), v/(1-b2**k)
    return m, v, -eta*mh/(sqrt(vh)+eps)


m = v = 0.0
frames, changes = [], []
for k, g in enumerate([2, 2, 2, -2, -2, -2, -2], 1):
    m, v, dx = adam(g, m, v, k)
    changes.append((k, g, m, dx))
    print(f"步 {k}  梯度 {g:2}  一阶矩 {m:.5f}  位移 {dx:+.6f}")
    frames.append(dict(cells=[["更新次数", str(k)], ["当前梯度", str(g)],
                              ["一阶矩", f"{m:.4f}"], ["实际位移", f"{dx:+.5f}"]],
                       caption=f"第 {k} 步，参数向{'正' if dx>0 else '负'}方向移动，当前梯度为 {g}。"))
```

```text
步 1  梯度  2  一阶矩 0.40000  位移 -0.100000
步 2  梯度  2  一阶矩 0.72000  位移 -0.100000
步 3  梯度  2  一阶矩 0.97600  位移 -0.100000
步 4  梯度 -2  一阶矩 0.38080  位移 -0.032249
步 5  梯度 -2  一阶矩 -0.09536  位移 +0.007092
步 6  梯度 -2  一阶矩 -0.47629  位移 +0.032275
步 7  梯度 -2  一阶矩 -0.78103  位移 +0.049414
```

::: v-pre
## 4. 常量梯度下核对偏差修正

若梯度始终为 2，修正后的均值应为 2，二阶原点矩应为 4。
:::

<p class="nb-label">In [4]</p>

```python
m = v = 0.0
for k in range(1, 9):
    m, v, dx = adam(2, m, v, k)
    assert isclose(m/(1-0.8**k), 2) and isclose(v/(1-0.9**k), 4)
print(f"第八步  原始一阶矩 {m:.6f}  修正后 {m/(1-0.8**8):.6f}")
```

```text
第八步  原始一阶矩 1.664456  修正后 2.000000
```

::: v-pre
## 5. 回到二维目标

两个坐标各自维护一对状态。检查纵坐标越过目标后，动量还会把它带多远。
:::

<p class="nb-label">In [5]</p>

```python
for target, factor in [(2, 1), (1, 9)]:
    x = m = v = 0.0
    for k in range(1, 17):
        m, v, dx = adam(factor*(x-target), m, v, k)
        x += dx
    print(f"目标 {target}  第十六步坐标 {x:.6f}  末次位移 {dx:+.6f}")
```

```text
目标 2  第十六步坐标 1.486326  末次位移 +0.078925
目标 1  第十六步坐标 1.152611  末次位移 +0.011491
```

[返回《自适应学习率》](/math-for-llms/adaptive-learning-rates) · [全书目录](/math-for-llms/)
