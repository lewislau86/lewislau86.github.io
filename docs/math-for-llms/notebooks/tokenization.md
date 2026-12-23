---
title: "分词原理（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/tokenization) · <a href="/math-for-llms/notebooks/tokenization.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/tokenization.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 分词原理

[返回中文讲义](/math-for-llms/tokenization) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
from collections import Counter
original = ["abab", "abab", "abac"]
words = [list(word) for word in original]
chart = "按频次逐轮合并相邻符号"
columns = ['轮次', '合并项', '命中次数', '总词元数']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 按频次逐轮合并相邻符号
:::

<p class="nb-label">In [2]</p>

```python
def merge(word, pair):
    result = []
    i = 0
    while i < len(word):
        if tuple(word[i:i+2]) == pair:
            result.append("".join(pair))
            i += 2
        else:
            result.append(word[i])
            i += 1
    return result


for step in range(1, 4):
    counts = Counter(pair for w in words for pair in zip(w, w[1:]))
    pair = min(counts, key=lambda p: (-counts[p], p))
    before = sum(map(len, words))
    words = [merge(w, pair) for w in words]
    after = sum(map(len, words))
    record([step, "+".join(pair), before-after, after],
           "各词内部的切分为 " + " / ".join("·".join(w) for w in words))
```

```text
1  a+b  5  7
2  ab+ab  2  5
3  a+c  1  4
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert ["".join(w) for w in words] == original
assert merge(list("aaa"), ("a","a")) == ["aa","a"]
print("末轮", words)
```

```text
末轮 [['abab'], ['abab'], ['ab', 'ac']]
```

[返回《分词原理》](/math-for-llms/tokenization) · [全书目录](/math-for-llms/)
