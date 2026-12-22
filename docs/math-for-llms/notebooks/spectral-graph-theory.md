---
title: "谱图理论（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/spectral-graph-theory) · <a href="/math-for-llms/notebooks/spectral-graph-theory.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/spectral-graph-theory.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 谱图理论

[返回中文讲义](/math-for-llms/spectral-graph-theory) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 用边差核对拉普拉斯能量

左组三篇标 1，右组三篇标负 1。先猜哪条边会贡献全部能量。
:::

<p class="nb-label">In [1]</p>

```python
from math import sqrt, exp, isclose, fsum

nodes = "ABCDEF"
edges = ["AB", "AC", "BC", "CD", "DE", "DF", "EF"]
pairs = [(nodes.index(a), nodes.index(b)) for a, b in edges]

def dot(x, y):
    return fsum(a*b for a, b in zip(x, y))

def apply(x, links):
    out = [0.0]*len(x)
    for i, j in links:
        out[i] += x[i]-x[j]
        out[j] += x[j]-x[i]
    return out

signal = [1, 1, 1, -1, -1, -1]
energy = dot(signal, apply(signal, pairs))
assert energy == sum((signal[i]-signal[j])**2 for i, j in pairs)
separate = [e for e in pairs if e != (2, 3)]
print(f"原图能量 {energy:.0f}，撤桥后 {dot(signal, apply(signal, separate)):.0f}")
print(f"分组向量的瑞利商 {energy/dot(signal, signal):.6f}")
```

```text
原图能量 4，撤桥后 0
分组向量的瑞利商 0.666667
```

::: v-pre
## 2. 从对称性构造六个正交方向

两个桥端的振幅由特征值决定。检查每个方向的残差及方向之间的内积。
:::

<p class="nb-label">In [2]</p>

```python
def unit(x):
    return [a/sqrt(dot(x, x)) for a in x]

def odd(lam):
    b = 1-lam
    return unit([1, 1, b, -b, -1, -1])

low, high = (5-sqrt(17))/2, (5+sqrt(17))/2
values = [0, low, 3, 3, 3, high]
modes = [unit([1]*6), odd(low), unit([1, -1, 0, 0, 0, 0]),
         unit([0, 0, 0, 0, 1, -1]), unit([1, 1, -2, -2, 1, 1]), odd(high)]
for i, (lam, u) in enumerate(zip(values, modes)):
    assert all(abs(a-lam*b) < 1e-12 for a, b in zip(apply(u, pairs), u))
    for j, v in enumerate(modes):
        assert abs(dot(u, v)-int(i == j)) < 1e-12
print("特征值", [round(v, 6) for v in values])
print("第二方向", [round(v, 6) for v in modes[1]])
```

```text
特征值 [0, 0.438447, 3, 3, 3, 4.561553]
第二方向 [0.464705, 0.464705, 0.260956, -0.260956, -0.464705, -0.464705]
```

::: v-pre
## 3. 由切分回到边界

按第二方向的符号分组。计算跨组边数与两边的体积，比较两种切分代价。
:::

<p class="nb-label">In [3]</p>

```python
group = {i for i, x in enumerate(modes[1]) if x > 0}
cut = sum((i in group) != (j in group) for i, j in pairs)
vol = sum(int(i in group)+int(j in group) for i, j in pairs)
other = 2*len(pairs)-vol
print("正半组", "".join(nodes[i] for i in sorted(group)))
print(f"跨组 {cut}，体积 {vol} 和 {other}，归一化割 {cut/vol+cut/other:.6f}")
```

```text
正半组 ABC
跨组 1，体积 7 和 7，归一化割 0.285714
```

::: v-pre
## 4. 图傅里叶变换

按六个正交方向投影，检查投影前后的平方和与能量。
:::

<p class="nb-label">In [4]</p>

```python
coef = [dot(signal, u) for u in modes]
assert isclose(dot(coef, coef), dot(signal, signal))
assert isclose(sum(lam*c*c for lam, c in zip(values, coef)), energy)
print("频率系数", [float(f"{c:.6f}") if abs(c) > 1e-12 else 0 for c in coef])
```

```text
频率系数 [0, 2.380733, 0, 0, 0, -0.576288]
```

::: v-pre
## 5. 沿边扩散

每个方向乘上对应的衰减因子。观察桥端 C 和外围 A 谁先接近零。
:::

<p class="nb-label">In [5]</p>

```python
def heat(t):
    scales = [c*exp(-t*lam) for c, lam in zip(coef, values)]
    return [dot(scales, col) for col in zip(*modes)]

frames = []
for t in [0, 0.25, 0.5, 1, 2, 4]:
    x = heat(t)
    e = dot(x, apply(x, pairs))
    assert abs(sum(x)-sum(signal)) < 1e-12
    print(f"时间 {t:g}：A {x[0]:.5f}，C {x[2]:.5f}，能量 {e:.5f}")
    frames.append(dict(cells=[["扩散时间", f"{t:g}"], ["A", f"{x[0]:.4f}"],
                              ["C", f"{x[2]:.4f}"], ["能量", f"{e:.4f}"]],
                       caption=f"时间 {t:g}，桥两端 C 与 D 相差 {x[2]-x[3]:.4f}，全图信号总和保持为零。"))
```

```text
时间 0：A 1.00000，C 1.00000，能量 4.00000
时间 0.25：A 0.95749，C 0.67785，能量 2.15070
时间 0.5：A 0.87768，C 0.53767，能量 1.61879
时间 1：A 0.71252，C 0.40470，能量 1.03414
时间 2：A 0.46031，C 0.25853，能量 0.43021
时间 4：A 0.19153，C 0.10755，能量 0.07448
```

[返回《谱图理论》](/math-for-llms/spectral-graph-theory) · [全书目录](/math-for-llms/)
