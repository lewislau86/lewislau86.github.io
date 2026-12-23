---
title: "生成 JSONL（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/jsonl-generation) · <a href="/math-for-llms/notebooks/jsonl-generation.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/jsonl-generation.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 生成 JSONL

[返回中文讲义](/math-for-llms/jsonl-generation) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备一段会换行的手册

改变正文里的换行数，猜一猜序列化后有几行。
:::

<p class="nb-label">In [1]</p>

```python
from hashlib import sha256
import json

source = [("A1", "末班几点\n八点"), ("A2", ""), ("A3", "北岸上船"),
          ("A1", "重复编号"), ("B1", "儿童半票"), ("B2", "只收船票"), ("B3", "东岸停航")]
print("输入", len(source), "第一段正文行数", len(source[0][1].splitlines()))
```

```text
输入 7 第一段正文行数 2
```

::: v-pre
## 2. 一次处理一条输入

隔离条目仅含行号和原因。这里以首次通过检查的编号为准。
:::

<p class="nb-label">In [2]</p>

```python
def records(rows, rejects):
    seen = set()
    for line, (key, text) in enumerate(rows, 1):
        if not isinstance(key, str) or not key.strip():
            rejects.append((line, "编号无效"))
        elif not isinstance(text, str) or not text.strip():
            rejects.append((line, "空正文"))
        elif key in seen:
            rejects.append((line, "重复编号"))
        else:
            seen.add(key)
            yield dict(id=key, text=text, line=line, source="ferry-v1")


def encode(r):
    body = json.dumps(r, sort_keys=True, ensure_ascii=False,
                      allow_nan=False, separators=(",", ":"))
    return (body + "\n").encode("utf-8")


first = encode(next(records(source, [])))
assert json.loads(first)["text"] == source[0][1]
print("物理行数", first.count(b"\n"), "首行字节", len(first))
```

```text
物理行数 1 首行字节 71
```

::: v-pre
## 3. 分片缓冲区只保留当前一片

容量改为 3，再看尾片大小。最后一片没有填满也要写出。
:::

<p class="nb-label">In [3]</p>

```python
def chunks(stream, size):
    if size <= 0:
        raise ValueError("分片容量必须为正")
    buffer = []
    for record in stream:
        buffer.append(encode(record))
        if len(buffer) == size:
            yield b"".join(buffer)
            buffer.clear()
    if buffer:
        yield b"".join(buffer)


rejects = []
parts = list(chunks(records(source, rejects), 2))
sizes = [p.count(b"\n") for p in parts]
print("分片行数", sizes, "隔离", rejects)
```

```text
分片行数 [2, 2, 1] 隔离 [(2, '空正文'), (4, '重复编号')]
```

::: v-pre
## 4. 从字节流复读，并模拟最后一行被截断

完整数据和人为损坏的副本分别解析。观察缺少结束大括号的后果。
:::

<p class="nb-label">In [4]</p>

```python
def audit(blob):
    ok, bad = [], []
    lines = blob.removesuffix(b"\n").split(b"\n") if blob else []
    for n, line in enumerate(lines, 1):
        try:
            ok.append(json.loads(line.decode("utf-8"))["id"])
        except (ValueError, KeyError, TypeError):
            bad.append(n)
    return ok, bad


blob = b"".join(parts)
ids, broken = audit(blob)
assert len(set(ids)) == len(ids) == len(source) - len(rejects) and not broken
print("复读", ids, "损坏副本错误行", audit(blob[:-2])[1])
```

```text
复读 ['A1', 'A3', 'B1', 'B2', 'B3'] 损坏副本错误行 [5]
```

::: v-pre
## 5. 按片重放，验证摘要与顺序

逐条观察输入、有效和隔离计数。分片摘要只用于校验本次输出。
:::

<p class="nb-label">In [5]</p>

```python
again = chunks(records(source, []), 2)
assert [sha256(p).digest() for p in parts] == [sha256(p).digest() for p in again]
frames = []
for n, (key, _) in enumerate(source, 1):
    bad = sum(j <= n for j, _ in rejects)
    reason = dict(rejects).get(n, "写入")
    frames.append(dict(cells=[["输入行", str(n)], ["编号", key], ["通过", str(n-bad)],
                              ["隔离", str(bad)]], caption=f"第 {n} 行的处理结果为「{reason}」。"))
print(f"有效率 {len(ids)/len(source):.2%}  总字节 {len(blob)}  重放一致")
```

```text
有效率 71.43%  总字节 323  重放一致
```

[返回《生成 JSONL》](/math-for-llms/jsonl-generation) · [全书目录](/math-for-llms/)
