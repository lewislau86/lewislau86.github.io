---
title: "质量检查（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/data-quality) · <a href="/math-for-llms/notebooks/data-quality.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/data-quality.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 质量检查

[返回中文讲义](/math-for-llms/data-quality) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 给两类合成文本附上人工复核标签

标签 1 表示适合本次训练。分数是给定的示意输入，没有调用真实模型。
:::

<p class="nb-label">In [1]</p>

```python
rows = [
    ("A", "北岸末班八点开船", .95, 1), ("A", "查票查票查票查票", .90, 0),
    ("A", "南岸码头检修中", .80, 1), ("A", "旧版时刻表已过期", .75, 0),
    ("B", "八点", .55, 1), ("B", "东岸停航", .65, 1),
    ("B", "儿童半票", .85, 1), ("B", "联系 test@example.org", .95, 0)]
print("候选", len(rows), "适用", sum(t for _, _, _, t in rows))
```

```text
候选 8 适用 5
```

::: v-pre
## 2. 逐条标出重复与待复核内容

用不重叠的双字块识别重复，使用虚构邮箱测试隔离路径。
:::

<p class="nb-label">In [2]</p>

```python
import re


def reason(text):
    if re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text):
        return "待复核"
    blocks = [text[i:i+2] for i in range(0, len(text)-1, 2)]
    if len(blocks) >= 3 and len(set(blocks))/len(blocks) < 0.5:
        return "重复"
    if len(text.strip()) < 2:
        return "过短"
    return "通过"


flags = [reason(t) for _, t, _, _ in rows]
print("规则结果", flags)
```

```text
规则结果 ['通过', '重复', '通过', '通过', '通过', '通过', '通过', '待复核']
```

::: v-pre
## 3. 用人工标签核对四种结果

门槛是大于等于。修改阈值时，保持相同的待审样本与固定规则。
:::

<p class="nb-label">In [3]</p>

```python
def assess(threshold, domain=None):
    counts = [0]*4
    for (src, _, score, truth), flag in zip(rows, flags):
        if domain is None or src == domain:
            keep = flag == "通过" and score >= threshold
            counts[(0 if keep else 2) + (0 if truth else 1)] += 1
    return counts


cuts = [.5, .6, .7, .8, .9]
reports = [assess(t) for t in cuts]
for t, counts in zip(cuts, reports):
    print(f"门槛 {t:.1f}  真收、误收、误拒、真拒 {counts}")
```

```text
门槛 0.5  真收、误收、误拒、真拒 [5, 1, 0, 2]
门槛 0.6  真收、误收、误拒、真拒 [4, 1, 1, 2]
门槛 0.7  真收、误收、误拒、真拒 [3, 1, 2, 2]
门槛 0.8  真收、误收、误拒、真拒 [3, 0, 2, 3]
门槛 0.9  真收、误收、误拒、真拒 [1, 0, 4, 3]
```

::: v-pre
## 4. 检查分组召回率

按来源分开计算，看看统一门槛主要挡住谁。
:::

<p class="nb-label">In [4]</p>

```python
cut = .8
for src in ("A", "B"):
    tp, fp, fn, tn = assess(cut, src)
    recall = tp/(tp+fn) if tp+fn else None
    print(src, "保留", tp+fp, "适用", tp+fn, "召回", f"{recall:.1%}" if recall is not None else "未定义")
```

```text
A 保留 2 适用 2 召回 100.0%
B 保留 1 适用 3 召回 33.3%
```

::: v-pre
## 5. 对误收和误拒分别收费

把误收代价从 3 改成 1。不要把这组小样本的最佳阈值直接用于其他语料。
:::

<p class="nb-label">In [5]</p>

```python
cost = 3
frames = []
for t, (tp, fp, fn, tn) in zip(cuts, reports):
    assert tp+fp+fn+tn == len(rows)
    loss = cost*fp + fn
    print(f"门槛 {t:.1f}  代价 {loss}")
    frames.append(dict(cells=[["门槛", f"{t:.1f}"], ["误收", str(fp)], ["误拒", str(fn)],
                              ["总代价", str(loss)]], caption=f"门槛 {t:.1f} 下，留下 {tp+fp} 条，其中 {tp} 条适用。"))
```

```text
门槛 0.5  代价 3
门槛 0.6  代价 4
门槛 0.7  代价 5
门槛 0.8  代价 2
门槛 0.9  代价 4
```

[返回《质量检查》](/math-for-llms/data-quality) · [全书目录](/math-for-llms/)
