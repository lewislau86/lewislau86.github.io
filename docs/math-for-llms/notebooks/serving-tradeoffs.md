---
title: "推理服务与系统权衡（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/serving-tradeoffs) · <a href="/math-for-llms/notebooks/serving-tradeoffs.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/serving-tradeoffs.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 推理服务与系统权衡

[返回中文讲义](/math-for-llms/serving-tradeoffs) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 准备输入与记录表
:::

<p class="nb-label">In [1]</p>

```python
jobs = [("A",0,80),("B",10,20),("C",20,20),("D",130,10)]
chart = "同一批请求在单个服务台依次执行"
columns = ['请求', '到达毫秒', '等待毫秒', '完成毫秒']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))
```

::: v-pre
## 2. 同一批请求在单个服务台依次执行
:::

<p class="nb-label">In [2]</p>

```python
free = 0
latencies = []
for name,arrival,duration in jobs:
    start = max(arrival,free)
    free = start+duration
    latencies.append(free-arrival)
    record([name,arrival,start-arrival,free],
           f"{name} 在 {start} ms 开始，服务 {duration} ms，端到端用时 {free-arrival} ms。")
```

```text
A  0  0  80
B  10  70  100
C  20  80  120
D  130  0  140
```

::: v-pre
## 3. 用独立条件复核
:::

<p class="nb-label">In [3]</p>

```python
assert latencies == [80,90,100,10]
area = sum(sum(t < finish and arrival <= t
               for (_,arrival,_),finish in zip(jobs,[80,100,120,140]))
           for t in range(free))
assert area == sum(latencies)
print(f"平均延迟 {sum(latencies)/len(jobs):.1f} ms，平均在途 {area/free:.1f}")
```

```text
平均延迟 70.0 ms，平均在途 2.0
```

[返回《推理服务与系统权衡》](/math-for-llms/serving-tradeoffs) · [全书目录](/math-for-llms/)
