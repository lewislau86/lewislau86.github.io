---
title: "TinyZero 第 0 章 · 环境准备（Notebook 在线预览）"
pageClass: tinyzero-course
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/package-tinyzero.py 生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回正文](/tinyzero/setup) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/setup.ipynb) · <a href="/tinyzero/notebooks/setup.ipynb" download>下载 .ipynb</a> · <a href="/tinyzero/code/setup.py" download>下载独立 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/setup.ipynb)

点「打开实验室」，先运行全部，再修改实验格，按 Shift + Enter 重跑。
:::

# TinyZero 第 0 章 · 环境准备

[返回正文](/tinyzero/setup) · Python 3.10+，只需标准库。

## 1. 第八手之后还剩几个空位？

黑先白后。把棋谱按空格拆开，数一数黑白各下了几手。这里用 X 表示黑棋，O 表示白棋。

<p class="nb-label">In [1]</p>

```python
record = "C3 B5 E3 C5 G7 D5 A5 E5"
moves = record.split()
points = [col + row for row in "123456789" for col in "ABCDEFGHI"]
board = dict.fromkeys(points, ".")
for i, move in enumerate(moves):
    if board[move] != ".":
        raise ValueError(f"{move} 已有棋子")
    board[move] = "XO"[i % 2]

print("  A B C D E F G H I")
for row in "123456789":
    print(row, " ".join(board[col + row] for col in "ABCDEFGHI"))
print("空位数", list(board.values()).count("."))
```

```text
  A B C D E F G H I
1 . . . . . . . . .
2 . . . . . . . . .
3 . . X . X . . . .
4 . . . . . . . . .
5 X O O O O . . . .
6 . . . . . . . . .
7 . . . . . . X . .
8 . . . . . . . . .
9 . . . . . . . . .
空位数 73
```

## 2. 给交叉点编号

从左上角 A1 开始，逐行编号。先猜 F5 的编号，再用编号反查坐标。

<p class="nb-label">In [2]</p>

```python
action = points.index("F5")
print("F5 的动作编号", action)
print("反查坐标", points[action])
```

```text
F5 的动作编号 41
反查坐标 F5
```

## 3. 改动第九手

每次从原局面复制一份。先试 D4，再把 choice 改为 F5，单独重跑这一格。白棋还能在第五行连五吗？

<p class="nb-label">In [3]</p>

```python
choice = "D4"
trial = board.copy()
if trial.get(choice) != ".":
    raise ValueError("请选棋盘上的空位")
trial[choice] = "X"
print("黑棋落在", choice)
if trial["F5"] == ".":
    trial["F5"] = "O"
    print("白棋回应 F5")
else:
    print("白棋无法再下 F5")
line = "".join(trial[col + "5"] for col in "ABCDEFGHI")
print("第五行", line)
print("白棋在这一行连五了吗？", "是" if "OOOOO" in line else "否")
```

```text
黑棋落在 D4
白棋回应 F5
第五行 XOOOOO...
白棋在这一行连五了吗？ 是
```

把第三格的 D4 改成 F5，第五行应为 `XOOOOX...`。再试试 G5。

[返回正文](/tinyzero/setup) · [全书目录](/tinyzero/)
