---
title: "TinyZero 第 2 章 · 为什么它不堵四（Notebook 在线预览）"
pageClass: tinyzero-course
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/package-tinyzero.py 生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回正文](/tinyzero/players) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/players.ipynb) · <a href="/tinyzero/notebooks/players.ipynb" download>下载 .ipynb</a> · <a href="/tinyzero/standalone/players.py" download>下载独立 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/players.ipynb)

点「打开实验室」，先运行全部，再修改实验格，按 Shift + Enter 重跑。
:::

# TinyZero 第 2 章 · 为什么它不堵四

[返回正文](/tinyzero/players) · Python 3.10+，只需标准库。前面的项目源码格提供完整定义。首次从头运行，随后跳到编号实验格改动。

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

::: details 项目源码 · players.py

<p class="nb-label">In [3]</p>

```python
"""两种无需训练的基线。玩家只选择动作，落子由调用方负责。"""

from random import Random



class RandomPlayer:
    def __init__(self, seed: int | None = None):
        self._rng = Random(seed)

    def choose(self, board: Board) -> int:
        moves = board.legal_moves()
        if not moves:
            raise ValueError("对局已经结束")
        return self._rng.choice(moves)


class RulePlayer(RandomPlayer):
    def choose(self, board: Board) -> int:
        # 先赢，再挡。多处可选时用本玩家的随机数生成器打破平局。
        for side in (board.turn, -board.turn):
            wins = board.winning_moves(side)
            if wins:
                return self._rng.choice(wins)
        return super().choose(board)
```

:::

## 1. 替随机玩家记一笔

同一颗种子和同一局面使选择可以复现。把 42 换成别的数试试。

<p class="nb-label">In [4]</p>

```python
board = Board.from_record(PUZZLE)
move = RandomPlayer(42).choose(board)
print("随机选择", format_move(move))
print("挡住的概率", f"{1 / len(board.legal_moves()):.2%}")
assert board.record() == PUZZLE
```

```text
随机选择 F2
挡住的概率 1.37%
```

## 2. 谁能下一手获胜

先分别检查两方的胜点。第二题的两个答案为什么不能互换？

<p class="nb-label">In [5]</p>

```python
for record in (PUZZLE, RACE):
    board = Board.from_record(record)
    for label, side in (("我方", board.turn), ("对手", -board.turn)):
        print(label, list(map(format_move, board.winning_moves(side))))
    move = RulePlayer(42).choose(board)
    assert board.record() == record
    board.play(move)
    print("规则选择", format_move(move), "终局结果", board.result)
```

```text
我方 []
对手 ['F5']
规则选择 F5 终局结果 None
我方 ['E1']
对手 ['E2']
规则选择 E1 终局结果 1
```

## 3. 故意调换优先级

把先挡后赢改成先赢后挡。留意盘上还有多少空位，判断比赛是否结束。

<p class="nb-label">In [6]</p>

```python
board = Board.from_record(RACE)
for side in (-board.turn, board.turn):
    wins = board.winning_moves(side)
    if wins:
        board.play(wins[0])
        break
print("改动后", format_move(board.moves[-1]), "终局结果", board.result)
```

```text
改动后 E2 终局结果 None
```

[返回正文](/tinyzero/players) · [全书目录](/tinyzero/)
