---
title: "学习率调度（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/learning-rate-schedules) · <a href="/math-for-llms/notebooks/learning-rate-schedules.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/learning-rate-schedules.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 学习率调度

[返回中文讲义](/math-for-llms/learning-rate-schedules) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 用更新编号生成学习率

从第 1 次更新开始编号。预热结束恰好到达峰值，末次恰好到达下限。
:::

<p class="nb-label">In [1]</p>

```python
from math import cos, pi, prod, isclose

def schedule(k, total=12, warm=3, peak=0.2, floor=0.02):
    if not (1 <= k <= total and 1 <= warm < total and 0 <= floor <= peak):
        raise ValueError("检查编号、预热长度和上下限")
    if k <= warm:
        return peak*k/warm
    progress = (k-warm)/(total-warm)
    return floor+(peak-floor)*(1+cos(pi*progress))/2


rates = [schedule(k) for k in range(1, 13)]
print("逐步学习率", *(f"{r:.4f}" for r in rates))
assert isclose(rates[2], 0.2) and isclose(rates[-1], 0.02)
```

```text
逐步学习率 0.0667 0.1333 0.2000 0.1946 0.1789 0.1550 0.1256 0.0944 0.0650 0.0411 0.0254 0.0200
```

::: v-pre
## 2. 把调度放回二维目标

横向和纵向的曲率相差九倍。观察同一个调度何时让纵向误差翻转。
:::

<p class="nb-label">In [2]</p>

```python
def train(rates, start=(0, 0)):
    x, y = start
    path = []
    for rate in rates:
        x -= rate*(x-2)
        y -= 9*rate*(y-1)
        path.append((x, y, ((x-2)**2+9*(y-1)**2)/2))
    return path


path = train(rates)
frames = []
for k, (rate, (x, y, val)) in enumerate(zip(rates, path), 1):
    print(f"步 {k:2}  学习率 {rate:.5f}  纵向因子 {1-9*rate:+.5f}  损失 {val:.6f}")
    frames.append(dict(cells=[["更新编号", str(k)], ["学习率", f"{rate:.5f}"],
                              ["纵向因子", f"{1-9*rate:+.4f}"], ["损失", f"{val:.5f}"]],
                       caption=f"第 {k} 次更新，纵向误差{'反号' if 9*rate>1 else '保持符号'}，横坐标为 {x:.5f}。"))
```

```text
步  1  学习率 0.06667  纵向因子 +0.40000  损失 2.462222
步  2  学习率 0.13333  纵向因子 -0.20000  损失 1.337402
步  3  学习率 0.20000  纵向因子 -0.80000  损失 0.855938
步  4  学习率 0.19457  纵向因子 -0.75115  损失 0.553701
步  5  学习率 0.17894  纵向因子 -0.61050  损失 0.370133
步  6  学习率 0.15500  纵向因子 -0.39500  损失 0.262122
步  7  学习率 0.12563  纵向因子 -0.13066  损失 0.199947
步  8  学习率 0.09437  纵向因子 +0.15066  损失 0.163981
步  9  学习率 0.06500  纵向因子 +0.41500  损失 0.143356
步 10  学习率 0.04106  纵向因子 +0.63050  损失 0.131826
步 11  学习率 0.02543  纵向因子 +0.77115  损失 0.125207
步 12  学习率 0.02000  纵向因子 +0.82000  损失 0.120249
```

::: v-pre
## 3. 核对误差乘积与顺序

把学习率顺序倒过来。对固定海森矩阵的二次目标，终点与中途损失分别怎样变化？
:::

<p class="nb-label">In [3]</p>

```python
reverse = train(rates[::-1])
for i, (h, target) in enumerate([(1, 2), (9, 1)]):
    error = -target*prod(1-h*r for r in rates)
    assert isclose(path[-1][i]-target, error, abs_tol=1e-12)
    assert isclose(path[-1][i], reverse[-1][i], abs_tol=1e-12)
for name, run in [("原顺序", path), ("倒顺序", reverse)]:
    print(f"{name}  第三步 {run[2][2]:.6f}  终点 {run[-1][2]:.6f}")
```

```text
原顺序  第三步 0.855938  终点 0.120249
倒顺序  第三步 2.392925  终点 0.120249
```

::: v-pre
## 4. 恢复训练要记住更新编号

在第五步保存模型。分别用原进度和重置进度恢复，核对最终损失。
:::

<p class="nb-label">In [4]</p>

```python
saved = path[4][:2]
resume = train(rates[5:], saved)[-1]
reset = train(rates[:7], saved)[-1]
assert resume == path[-1]
print(f"恢复进度 {resume[2]:.6f}  重启预热 {reset[2]:.6f}")
```

```text
恢复进度 0.120249  重启预热 0.036614
```

::: v-pre
## 5. 加入一条固定的非平稳目标序列

前六步目标为 1，后六步为 3。两次使用同一批次顺序，仅调换学习率。
:::

<p class="nb-label">In [5]</p>

```python
def changing(sequence):
    x = 0
    for rate, target in zip(sequence, [1]*6+[3]*6, strict=True):
        x -= rate*(x-target)
    return x


print(f"变化目标  原顺序参数 {changing(rates):.6f}  倒顺序参数 {changing(rates[::-1]):.6f}")
```

```text
变化目标  原顺序参数 1.398605  倒顺序参数 2.031586
```

[返回《学习率调度》](/math-for-llms/learning-rate-schedules) · [全书目录](/math-for-llms/)
