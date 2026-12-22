---
title: "证明方法（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/proof-techniques) · <a href="/math-for-llms/notebooks/proof-techniques.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/proof-techniques.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 证明方法

[返回中文讲义](/math-for-llms/proof-techniques) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 写一个可以逐次对照的定义

用以 2 为底的指数让权重便于手算。分数乘以 ln(2) 后，就是普通 softmax 的输入。
:::

<p class="nb-label">In [1]</p>

```python
from itertools import product
from math import isclose

pairs = [(1, 2), (3, 6), (2, 0), (5, 10)]


def reference(items):
    weights = [2.0**s for s, v in items]
    return sum(w*v for w, (_, v) in zip(weights, items)) / sum(weights)


print('整行结果', reference(pairs))
assert isclose(reference(pairs), reference([(s-3, v) for s, v in pairs]))
```

```text
整行结果 8.08695652173913
```

::: v-pre
## 2. 分类讨论：最大值不变或增大

每个前缀保存最大分数、分母和分子。对照第二步和第三步，哪一步必须缩小旧贡献？
:::

<p class="nb-label">In [2]</p>

```python
def update(state, item):
    m, den, num = state
    s, v = item
    new_m = max(m, s)
    scale = 2.0**(m-new_m)
    weight = 2.0**(s-new_m)
    return new_m, scale*den + weight, scale*num + weight*v


first, value = pairs[0]
state = (first, 1.0, float(value))
frames, states = [], []
for t, item in enumerate(pairs, 1):
    before = state[0]
    if t > 1:
        state = update(state, item)
    m, den, num = state
    states.append(state)
    print(f'{t}  {m}  {den:g}  {num:g}  {num/den:.6f}')
    assert isclose(num/den, reference(pairs[:t]))
    frames.append(dict(cells=[['最大分数', str(m)], ['分母', f'{den:g}'],
                              ['分子', f'{num:g}'], ['输出', f'{num/den:.6f}']],
                       caption=f'第 {t} 项：分数 {item[0]}，值 {item[1]}。'
                               + (f'旧分子和旧分母同时乘以 {2.0**(before-m):g}。'
                                  if t > 1 else '只有一项，权重为 1。')))
```

```text
1  1  1  2  2.000000
2  3  1.25  6.5  5.200000
3  3  1.75  6.5  3.714286
4  5  1.4375  11.625  8.086957
```

::: v-pre
## 3. 反例：最大值变了却不换算旧贡献

有意写错一步。用最短的非平凡输入检验它，并说明为什么单项输入无法发现错误。
:::

<p class="nb-label">In [3]</p>

```python
def broken_two(a, b):
    s, v = a
    t, w = b
    r = 2.0**(t-max(s, t))
    return (v + r*w) / (1 + r)


print('漏换算', broken_two(*pairs[:2]), '正确', reference(pairs[:2]))
assert broken_two(*pairs[:2]) != reference(pairs[:2])
```

```text
漏换算 4.0 正确 5.2
```

::: v-pre
## 4. 有限穷举：错误递推能通过多少个测试

只枚举两个位置，每个位置的分数与值各取 0 或 1。尝试找出所有失败样例的共同点。
:::

<p class="nb-label">In [4]</p>

```python
options = list(product(range(2), repeat=2))
tests = list(product(options, repeat=2))
failures = []
for a, b in tests:
    _, den, num = update((a[0], 1.0, a[1]), b)
    assert isclose(num/den, reference([a, b]))
    if not isclose(broken_two(a, b), reference([a, b])):
        failures.append((a, b))
print('枚举', len(tests), '错误实现的失败数', len(failures))
print('反例', failures)
```

```text
枚举 16 错误实现的失败数 2
反例 [((0, 0), (1, 1)), ((0, 1), (1, 0))]
```

::: v-pre
## 5. 练习：把单项追加改成两段合并

比较所有非空切分。先写下左右两段各自的缩放系数，再运行检查。
:::

<p class="nb-label">In [5]</p>

```python
def merge(left, right):
    a, d, u = left
    b, e, v = right
    m = max(a, b)
    r, t = 2.0**(a-m), 2.0**(b-m)
    return m, r*d + t*e, r*u + t*v


for cut in range(1, len(pairs)):
    s, v = pairs[cut]
    right = (s, 1.0, v)
    for item in pairs[cut+1:]:
        right = update(right, item)
    joined = merge(states[cut-1], right)
    assert all(isclose(x, y) for x, y in zip(joined, states[-1]))
    print('切在', cut, '合并后', joined)
```

```text
切在 1 合并后 (5, 1.4375, 11.625)
切在 2 合并后 (5, 1.4375, 11.625)
切在 3 合并后 (5, 1.4375, 11.625)
```

[返回《证明方法》](/math-for-llms/proof-techniques) · [全书目录](/math-for-llms/)
