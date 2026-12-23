---
title: "文档与治理（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/data-governance) · <a href="/math-for-llms/notebooks/data-governance.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/data-governance.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 文档与治理

[返回中文讲义](/math-for-llms/data-governance) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 检查一张小型数据卡

首次检查故意留空负责人。把用途写清以后，再判断哪些发布条件仍缺证据。
:::

<p class="nb-label">In [1]</p>

```python
card = dict(purpose="渡口问答教学", sources=["手册", "问答"], limits="合成数据，不可用于出行",
            recipe="clean-v1", owner="", review="待审")
required = ["purpose", "sources", "limits", "recipe", "owner", "review"]
print("缺字段", [k for k in required if not card.get(k)])
card["owner"] = "示例维护组"
```

```text
缺字段 ['owner']
```

::: v-pre
## 2. 记录从来源到模型的直接依赖

箭头从输入指向产物。两个分片可以共用一份清单。
:::

<p class="nb-label">In [2]</p>

```python
parents = {"手册": [], "问答": [], "分片甲": ["手册"], "分片乙": ["问答"],
           "清单": ["分片甲", "分片乙"], "模型": ["清单"]}
print("对象数", len(parents), "依赖边", sum(map(len, parents.values())))
```

```text
对象数 6 依赖边 5
```

::: v-pre
## 3. 从一条来源变更推到下游

用队列逐层走访，记录最短依赖距离。图里没有正文或个人信息。
:::

<p class="nb-label">In [3]</p>

```python
from collections import deque


def impact(graph, root):
    children = {k: [] for k in graph}
    for name, deps in graph.items():
        for parent in deps:
            children[parent].append(name)
    distance = {root: 0}
    todo = deque([root])
    while todo:
        current = todo.popleft()
        for child in children[current]:
            if child not in distance:
                distance[child] = distance[current]+1
                todo.append(child)
    return distance


affected = impact(parents, "手册")
print("复核范围", list(affected))
```

```text
复核范围 ['手册', '分片甲', '清单', '模型']
```

::: v-pre
## 4. 比较两个等长版本

只换一条记录的正文。记录数、来源编号和处理规则都不变。
:::

<p class="nb-label">In [4]</p>

```python
import json
from hashlib import sha256


def manifest(docs, recipe):
    entries = [(k, sha256(v.encode()).hexdigest()) for k, v in sorted(docs.items())]
    blob = json.dumps([recipe, entries], separators=(",", ":")).encode()
    return sha256(blob).hexdigest()


old = {"A1": "末班八点", "B1": "儿童半票"}
new = dict(old, A1="末班九点")
before, after = [manifest(d, card["recipe"]) for d in (old, new)]
assert before == manifest(dict(reversed(list(old.items()))), card["recipe"])
print("记录数", len(old), len(new), "摘要相同", before == after)
print("变更编号", [k for k in old if old[k] != new[k]])
```

```text
记录数 2 2 摘要相同 False
变更编号 ['A1']
```

::: v-pre
## 5. 对同一发布请求依次补齐证据

这是教学用审批规则。改动版本后，旧审批不能直接套用。
:::

<p class="nb-label">In [5]</p>

```python
checks = {"用途确认": bool(card["purpose"]), "来源复核": False, "隐私复核": False, "版本签批": False}
frames = []
for i, key in enumerate(checks):
    if i:
        checks[key] = True
    pending = sum(not ok for ok in checks.values())
    state = "暂缓" if pending else "可发布"
    frames.append(dict(cells=[["检查项", key], ["已满足", str(len(checks)-pending)],
                              ["待确认", str(pending)], ["决定", state]],
                       caption=f"核对「{key}」后，当前版本仍有 {pending} 项待确认。"))
    print(key, "待确认", pending, state)
card["review"] = "已审" if all(checks.values()) else "待审"
approved = after if card["review"] == "已审" else None
print("审批匹配旧版", approved == before, "匹配新版", approved == after)
```

```text
用途确认 待确认 3 暂缓
来源复核 待确认 2 暂缓
隐私复核 待确认 1 暂缓
版本签批 待确认 0 可发布
审批匹配旧版 False 匹配新版 True
```

[返回《文档与治理》](/math-for-llms/data-governance) · [全书目录](/math-for-llms/)
