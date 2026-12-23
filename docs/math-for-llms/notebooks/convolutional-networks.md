---
title: "卷积与卷积神经网络（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/convolutional-networks) · <a href="/math-for-llms/notebooks/convolutional-networks.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/convolutional-networks.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 卷积与卷积神经网络

[返回中文讲义](/math-for-llms/convolutional-networks) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
x = [1, 1, 4, 4, 2, 2]
kernel = [-1, 0, 1]
chart = "边缘检测器逐格滑动"
columns = ['起点', '左端', '右端', '响应']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 边缘检测器逐格滑动
:::

<p class="nb-label">In [2]</p>

```python
def correlate(signal, stride=1):
    return [sum(w*v for w,v in zip(kernel, signal[i:]))
            for i in range(0, len(signal)-len(kernel)+1, stride)]


response = correlate(x)
for i,value in enumerate(response):
    record([i, x[i], x[i+2], value],
           f"窗口 {x[i:i+3]}，右端减左端得到 {value}。")
```

```text
0  1  4  3
1  1  4  3
2  4  2  -2
3  4  2  -2
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert response == [x[i+2]-x[i] for i in range(len(x)-2)]
assert correlate([a+10 for a in x]) == response
assert correlate(x,2) == response[::2]
print("步幅为二", correlate(x,2))
```

```text
步幅为二 [3, -2]
```

[返回《卷积与卷积神经网络》](/math-for-llms/convolutional-networks) · [全书目录](/math-for-llms/)
