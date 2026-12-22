---
title: "链式法则与反向传播（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/backpropagation) · <a href="/math-for-llms/notebooks/backpropagation.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/backpropagation.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 链式法则与反向传播

[返回中文讲义](/math-for-llms/backpropagation) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 同一个上下文，两次观察

第一次接甲，第二次接乙。固定相同的输入，观察两条损失谁更大。
:::

<p class="nb-label">In [1]</p>

```python
from math import exp, log1p, isclose


def softplus(x):
    return max(x, 0) + log1p(exp(-abs(x)))


def objective(w, b):
    g = 2*w + b
    return (softplus(-g) + softplus(g))/2


w, b = 1.0, -1.0
g = 2*w+b
p = exp(-softplus(-g))
left, right = softplus(-g), softplus(g)
print(f"甲 {left:.6f}  乙 {right:.6f}  均值 {objective(w,b):.6f}")
```

```text
甲 0.313262  乙 1.313262  均值 0.813262
```

::: v-pre
## 2. 从均值往回走

每个分支先乘 1/2，再把到达同一个分差的贡献加在一起。
:::

<p class="nb-label">In [2]</p>

```python
from_a = (p-1)/2
from_b = p/2
dg = from_a + from_b
dw, db = 2*dg, dg
print(f"甲回传 {from_a:.6f}  乙回传 {from_b:.6f}  合计 {dg:.6f}")
print(f"权重梯度 {dw:.6f}  偏置梯度 {db:.6f}")
trace = [
    ("均值", "起点", 1.0, "均值对自身的导数为 1。"),
    ("拆分", "每条损失", 0.5, "两条记录各占一半，两条边都要乘 0.5。"),
    ("甲分支", "分差贡献", from_a, "甲希望增加分差，给出负的贡献。"),
    ("乙分支", "分差贡献", from_b, "乙希望减小分差，正的贡献更大。"),
    ("共享分差", "合计", dg, "相加后才知道整批的更新方向。"),
    ("到参数", "权重梯度", dw, f"输入为 2，权重梯度是偏置梯度 {db:.6f} 的两倍。"),
]
frames = [dict(cells=[["回传位置", name], ["局部结果", key], ["数值", f"{val:.6f}"],
                      ["进度", f"{i}/{len(trace)}"]], caption=note)
          for i, (name, key, val, note) in enumerate(trace, 1)]
```

```text
甲回传 -0.134471  乙回传 0.365529  合计 0.231059
权重梯度 0.462117  偏置梯度 0.231059
```

::: v-pre
## 3. 让差分揪出一次覆盖写入

故意只保留最后一条分支，比较它和完整梯度各离数值导数多远。
:::

<p class="nb-label">In [3]</p>

```python
h = 1e-5
num_w = (objective(w+h,b)-objective(w-h,b))/(2*h)
num_b = (objective(w,b+h)-objective(w,b-h))/(2*h)
print(f"差分 ({num_w:.6f}, {num_b:.6f})")
print(f"只留乙 ({2*from_b:.6f}, {from_b:.6f})")
assert isclose(dw, num_w) and isclose(db, num_b)
```

```text
差分 (0.462117, 0.231059)
只留乙 (0.731059, 0.365529)
```

::: v-pre
## 4. 两种目标下，同一步会怎样

按整批梯度下降一步。先猜甲的损失能否也下降。
:::

<p class="nb-label">In [4]</p>

```python
rate = 0.1
new_w, new_b = w-rate*dw, b-rate*db
new_g = 2*new_w+new_b
print(f"分差 {new_g:.6f}  甲 {softplus(-new_g):.6f}  均值 {objective(new_w,new_b):.6f}")
assert objective(new_w, new_b) < objective(w, b) and softplus(-new_g) > left
```

```text
分差 0.884471  甲 0.345667  均值 0.787903
```

::: v-pre
## 5. 重复相乘的尺度

让标量链每层都有同一个局部导数，观察深度翻倍的影响。
:::

<p class="nb-label">In [5]</p>

```python
for depth in (5, 10, 20):
    print(f"{depth} 层  乘 0.8 得 {0.8**depth:.6f}  乘 1.2 得 {1.2**depth:.6f}")
```

```text
5 层  乘 0.8 得 0.327680  乘 1.2 得 2.488320
10 层  乘 0.8 得 0.107374  乘 1.2 得 6.191736
20 层  乘 0.8 得 0.011529  乘 1.2 得 38.337600
```

[返回《链式法则与反向传播》](/math-for-llms/backpropagation) · [全书目录](/math-for-llms/)
