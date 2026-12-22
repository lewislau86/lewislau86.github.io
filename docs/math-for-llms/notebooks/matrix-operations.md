---
title: "矩阵运算（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义](/math-for-llms/matrix-operations) · <a href="/math-for-llms/notebooks/matrix-operations.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/matrix-operations.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::

::: v-pre
# 矩阵运算

[返回中文讲义](/math-for-llms/matrix-operations) · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。

本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。
:::

::: v-pre
## 1. 让两维输入通过三行权重

每一行提出一个问题。第三行读出的数和前两行有什么关系？
:::

<p class="nb-label">In [1]</p>

```python
A = [[1, 0], [0, 1], [1, 1]]
x = [3, 1]


def dot(a, b):
    return sum(i*j for i, j in zip(a, b, strict=True))


def apply(W, v):
    return [dot(row, v) for row in W]


y = apply(A, x)
print('逐行点积', y)
```

```text
逐行点积 [3, 1, 4]
```

::: v-pre
## 2. 逐列累加，检查另一种读法

第一列贡献多少？加入第二列后，哪一个输出完全没变？
:::

<p class="nb-label">In [2]</p>

```python
cols = list(zip(*A, strict=True))
total = [0]*len(A)
frames = []
for j in range(len(x)+1):
    if j:
        part = [x[j-1]*v for v in cols[j-1]]
        total = [a+b for a, b in zip(total, part)]
        print('列贡献', part, '累积', total)
    frames.append(dict(cells=[['已读列数', str(j)]] +
                       [[f'输出 {i}', str(v)] for i, v in enumerate(total, 1)],
                       caption=(f'第 {j} 列乘以 {x[j-1]}，加入 {part}。' if j else '从零向量开始。')))
assert total == y
```

```text
列贡献 [3, 0, 3] 累积 [3, 0, 3]
列贡献 [0, 1, 1] 累积 [3, 1, 4]
```

::: v-pre
## 3. 一次处理一批输入，核对转置方向

每个样本放在一行，输出也要让每行对应同一个样本。为什么需要转置权重？
:::

<p class="nb-label">In [3]</p>

```python
def transpose(M):
    return [list(col) for col in zip(*M, strict=True)]


def mm(L, R):
    columns = transpose(R)
    return [[dot(row, col) for col in columns] for row in L]


X = [x, [1, -1], [0, 2]]
Y = mm(X, transpose(A))
assert Y == [apply(A, row) for row in X]
print('批量输出', Y)
```

```text
批量输出 [[3, 1, 4], [1, -1, 0], [0, 2, 2]]
```

::: v-pre
## 4. 交换两次变换的顺序

对一个向量先剪切再缩放，和先缩放再剪切，哪一维会不同？
:::

<p class="nb-label">In [4]</p>

```python
S = [[1, 1], [0, 1]]
D = [[2, 0], [0, 1]]
print('先剪切', apply(mm(D, S), x), '先缩放', apply(mm(S, D), x))
assert mm(D, S) != mm(S, D)
assert mm(A, mm(D, S)) == mm(mm(A, D), S)
```

```text
先剪切 [8, 1] 先缩放 [7, 1]
```

::: v-pre
## 5. 练习：从三个输出中恢复两个输入

先读前两行就能得到原输入。交换相乘顺序后，尝试一个第三项与前两项不一致的向量。
:::

<p class="nb-label">In [5]</p>

```python
L = [[1, 0, 0], [0, 1, 0]]
assert mm(L, A) == [[1, 0], [0, 1]]
assert apply(L, y) == x
print('先读再写', apply(mm(A, L), [3, 1, 7]))
print('转置读回', apply(transpose(A), y))
```

```text
先读再写 [3, 1, 4]
转置读回 [7, 5]
```

[返回《矩阵运算》](/math-for-llms/matrix-operations) · [全书目录](/math-for-llms/)
