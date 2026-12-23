---
title: "模型服务与推理优化（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/model-serving-and-inference-optimization) · <a href="/math-for-llms/notebooks/model-serving-and-inference-optimization.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/model-serving-and-inference-optimization.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 模型服务与推理优化

[返回中文讲义](/math-for-llms/model-serving-and-inference-optimization) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 给固定大小的批次算满载上限

合成服务时间为每批固定八毫秒，再为每条请求增加两毫秒。只做容量演算。
:::

<p class="nb-label">In [1]</p>

```python
from math import ceil, isclose
from statistics import mean

def service(b):
    return 8 + 2*b


for b in (1, 2, 4, 8):
    print(f"批量 {b}，服务 {service(b)} ms，满载 {1000*b/service(b):.1f} 请求/秒")
```

```text
批量 1，服务 10 ms，满载 100.0 请求/秒
批量 2，服务 12 ms，满载 166.7 请求/秒
批量 4，服务 16 ms，满载 250.0 请求/秒
批量 8，服务 24 ms，满载 333.3 请求/秒
```

::: v-pre
## 2. 重放同一条到达记录

四十条请求每隔六毫秒到达。单个工作进程按顺序等齐一批再运行，整批同时完成。
:::

<p class="nb-label">In [2]</p>

```python
arrivals = list(range(0, 240, 6))


def replay(b):
    free = 0
    log = []
    for i in range(0, len(arrivals), b):
        group = arrivals[i:i+b]
        start = max(free, group[-1])
        free = start + service(len(group))
        log.extend((t, start, free) for t in group)
    return log


for t, start, end in replay(4)[:4]:
    print(f"到达 {t:2}，开工 {start}，完成 {end}，延迟 {end-t} ms")
```

```text
到达  0，开工 18，完成 34，延迟 34 ms
到达  6，开工 18，完成 34，延迟 28 ms
到达 12，开工 18，完成 34，延迟 22 ms
到达 18，开工 18，完成 34，延迟 16 ms
```

::: v-pre
## 3. 延迟分位数和达标比例

采用最近秩分位数，选排序后第 ceil(0.95n) 个值。末批在记录结束时排空。
:::

<p class="nb-label">In [3]</p>

```python
def metrics(b):
    log = replay(b)
    latency = sorted(end-t for t, _, end in log)
    n = len(log)
    return mean(latency), latency[ceil(0.95*n)-1], sum(x <= 40 for x in latency)/n


rows = [(b, *metrics(b)) for b in range(1, 11)]
for b, avg, tail, good in rows:
    print(f"批量 {b:2}，均值 {avg:5.1f}，P95 {tail:3} ms，达标 {good:.1%}")
```

```text
批量  1，均值  88.0，P95 158 ms，达标 20.0%
批量  2，均值  15.0，P95  18 ms，达标 100.0%
批量  3，均值  19.9，P95  26 ms，达标 100.0%
批量  4，均值  25.0，P95  34 ms，达标 100.0%
批量  5，均值  30.0，P95  42 ms，达标 80.0%
批量  6，均值  34.0，P95  50 ms，达标 70.0%
批量  7，均值  38.8，P95  58 ms，达标 60.0%
批量  8，均值  45.0，P95  66 ms，达标 37.5%
批量  9，均值  47.7，P95  74 ms，达标 40.0%
批量 10，均值  55.0，P95  82 ms，达标 30.0%
```

::: v-pre
## 4. 计算系统内的平均人数

从首条到达算到最后完成，按毫秒数在途请求，再用总逗留时间复核面积。
:::

<p class="nb-label">In [4]</p>

```python
log = replay(4)
duration = log[-1][2] - log[0][0]
area = sum(sum(t <= clock < end for t, _, end in log) for clock in range(duration))
rate = len(log)/duration
wait = mean(end-t for t, _, end in log)
print(f"历时 {duration} ms，完成速率 {1000*rate:.2f} 请求/秒")
print(f"平均在途 {area/duration:.3f}，速率乘平均延迟 {rate*wait:.3f}")
assert isclose(area/duration, rate*wait)
```

```text
历时 250 ms，完成速率 160.00 请求/秒
平均在途 4.000，速率乘平均延迟 4.000
```

::: v-pre
## 5. 按服务目标筛选，再比较成本

每毫秒忙时一单位，空闲免费。只在至少九成五请求达标的方案中比较。
:::

<p class="nb-label">In [5]</p>

```python
def cost(b):
    return sum(service(len(arrivals[i:i+b])) for i in range(0, len(arrivals), b))


eligible = [b for b, _, _, good in rows if good >= 0.95]
choice = min(eligible, key=cost)
print("合格批量", eligible)
print(f"最低忙时成本批量 {choice}，每请求 {cost(choice)/len(arrivals):.2f} 单位")
frames = []
for b, avg, tail, good in rows:
    frames.append(dict(cells=[["批量", str(b)], ["平均延迟", f"{avg:.1f} ms"],
                              ["P95", f"{tail} ms"], ["达标比例", f"{good:.1%}"]],
                       caption=f"每批最多 {b} 条，处理整段请求共需 {cost(b)} 个忙时单位。"))
```

```text
合格批量 [2, 3, 4]
最低忙时成本批量 4，每请求 4.00 单位
```

[返回《模型服务与推理优化》](/math-for-llms/model-serving-and-inference-optimization) · [全书目录](/math-for-llms/)
