---
title: "多智能体系统（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/multi-agent-systems) · <a href="/math-for-llms/notebooks/multi-agent-systems.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/multi-agent-systems.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 多智能体系统

[返回中文讲义](/math-for-llms/multi-agent-systems) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
# 甲、乙都能选 A 或 B。两人选同一项时记一次碰撞。
def best(other):
    return "B" if other == "A" else "A"
chart = "同步改选与轮流改选的五轮轨迹"
columns = ['轮次', '同步分工', '轮流分工', '累计碰撞']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 同步改选与轮流改选的五轮轨迹
:::

<p class="nb-label">In [2]</p>

```python
sync = turn = ("A","A")
collisions = [0,0]
for t in range(6):
    if t:
        a,b = sync
        sync = (best(b),best(a))
        a,b = turn
        turn = (best(b),b) if t%2 else (a,best(a))
    for j,state in enumerate((sync,turn)):
        collisions[j] += int(state[0] == state[1])
    record([t,"".join(sync),"".join(turn),f"{collisions[0]} / {collisions[1]}"],
           "累计次数包含初始轮。斜线左边是同步更新，右边是甲先行动的轮流更新。")
```

```text
0  AA  AA  1 / 1
1  BB  BA  2 / 1
2  AA  BA  3 / 1
3  BB  BA  4 / 1
4  AA  BA  5 / 1
5  BB  BA  6 / 1
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert collisions == [6,1]
assert turn == ("B","A")
assert best(turn[1]) == turn[0] and best(turn[0]) == turn[1]
print("乙先改时的稳定分工", "A"+best("A"))
```

```text
乙先改时的稳定分工 AB
```

[返回《多智能体系统》](/math-for-llms/multi-agent-systems) · [全书目录](/math-for-llms/)
