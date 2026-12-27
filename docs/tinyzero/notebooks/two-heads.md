---
title: "TinyZero 第 6 章 · 同时猜落点和胜负（Notebook 在线预览）"
pageClass: tinyzero-course
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/package-tinyzero.py 生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回正文](/tinyzero/two-heads) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/two-heads.ipynb) · <a href="/tinyzero/notebooks/two-heads.ipynb" download>下载 .ipynb</a> · <a href="/tinyzero/standalone/two-heads.py" download>下载独立 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/two-heads.ipynb)

点「打开实验室」编辑并下载副本。运行请用 Colab 或装有 PyTorch 的本地 Jupyter。
:::

# TinyZero 第 6 章 · 同时猜落点和胜负

[返回正文](/tinyzero/two-heads) · Python 3.10+ 和 PyTorch，CPU 即可。前面的项目源码格提供完整定义。首次从头运行，随后跳到编号实验格改动。

::: details 项目源码 · board.py

<p class="nb-label">In [1]</p>

```python
"""9×9 自由五子棋。黑先，无禁手，长连也赢。"""

from numbers import Integral
import re

SIZE = 9
BLACK, EMPTY, WHITE = 1, 0, -1
COLUMNS = "ABCDEFGHI"
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def parse_move(coord: str) -> int:
    """把棋谱坐标转成从 0 开始的行优先动作编号，A1 为 0。"""
    coord = coord.strip().upper()
    if not re.fullmatch(r"[A-I][1-9]", coord):
        raise ValueError("坐标应在 A1 到 I9 之间")
    return (int(coord[1]) - 1) * SIZE + COLUMNS.index(coord[0])


def format_move(move: int) -> str:
    if isinstance(move, bool) or not isinstance(move, Integral) or not 0 <= move < SIZE**2:
        raise ValueError("动作编号应为 0 到 80 的整数")
    row, col = divmod(int(move), SIZE)
    return f"{COLUMNS[col]}{row + 1}"


class Board:
    def __init__(self):
        self._cells = [EMPTY] * (SIZE * SIZE)
        self._moves: list[int] = []
        # None 表示仍在对局，0 表示和棋，+1 和 -1 分别表示黑胜和白胜。
        self._result: int | None = None

    @property
    def result(self) -> int | None:
        return self._result

    @property
    def turn(self) -> int:
        return BLACK if len(self._moves) % 2 == 0 else WHITE

    @property
    def moves(self) -> tuple[int, ...]:
        return tuple(self._moves)

    @property
    def cells(self):
        """返回快照，后续落子不会改变已经保存的训练样本。"""
        # 只有读取训练张量时才需要 NumPy。对局、回放与网页使用标准库。
        import numpy as np
        return np.array(self._cells, dtype=np.int8).reshape(SIZE, SIZE)

    def legal_moves(self) -> list[int]:
        if self.result is not None:
            return []
        return [m for m, value in enumerate(self._cells) if value == EMPTY]

    def _line(self, move: int, side: int) -> tuple[int, ...]:
        """把候选点算作一子，沿同一条线向两边延伸。"""
        row, col = divmod(move, SIZE)
        for dr, dc in DIRECTIONS:
            line = [move]
            for step in (-1, 1):
                r, c = row + step * dr, col + step * dc
                while 0 <= r < SIZE and 0 <= c < SIZE and self._cells[r * SIZE + c] == side:
                    line.append(r * SIZE + c)
                    r += step * dr
                    c += step * dc
            if len(line) >= 5:
                return tuple(sorted(line))
        return ()

    @property
    def winning_line(self) -> tuple[int, ...]:
        return self._line(self._moves[-1], self.result) if self.result else ()

    def winning_moves(self, side: int) -> list[int]:
        if side not in (BLACK, WHITE):
            raise ValueError("只能查询黑方或白方")
        return [m for m in self.legal_moves() if self._line(m, side)]

    def play(self, move: int) -> None:
        if self.result is not None:
            raise ValueError("对局已经结束")
        coord = format_move(move)
        move = int(move)
        if self._cells[move] != EMPTY:
            raise ValueError(f"{coord} 已经有棋子")
        side = self.turn
        self._cells[move] = side
        self._moves.append(move)
        if self._line(move, side):
            self._result = side
        elif len(self._moves) == SIZE**2:
            self._result = EMPTY

    def undo(self) -> int:
        if not self._moves:
            raise ValueError("空棋盘无法悔棋")
        move = self._moves.pop()
        self._cells[move] = EMPTY
        # play 禁止在终局继续落子，因此撤回一步一定回到未结束的状态。
        self._result = None
        return move

    def record(self) -> str:
        return " ".join(map(format_move, self._moves))

    @classmethod
    def from_record(cls, record: str) -> "Board":
        board = cls()
        for index, coord in enumerate(record.split(), 1):
            try:
                board.play(parse_move(coord))
            except ValueError as error:
                raise ValueError(f"第 {index} 手 {coord} 无效，{error}") from error
        return board

    def __str__(self) -> str:
        symbols = {BLACK: "X", WHITE: "O", EMPTY: "."}
        lines = ["  " + " ".join(COLUMNS)]
        for row in range(1, SIZE + 1):
            cells = self._cells[(row - 1) * SIZE:row * SIZE]
            lines.append(f"{row} " + " ".join(symbols[x] for x in cells))
        return "\n".join(lines)
```

:::

::: details 项目源码 · match.py

<p class="nb-label">In [2]</p>

```python
PUZZLE = "C3 B5 E3 C5 G7 D5 A5 E5"
RACE = "A1 A2 B1 B2 C1 C2 D1 D2"
```

:::

::: details 项目源码 · network.py

<p class="nb-label">In [3]</p>

```python
"""小型双头网络，CPU 即可训练。"""

import torch
from torch import nn


def encode(board):
    x = torch.zeros(2, 9, 9)
    for i, m in enumerate(board.moves):
        side = 1 if i % 2 == 0 else -1
        x[int(side != board.turn), m // 9, m % 9] = 1
    return x


def masked(logits, x):
    occupied = x.sum(dim=1).flatten(1).bool()
    return logits.masked_fill(occupied, -torch.inf).softmax(dim=1)


class TinyNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.shared = nn.Linear(162, 32)
        self.policy = nn.Linear(32, 81)
        self.value = nn.Linear(32, 1)

    def forward(self, x):
        h = self.shared(x.flatten(1)).relu()
        return self.policy(h), self.value(h).tanh().squeeze(1)

    @torch.no_grad()
    def predict(self, board):
        if board.result is not None:
            raise ValueError("终局直接按规则计分")
        x = encode(board).unsqueeze(0)
        logits, value = self(x)
        return masked(logits, x)[0].tolist(), value.item()


def losses(model, x, pi, z):
    logits, value = model(x)
    # 训练用全部 81 个分数，非法位置目标为 0。推理再严格屏蔽。
    policy_loss = -(pi * logits.log_softmax(dim=1)).sum(dim=1).mean()
    value_loss = (value - z).square().mean()
    return policy_loss, value_loss


def initialize(seed=7):
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    return TinyNet()
```

:::

## 1. 造三道有确定答案的题

同一棋谱中，黑有立即胜点。故意错过后，白也有立即胜点。另取一个无论怎么下都会输的局面。

<p class="nb-label">In [4]</p>

```python
import torch

positions = [Board.from_record(s) for s in
             (RACE, RACE + " I9", "C3 B5 E3 C5 G7 D5 I9 E5")]
x = torch.stack([encode(b) for b in positions])
pi = torch.zeros(3, 81)
pi[0, parse_move("E1")] = 1
pi[1, parse_move("E2")] = 1
for coord in ("A5", "F5"):
    pi[2, parse_move(coord)] = 0.5
z = torch.tensor([1., 1., -1.])
for b, target, outcome in zip(positions, pi, z):
    side = b.turn if outcome > 0 else -b.turn
    assert b.winning_moves(side) == target.nonzero().flatten().tolist()
    if outcome < 0:
        assert not b.winning_moves(b.turn) and len(b.winning_moves(side)) >= 2
print("目标", pi.sum(1).tolist(), z.tolist())
```

```text
目标 [1.0, 1.0, 1.0] [1.0, 1.0, -1.0]
```

## 2. 用自动求导核对手算

只留下 A5、F5 两个点。把 3 改成 1，看看损失和梯度哪个会变成零。

<p class="nb-label">In [5]</p>

```python
import math
logits = torch.tensor([math.log(3), 0.], dtype=torch.float64, requires_grad=True)
target = torch.tensor([0.5, 0.5], dtype=logits.dtype)
ce = -(target * logits.log_softmax(0)).sum()
ce.backward()
assert torch.allclose(logits.grad, logits.detach().softmax(0) - target)
print("交叉熵 %.4f 梯度" % ce.item(), [round(g, 4) for g in logits.grad.tolist()])
```

```text
交叉熵 0.8370 梯度 [0.25, -0.25]
```

## 3. 检查两路梯度

固定三道题，反复读同一批。把价值损失的系数改为 0，观察梯度变化。

<p class="nb-label">In [6]</p>

```python
model = initialize()
optimizer = torch.optim.Adam(model.parameters(), lr=0.03)
start = model.shared.weight.detach().clone()
for step in range(101):
    p, v = losses(model, x, pi, z)
    if step in (0, 10, 100):
        print("步 %3d 策略 %.4f 价值 %.4f" % (step, p.item(), v.item()))
    if step == 100:
        break
    optimizer.zero_grad()
    (p + v).backward()
    if step == 0:
        print("两头梯度范数 %.4f %.4f" %
              (model.policy.weight.grad.norm(), model.value.weight.grad.norm()))
    optimizer.step()
print("共享层已更新", not torch.equal(start, model.shared.weight))
```

```text
步   0 策略 4.4612 价值 0.8635
两头梯度范数 0.2594 0.4529
步  10 策略 0.2387 价值 0.0000
步 100 策略 0.2310 价值 0.0000
共享层已更新 True
```

## 4. 再问一遍原题

第三题只看两端合计的概率和价值符号，想想为什么它还会有非零损失。

<p class="nb-label">In [7]</p>

```python
for b in positions:
    probs, value = model.predict(b)
    print("首选", format_move(probs.index(max(probs))), "价值 %.3f" % value)
print("两端合计 %.4f" % (probs[36] + probs[41]))
```

```text
首选 E1 价值 1.000
首选 E2 价值 1.000
首选 A5 价值 -1.000
两端合计 1.0000
```

[返回正文](/tinyzero/two-heads) · [全书目录](/tinyzero/)
