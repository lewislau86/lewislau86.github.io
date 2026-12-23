---
title: "高效注意力与推理（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/efficient-inference) · <a href="/math-for-llms/notebooks/efficient-inference.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/efficient-inference.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 高效注意力与推理

[返回中文讲义](/math-for-llms/efficient-inference) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
layers, width, size = 32, 128, 2
length, batch, query_heads = 8192, 8, 32
chart = "相同上下文下改变键值头数"
columns = ['键值头', '每词元KiB', '单请求GiB', '八请求GiB']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 相同上下文下改变键值头数
:::

<p class="nb-label">In [2]</p>

```python
def kv_bytes(heads, tokens):
    return 2*layers*heads*width*size*tokens


for heads in (32,16,8,4,1):
    single = kv_bytes(heads,length)
    record([heads,kv_bytes(heads,1)//1024,f"{single/2**30:.3f}",f"{single*batch/2**30:.2f}"],
           f"每 {query_heads//heads} 个查询头共用一组键和值，保留全部 {length} 个位置。")
```

```text
32  512  4.000  32.00
16  256  2.000  16.00
8  128  1.000  8.00
4  64  0.500  4.00
1  16  0.125  1.00
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert kv_bytes(8,length) == 2**30
assert kv_bytes(32,length) == 4*kv_bytes(8,length)
print("多生成一步，八路新增字节", batch*kv_bytes(8,1))
```

```text
多生成一步，八路新增字节 1048576
```

[返回《高效注意力与推理》](/math-for-llms/efficient-inference) · [全书目录](/math-for-llms/)
