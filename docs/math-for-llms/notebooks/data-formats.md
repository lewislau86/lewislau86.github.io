---
title: "数据格式标准（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/data-formats) · <a href="/math-for-llms/notebooks/data-formats.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/data-formats.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 数据格式标准

[返回中文讲义](/math-for-llms/data-formats) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 把渡口问答写成带来源的记录

先改助手的回答，再改来源编号。观察哪些标识会变化。
:::

<p class="nb-label">In [1]</p>

```python
import json
from hashlib import sha256

row = dict(id="A1", source="渡口手册", version=1, split="train",
           license="synthetic", lang="zh", messages=[
               dict(role="user", content="末班几点"),
               dict(role="assistant", content="八点")])
print("记录", row["id"], "来源", row["source"], "版本", row["version"])
```

```text
记录 A1 来源 渡口手册 版本 1
```

::: v-pre
## 2. 四条记录能否进入这套单轮问答模板

把版本号改成 True，注意布尔值与整数在 Python 里的关系。
:::

<p class="nb-label">In [2]</p>

```python
def check(r):
    if not isinstance(r, dict):
        return "类型"
    for k in ("id", "source", "license", "lang"):
        if not isinstance(r.get(k), str) or not r[k].strip():
            return "元数据"
    if type(r.get("version")) is not int or r["version"] != 1:
        return "版本"
    if r.get("split") not in ("train", "valid", "test"):
        return "划分"
    msgs = r.get("messages")
    if not isinstance(msgs, list) or len(msgs) != 2:
        return "轮数"
    for m, role in zip(msgs, ("user", "assistant")):
        if not isinstance(m, dict) or m.get("role") != role:
            return "角色"
        if not isinstance(m.get("content"), str) or not m["content"].strip():
            return "正文"
    return "通过"


msgs = row["messages"]
cases = [row, dict(row, version=True), dict(row, messages=msgs[::-1]),
         dict(row, messages=[msgs[0], dict(msgs[1], content=" ")])]
print("校验", [check(r) for r in cases])
```

```text
校验 ['通过', '版本', '角色', '正文']
```

::: v-pre
## 3. 区分来源编号与内容摘要

只改来源或字典插入顺序，检查内容指纹是否变化。
:::

<p class="nb-label">In [3]</p>

```python
def digest(r):
    payload = json.dumps(r["messages"], sort_keys=True, ensure_ascii=False,
                         separators=(",", ":"), allow_nan=False)
    return sha256(payload.encode("utf-8")).hexdigest()


copy = dict(row, id="B2", source="问答集")
assert digest(copy) == digest(row)
print("编号相同", copy["id"] == row["id"], "内容相同", digest(copy) == digest(row))
```

```text
编号相同 False 内容相同 True
```

::: v-pre
## 4. 将消息展开成简化的词元流

每个汉字和每个特殊标记各占一格。只监督答案和结束符。
:::

<p class="nb-label">In [4]</p>

```python
question, answer = [m["content"] for m in msgs]
tokens = ["问", *question, "答", *answer, "止"]
mask = [0]*(len(question)+2) + [1]*(len(answer)+1)
assert len(mask) == len(tokens)
print("序列", " ".join(tokens))
print("监督", " ".join(map(str, mask)))
```

```text
序列 问 末 班 几 点 答 八 点 止
监督 0 0 0 0 0 0 1 1 1
```

::: v-pre
## 5. 对齐上一个位置的输出

第一个答案字用哪个位置的输出预测？对比全序列预测与只训练回答。
:::

<p class="nb-label">In [5]</p>

```python
pairs = [(tokens[i-1], tokens[i], mask[i]) for i in range(1, len(tokens))]
frames = []
for i, (u, v, flag) in enumerate(pairs, 1):
    frames.append(dict(cells=[["目标下标", str(i)], ["前一格", u], ["目标", v],
                              ["计入损失", "是" if flag else "否"]],
                       caption=f"第 {i} 次预测用「{u}」所在位置的输出预测「{v}」。"))
print("计分对", [u+"→"+v for u, v, flag in pairs if flag])
print("全序列目标", len(pairs), "回答目标", sum(mask))
```

```text
计分对 ['答→八', '八→点', '点→止']
全序列目标 8 回答目标 3
```

[返回《数据格式标准》](/math-for-llms/data-formats) · [全书目录](/math-for-llms/)
