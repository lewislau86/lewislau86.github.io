---
title: "TinyZero 第 18 章 · 给四连加分会怎样（Notebook 在线预览）"
pageClass: tinyzero-course
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/package-tinyzero.py 生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回正文](/tinyzero/reward-shaping) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/reward-shaping.ipynb) · <a href="/tinyzero/notebooks/reward-shaping.ipynb" download>下载 .ipynb</a> · <a href="/tinyzero/standalone/reward-shaping.py" download>下载独立 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/reward-shaping.ipynb)

点「打开实验室」，先运行全部，再修改实验格，按 Shift + Enter 重跑。
:::

# TinyZero 第 18 章 · 给四连加分会怎样

[返回正文](/tinyzero/reward-shaping) · Python 3.10+，只需标准库。前面的项目源码格提供完整定义。首次从头运行，随后跳到编号实验格改动。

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

::: details 项目源码 · metrics.py

<p class="nb-label">In [2]</p>

```python
"""同一组初始种子，分别报告均值及最小最大值。"""

from statistics import mean

SEEDS = (7, 17, 27)


def span(values):
    values = list(map(float, values))
    return f"{mean(values):.3f} [{min(values):.3f}, {max(values):.3f}]"
```

:::

## 1. 一条长路和一条短路

黑在第一行能赢，在第三行也能造四。白方只看自己的第四行。

<p class="nb-label">In [3]</p>

```python
from statistics import mean
import torch

start = "A1 A4 B1 B4 C1 C4 D1 I9 A3 H9 B3 F8 C3 I7"
routes = ("E1", "D3 D4 E1", "D3 D4 I2 E4")


def potential(board):
    if board.result is not None:
        return 0.
    return 0.1 * (len(board.winning_moves(1)) - len(board.winning_moves(-1)))


def grade(record):
    pos = Board.from_record(start)
    shaped, bonus = 0., 0.
    for coord in record.split():
        old = potential(pos)
        pos.play(parse_move(coord))
        if pos.turn == -1 and pos.result is None and len(pos.winning_moves(1)) >= 2:
            bonus += 1.2
        shaped += potential(pos) - old
    assert pos.result is not None
    assert abs(shaped + potential(Board.from_record(start))) < 1e-6
    return pos.result, pos.result + bonus, pos.result + shaped


table = torch.tensor([grade(r) for r in routes])
for record, rewards in zip(routes, table):
    print(record, *[round(float(v), 2) for v in rewards])
```

```text
E1 1.0 1.0 0.9
D3 D4 E1 1.0 2.2 0.9
D3 D4 I2 E4 -1.0 1.4 -1.1
```

## 2. 给三种计划分配概率

把每条黑方续弈计划当一个动作。固定白方应对，直接优化精确期望。

<p class="nb-label">In [4]</p>

```python
def optimize(seed, returns):
    u = torch.randn(3, generator=torch.Generator().manual_seed(seed), requires_grad=True)
    opt = torch.optim.SGD([u], lr=0.3)
    for _ in range(80):
        opt.zero_grad()
        loss = -(u.softmax(0) * returns).sum()
        loss.backward()
        opt.step()
    return u.detach().softmax(0)


print("三条计划，训练 80 步")
```

```text
三条计划，训练 80 步
```

## 3. 把奖励还原成胜负和手数

计算精确的策略加权均值。胜局长度包含白方落子，败局排除。

<p class="nb-label">In [5]</p>

```python
report = []
for i, name in enumerate(("胜负", "四连奖", "势函数")):
    policies = torch.stack([optimize(s, table[:, i]) for s in SEEDS])
    win = policies[:, :2].sum(1)
    miss = 1 - policies[:, 0]
    length = (policies[:, 0] + 3*policies[:, 1]) / win
    print(name, "训练分", span(policies @ table[:, i]), "胜率", span(win))
    print(name, "漏胜", span(miss), "胜局手数", span(length))
    report.append((name, float(miss.mean())))
chart = ("三计划实验 · 放弃立即取胜的概率", report)
```

```text
胜负 训练分 0.976 [0.975, 0.977] 胜率 0.988 [0.988, 0.988]
胜负 漏胜 0.651 [0.056, 0.970] 胜局手数 2.293 [1.088, 2.940]
四连奖 训练分 2.157 [2.138, 2.168] 胜率 0.968 [0.954, 0.976]
四连奖 漏胜 0.985 [0.979, 0.989] 胜局手数 2.970 [2.956, 2.978]
势函数 训练分 0.876 [0.875, 0.877] 胜率 0.988 [0.988, 0.988]
势函数 漏胜 0.651 [0.056, 0.970] 胜局手数 2.293 [1.088, 2.940]
```

[返回正文](/tinyzero/reward-shaping) · [全书目录](/tinyzero/)
