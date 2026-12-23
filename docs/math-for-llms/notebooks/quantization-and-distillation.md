---
title: "量化与蒸馏（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/quantization-and-distillation) · <a href="/math-for-llms/notebooks/quantization-and-distillation.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/quantization-and-distillation.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 量化与蒸馏

[返回中文讲义](/math-for-llms/quantization-and-distillation) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from math import isclose
weights = [-0.6, -0.3, 0.3, 0.6, 7.0]
chart = "同一组权重使用不同截断范围"
columns = ['截断值', '量化步长', '小值均方误差', '总均方误差']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 同一组权重使用不同截断范围
:::

<p class="nb-label">In [2]</p>

```python
def quantize(x, limit):
    step = limit/7
    code = max(-7,min(7,round(x/step)))
    return code*step


for limit in (0.7, 2.1, 4.2, 7.0):
    errors = [(quantize(x,limit)-x)**2 for x in weights]
    small = sum(errors[:-1])/(len(weights)-1)
    record([limit,f"{limit/7:.2f}",f"{small:.4f}",f"{sum(errors)/len(errors):.4f}"],
           f"离群值 7 的重建值为 {quantize(7,limit):.1f}。")
```

```text
0.7  0.10  0.0000  7.9380
2.1  0.30  0.0000  4.8020
4.2  0.60  0.0450  1.6040
7.0  1.00  0.1250  0.1000
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert isclose(sum(errors)/len(errors),0.1)
assert isclose(quantize(7,0.7),0.7)
print("重建结果", [quantize(x,7) for x in weights])
```

```text
重建结果 [-1.0, 0.0, 0.0, 1.0, 7.0]
```

[返回《量化与蒸馏》](/math-for-llms/quantization-and-distillation) · [全书目录](/math-for-llms/)
