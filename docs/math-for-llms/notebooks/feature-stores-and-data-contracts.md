---
title: "特征库与数据契约（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/feature-stores-and-data-contracts) · <a href="/math-for-llms/notebooks/feature-stores-and-data-contracts.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/feature-stores-and-data-contracts.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 特征库与数据契约

[返回中文讲义](/math-for-llms/feature-stores-and-data-contracts) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 先检验字段，再决定能否入库

每条数据依次是借阅单、业务发生时刻、服务可见时刻、剩余续借次数。时间单位为分钟。
:::

<p class="nb-label">In [1]</p>

```python
events = [("甲", 0, 0, 2), ("甲", 4, 9, 1), ("乙", 5, 5, 0),
          ("甲", 12, 13, 0), ("甲", 6, 15, 1)]


def valid(row):
    key, event, seen, left = row
    return (isinstance(key, str) and bool(key.strip())
            and all(type(v) is int for v in (event, seen, left))
            and 0 <= event <= seen and 0 <= left <= 2)


assert all(map(valid, events))
bad = [("甲", 3, 2, 1), ("", 3, 3, 1), ("甲", 3, 3, True), ("甲", 3, 3, 3)]
print("合格记录", len(events), "拒绝样例", sum(not valid(r) for r in bad))
```

```text
合格记录 5 拒绝样例 4
```

::: v-pre
## 2. 同一时点的两种历史查询

先限实体与事件时刻，再决定是否要求当时可见。按事件时间优先，次按可见时间。
:::

<p class="nb-label">In [2]</p>

```python
def lookup(key, t, strict=True, ttl=None):
    eligible = [r for r in events if r[0] == key and r[1] <= t
                and (not strict or r[2] <= t)]
    if not eligible:
        return None
    row = max(eligible, key=lambda r: (r[1], r[2]))
    return row[3] if ttl is None or t-row[1] <= ttl else None


for t in [5, 9, 12, 15]:
    print(f"第 {t} 分钟，只看发生 {lookup('甲',t,False)}，当时可见 {lookup('甲',t)}")
```

```text
第 5 分钟，只看发生 1，当时可见 2
第 9 分钟，只看发生 1，当时可见 1
第 12 分钟，只看发生 0，当时可见 1
第 15 分钟，只看发生 0，当时可见 0
```

::: v-pre
## 3. 检查历史泄漏

用每个整分钟的一次请求做对照。只数不同的时点，不把同一事件重复当作独立证据。
:::

<p class="nb-label">In [3]</p>

```python
rows = [(t, lookup("甲", t, False), lookup("甲", t)) for t in range(17)]
mismatch = [t for t, a, b in rows if a != b]
print("不一致时点", mismatch)
print(f"时点不一致率 {len(mismatch)/len(rows):.2%}")
```

```text
不一致时点 [4, 5, 6, 7, 8, 12]
时点不一致率 35.29%
```

::: v-pre
## 4. 加一道新鲜度约束

业务发生后保鲜六分钟，恰好六分钟仍有效。过期走查询分支。
:::

<p class="nb-label">In [4]</p>

```python
for t in [6, 7, 9, 11, 13]:
    value = lookup("甲", t, ttl=6)
    print(f"第 {t} 分钟", "重新查询" if value is None else f"剩余 {value} 次")
assert lookup("乙", 5, ttl=6) == 0 and lookup("丙", 5, ttl=6) is None
```

```text
第 6 分钟 剩余 2 次
第 7 分钟 重新查询
第 9 分钟 剩余 1 次
第 11 分钟 重新查询
第 13 分钟 剩余 0 次
```

::: v-pre
## 5. 按到达顺序物化，拒绝旧事件覆盖新状态

重放每个时点。保留业务时间最大的记录，对照离线历史查询。
:::

<p class="nb-label">In [5]</p>

```python
store = {}
for t, _, expected in rows:
    for key, event, seen, left in events:
        if seen == t and (key not in store or (event, seen) > store[key][:2]):
            store[key] = (event, seen, left)
    assert store["甲"][2] == expected
print(f"{len(rows)} 个时点回放一致，最终剩余 {store['甲'][2]} 次")
frames = []
for t, retrospective, online in rows:
    value = lookup("甲", t, ttl=6)
    frames.append(dict(cells=[["分钟", str(t)], ["事后回看", str(retrospective)],
                              ["当时可见", str(online)], ["检查时效后", "重查" if value is None else str(value)]],
                       caption=f"第 {t} 分钟，两种历史查询{'一致' if retrospective == online else '有分歧'}。时效按业务发生时刻计算。"))
```

```text
17 个时点回放一致，最终剩余 0 次
```

[返回《特征库与数据契约》](/math-for-llms/feature-stores-and-data-contracts) · [全书目录](/math-for-llms/)
