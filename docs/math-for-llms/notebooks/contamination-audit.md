---
title: "污染与去重审计（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/contamination-audit) · <a href="/math-for-llms/notebooks/contamination-audit.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/contamination-audit.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 污染与去重审计

[返回中文讲义](/math-for-llms/contamination-audit) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 找出只差空白的副本

保留原始编号。改变规范化规则，观察哪些证据会被合并。
:::

<p class="nb-label">In [1]</p>

```python
from hashlib import sha256

texts = ["北岸 末班 八点 开船 请 提前 到达", "北岸 末班  八点 开船 请 提前 到达",
         "北岸 末班 九点 开船 请 提前 到达", "北岸 末班 八点 开船 请 提前 到达 候船",
         "南岸 票价 五元"]
words = [t.casefold().split() for t in texts]
groups = {}
for i, doc in enumerate(words):
    key = sha256(" ".join(doc).encode()).hexdigest()
    groups.setdefault(key, []).append(i)
print("相同内容组", list(groups.values()))
```

```text
相同内容组 [[0, 1], [2], [3], [4]]
```

::: v-pre
## 2. 逐个比对连续词对

一处时刻变化会影响左右两个词对。注意集合不保留重复次数。
:::

<p class="nb-label">In [2]</p>

```python
def shingles(doc, n=2):
    return {tuple(doc[j:j+n]) for j in range(len(doc)-n+1)}


def jaccard(a, b):
    return len(a & b)/len(a | b) if a | b else None


sets = [shingles(doc) for doc in words]
scores = [jaccard(sets[0], b) for b in sets]
print("相对首篇", [round(v, 4) for v in scores])
```

```text
相对首篇 [1.0, 1.0, 0.5, 0.8571, 0.0]
```

::: v-pre
## 3. 用固定顺序族构造 MinHash 签名

每次给词对排一个新顺序，取排在最前面的词对。仅在候选上复算准确相似度。
:::

<p class="nb-label">In [3]</p>

```python
def signature(items, count):
    if not items:
        raise ValueError("空词片集合需单独处理")
    result = []
    for seed in range(count):
        def rank(item):
            return sha256(f"{seed}:{item!r}".encode()).digest(), item

        result.append(min(items, key=rank))
    return result


bands, size = 16, 4
sigs = [signature(b, bands*size) for b in sets]
candidates = []
for i, sig in enumerate(sigs[1:], 1):
    same = sum(a == b for a, b in zip(sigs[0], sig))
    hit = any(sig[j:j+size] == sigs[0][j:j+size] for j in range(0, len(sig), size))
    if hit:
        candidates.append(i)
    print(f"文档 {i}  相同位置 {same}/{len(sig)}  候选 {hit}")
```

```text
文档 1  相同位置 64/64  候选 True
文档 2  相同位置 28/64  候选 True
文档 3  相同位置 52/64  候选 True
文档 4  相同位置 0/64  候选 False
```

::: v-pre
## 4. 审计短题是否藏在长文档里

对同一对集合，切换分母。比较整篇相似度和短题覆盖率。
:::

<p class="nb-label">In [4]</p>

```python
prompt = shingles("北岸 末班 八点 开船".split())
coverage = [len(prompt & b)/len(prompt) for b in sets]
print(f"首篇与短题 Jaccard {jaccard(prompt,sets[0]):.2f}  题面覆盖 {coverage[0]:.2f}")
print("需复核的训练编号", [i for i, ratio in enumerate(coverage) if ratio == 1])
```

```text
首篇与短题 Jaccard 0.50  题面覆盖 1.00
需复核的训练编号 [0, 1, 3]
```

::: v-pre
## 5. 比较不同相似度下的理论召回概率

这里假设签名位置独立。改变每带行数时同时修改带数，固定总签名长度。
:::

<p class="nb-label">In [5]</p>

```python
frames = []
for s in (.2, .4, .6, .8, 1.0):
    band = s**size
    chance = 1-(1-band)**bands
    assert 0 <= chance <= 1
    print(f"相似度 {s:.1f}  至少命中一带 {chance:.4f}")
    frames.append(dict(cells=[["相似度", f"{s:.1f}"], ["每带行数", str(size)],
                              ["单带命中", f"{band:.2%}"], ["至少一带", f"{chance:.2%}"]],
                       caption=f"相似度为 {s:.1f} 时，{bands} 带都错过的理论概率为 {1-chance:.2%}。"))
```

```text
相似度 0.2  至少命中一带 0.0253
相似度 0.4  至少命中一带 0.3396
相似度 0.6  至少命中一带 0.8915
相似度 0.8  至少命中一带 0.9998
相似度 1.0  至少命中一带 1.0000
```

[返回《污染与去重审计》](/math-for-llms/contamination-audit) · [全书目录](/math-for-llms/)
