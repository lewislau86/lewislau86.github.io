---
title: "函数与映射（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/functions-and-mappings) · <a href="/math-for-llms/notebooks/functions-and-mappings.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/functions-and-mappings.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 函数与映射

[返回中文讲义](/math-for-llms/functions-and-mappings) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 从词元到向量：区分陪域、像和原像

这张玩具表故意让两个词元共用一行数值。换成不同的向量，再观察原像。
:::

<p class="nb-label">In [1]</p>

```python
table = {'猫': (1, 0), '狗': (1, 0), '鱼': (0, 1)}
image = set(table.values())
fiber = [t for t in table if table[t] == (1, 0)]
print('输入数', len(table), '像的大小', len(image), '原像', fiber)
print('单射', len(image) == len(table))
```

```text
输入数 3 像的大小 2 原像 ['猫', '狗']
单射 False
```

::: v-pre
## 2. 交换仿射层和激活函数

把输入从 −1 调到 2。先猜两条路径从哪里开始相等，再看中间值。
:::

<p class="nb-label">In [2]</p>

```python
def f(x):
    return 2*x - 1


def g(x):
    return max(0, x)


xs = [i/2 for i in range(-2, 5)]
for x in xs:
    print(f'{x:4.1f}  {f(x):4.1f}  {g(f(x)):4.1f}  {f(g(x)):4.1f}')
frames = [dict(cells=[['仿射后', f'{f(x):g}'], ['再激活', f'{g(f(x)):g}'],
                     ['激活后', f'{g(x):g}'], ['再仿射', f'{f(g(x)):g}']],
               caption=f'输入 x = {x:g}。上排先做仿射，下排先激活。'
                       + ('两条路径输出相同。' if g(f(x)) == f(g(x)) else '两条路径输出不同。'))
          for x in xs]
```

```text
-1.0  -3.0   0.0  -1.0
-0.5  -2.0   0.0  -1.0
 0.0  -1.0   0.0  -1.0
 0.5   0.0   0.0   0.0
 1.0   1.0   1.0   1.0
 1.5   2.0   2.0   2.0
 2.0   3.0   3.0   3.0
```

::: v-pre
## 3. 恢复输入：在有限集合上试左逆与右逆

选择一个原像充当解码结果。先编码再解码，与先解码再编码，哪边能回到起点？
:::

<p class="nb-label">In [3]</p>

```python
decode = {(1, 0): '猫', (0, 1): '鱼'}
assert set(decode) == image
print('能恢复的词元', [t for t in table if decode[table[t]] == t])
print('能恢复所有像中的向量', all(table[decode[y]] == y for y in image))
print('复合后输出为零的采样点', [x for x in xs if g(f(x)) == 0])
```

```text
能恢复的词元 ['猫', '鱼']
能恢复所有像中的向量 True
复合后输出为零的采样点 [-1.0, -0.5, 0.0, 0.5]
```

::: v-pre
## 4. 对照局部斜率和全局变化上界

相邻两点的输出差除以输入差，得到割线斜率。采样能提示上界，但一般不能证明上界。
:::

<p class="nb-label">In [4]</p>

```python
def h(x):
    return g(f(x))


slopes = [(h(b)-h(a))/(b-a) for a, b in zip(xs, xs[1:])]
print('割线斜率', slopes)
assert all(abs(h(a)-h(b)) <= 2*abs(a-b) for a in xs for b in xs)
```

```text
割线斜率 [0.0, 0.0, 0.0, 2.0, 2.0, 2.0]
```

::: v-pre
## 5. 练习：旁路能否挽回丢失的信息

把原始输入加回输出，检查采样点是否还有碰撞。试把加号换成减号，找反例。
:::

<p class="nb-label">In [5]</p>

```python
residual = [x + h(x) for x in xs]
print('加回输入', residual)
print('改为相减', [x - h(x) for x in xs])
assert all(a < b for a, b in zip(residual, residual[1:]))
```

```text
加回输入 [-1.0, -0.5, 0.0, 0.5, 2.0, 3.5, 5.0]
改为相减 [-1.0, -0.5, 0.0, 0.5, 0.0, -0.5, -1.0]
```

[返回《函数与映射》](/math-for-llms/functions-and-mappings) · [全书目录](/math-for-llms/)
