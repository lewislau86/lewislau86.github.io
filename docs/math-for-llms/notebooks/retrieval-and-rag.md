---
title: "检索与 RAG（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/retrieval-and-rag) · <a href="/math-for-llms/notebooks/retrieval-and-rag.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/retrieval-and-rag.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 检索与 RAG

[返回中文讲义](/math-for-llms/retrieval-and-rag) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
ranked = [("A",60), ("B",50), ("C",40), ("D",30)]
gold = {"B","C"}
budget = 100
chart = "检索深度与可放入的证据"
columns = ['候选数', '召回率', '已用词元', '证据覆盖率']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 检索深度与可放入的证据
:::

<p class="nb-label">In [2]</p>

```python
def pack(candidates):
    chosen, used = set(), 0
    for name,length in candidates:
        if used+length <= budget:
            chosen.add(name)
            used += length
    return chosen, used


for k in range(1,len(ranked)+1):
    pool = ranked[:k]
    recall = len(gold & {name for name,_ in pool})/len(gold)
    chosen, used = pack(pool)
    coverage = len(gold & chosen)/len(gold)
    record([k,f"{recall:.0%}",used,f"{coverage:.0%}"],
           "按排名尝试装入，超长就跳过。最终选择 " + "、".join(sorted(chosen)) + "。")
```

```text
1  0%  60  0%
2  50%  60  0%
3  100%  100  50%
4  100%  100  50%
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert chosen == {"A","C"}
alternative = pack(ranked[1:]+ranked[:1])
assert alternative == (gold,90)
print("重排后", sorted(alternative[0]), alternative[1])
```

```text
重排后 ['B', 'C'] 90
```

[返回《检索与 RAG》](/math-for-llms/retrieval-and-rag) · [全书目录](/math-for-llms/)
